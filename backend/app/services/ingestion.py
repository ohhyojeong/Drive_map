from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Class, Dataset, GTBox, Image, Match, Metric, Prediction, Run


def read_jsonl(path: Path) -> list[dict]:
    import json

    if not path.is_file():
        raise ValueError(f"Required file does not exist: {path}")
    rows = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at {path}:{line_number}: {error}"
                ) from error
            if not isinstance(row, dict):
                raise TypeError(f"Expected a JSON object at {path}:{line_number}")
            rows.append(row)
    return rows


def validate_box(
    box: Iterable, width: int, height: int, context: str
) -> tuple[float, float, float, float]:
    try:
        x1, y1, x2, y2 = (float(value) for value in box)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{context}: bbox must contain four numbers") from error
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError(f"{context}: bbox is outside image bounds or has no area")
    return x1, y1, x2, y2


def class_lookup(db: Session) -> dict[str, int]:
    return {row.name: row.id for row in db.query(Class).all()}


def ensure_known_classes(
    rows: list[dict], classes: dict[str, int], field: str = "class"
) -> None:
    for row in rows:
        if row.get(field) not in classes or classes[row[field]] == 0:
            raise ValueError(f"Unknown class: {row.get(field)!r}")


def area_size(area: float) -> str:
    if area < 32**2:
        return "small"
    if area < 96**2:
        return "medium"
    return "large"


def ingest_dataset(
    db: Session,
    *,
    dataset_key: str,
    dataset_name: str,
    split: str,
    data_root: Path,
    manifest_rows: list[dict],
    gt_rows: list[dict],
) -> int:
    classes = class_lookup(db)
    ensure_known_classes(gt_rows, classes)
    images_by_key: dict[str, Image] = {}
    seen_keys: set[str] = set()
    for row in manifest_rows:
        key = row.get("image_key")
        if not isinstance(key, str) or not key or key in seen_keys:
            raise ValueError(f"Missing or duplicate image_key: {key!r}")
        seen_keys.add(key)
        width, height = int(row["width"]), int(row["height"])
        if width <= 0 or height <= 0:
            raise ValueError(f"Invalid image dimensions for {key}")
        file_path = row["file"]
        disk_path = (data_root / file_path).resolve()
        if not disk_path.is_relative_to(data_root.resolve()) or not disk_path.is_file():
            raise ValueError(f"Image file is missing or outside data root: {file_path}")
        images_by_key[key] = Image(
            image_key=key,
            file_path=file_path,
            width=width,
            height=height,
            weather=row.get("weather") or "undefined",
            scene=row.get("scene") or "undefined",
            timeofday=row.get("timeofday") or "undefined",
        )

    gt_by_image: dict[str, list[dict]] = {}
    gt_ids: set[str] = set()
    for row in gt_rows:
        key = row.get("image_key")
        if key not in images_by_key:
            raise ValueError(f"GT references unknown image_key: {key!r}")
        gt_id = row.get("gt_id")
        if not isinstance(gt_id, str) or not gt_id or gt_id in gt_ids:
            raise ValueError(f"Missing or duplicate gt_id: {gt_id!r}")
        gt_ids.add(gt_id)
        gt_by_image.setdefault(key, []).append(row)

    existing = (
        db.query(Dataset).filter(Dataset.dataset_key == dataset_key).one_or_none()
    )
    if existing and existing.runs:
        raise ValueError(
            "Dataset has runs; remove or re-ingest its runs before replacing it"
        )
    if existing:
        db.delete(existing)
        db.flush()
    dataset = Dataset(
        dataset_key=dataset_key,
        name=dataset_name,
        split=split,
        image_count=len(images_by_key),
        root_path=str(data_root),
    )
    db.add(dataset)
    db.flush()

    for image_key, image in images_by_key.items():
        image.dataset_id = dataset.id
        image.gt_boxes = []
        for row in gt_by_image.get(image_key, []):
            x1, y1, x2, y2 = validate_box(
                row.get("bbox"), image.width, image.height, f"GT {row['gt_id']}"
            )
            area = (x2 - x1) * (y2 - y1)
            image.gt_boxes.append(
                GTBox(
                    gt_id=row["gt_id"],
                    class_id=classes[row["class"]],
                    x1=x1,
                    y1=y1,
                    x2=x2,
                    y2=y2,
                    area=area,
                    size_bucket=area_size(area),
                    occluded=bool(row.get("occluded", False)),
                    truncated=bool(row.get("truncated", False)),
                )
            )
        db.add(image)
    return dataset.id


def dataset_by_key(db: Session, dataset_key: str) -> Dataset:
    dataset = db.query(Dataset).filter(Dataset.dataset_key == dataset_key).one_or_none()
    if dataset is None:
        raise HTTPException(status_code=404, detail=f"Dataset not found: {dataset_key}")
    return dataset


def parse_datetime(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value)


def ingest_run(
    db: Session,
    *,
    run_data: dict,
    predictions: list[dict],
    matches: list[dict],
    metrics_data: dict,
    min_confidence: float = 0.1,
) -> int:
    if not 0 <= min_confidence <= 1:
        raise ValueError("min_confidence must be between 0 and 1")
    dataset_key = run_data.get("dataset_key")
    if not isinstance(dataset_key, str) or not dataset_key:
        raise ValueError("run.json must contain dataset_key")
    dataset = dataset_by_key(db, dataset_key)
    class_ids = class_lookup(db)
    images = {
        row.image_key: row
        for row in db.query(Image).filter(Image.dataset_id == dataset.id).all()
    }
    if not images:
        raise ValueError(f"Dataset {dataset_key} has no images")
    gt_boxes = {
        row.gt_id: row
        for row in db.query(GTBox)
        .join(Image)
        .filter(Image.dataset_id == dataset.id)
        .all()
    }

    run_id = run_data.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("run.json must contain run_id")
    prediction_rows: list[
        tuple[dict, Image, int, tuple[float, float, float, float]]
    ] = []
    seen_predictions: set[tuple[str, str]] = set()
    for row in predictions:
        image_key = row.get("image_key")
        if image_key not in images:
            raise ValueError(f"Prediction references unknown image_key: {image_key!r}")
        if row.get("class") not in class_ids or class_ids[row["class"]] == 0:
            raise ValueError(f"Unknown prediction class: {row.get('class')!r}")
        pred_id = row.get("pred_id")
        if not isinstance(pred_id, str) or not pred_id:
            raise ValueError("Each prediction must have a pred_id")
        identity = (image_key, pred_id)
        if identity in seen_predictions:
            raise ValueError(f"Duplicate prediction id for image: {identity}")
        seen_predictions.add(identity)
        image = images[image_key]
        bbox = validate_box(
            row.get("bbox"), image.width, image.height, f"Prediction {pred_id}"
        )
        score = float(row["score"])
        if not 0 <= score <= 1:
            raise ValueError(f"Prediction {pred_id}: score must be between 0 and 1")
        if score >= min_confidence:
            prediction_rows.append((row, image, class_ids[row["class"]], bbox))

    predictions_by_key: dict[tuple[int, str], Prediction] = {}
    existing = db.query(Run).filter(Run.run_id == run_id).one_or_none()
    if existing:
        db.query(Match).filter(Match.run_id == existing.id).delete(
            synchronize_session=False
        )
        db.query(Metric).filter(Metric.run_id == existing.id).delete(
            synchronize_session=False
        )
        db.query(Prediction).filter(Prediction.run_id == existing.id).delete(
            synchronize_session=False
        )
        db.delete(existing)
        db.flush()
    params = dict(run_data)
    run = Run(
        run_id=run_id,
        model_name=run_data.get("model_name", run_id),
        model_family=run_data.get("model_family", "unknown"),
        pretrained_on=run_data.get("pretrained_on"),
        finetuned=bool(run_data.get("finetuned", False)),
        parent_run_id=run_data.get("parent_run_id"),
        dataset_id=dataset.id,
        imgsz=int(run_data.get("imgsz", 640)),
        conf_thres=float(run_data.get("conf_thres", 0.25)),
        nms_iou=run_data.get("nms_iou"),
        latency_ms=run_data.get("latency_ms"),
        params=params,
        started_at=parse_datetime(run_data.get("started_at")),
        finished_at=parse_datetime(run_data.get("finished_at")),
        notes=run_data.get("notes"),
    )
    db.add(run)
    db.flush()
    for row, image, class_id, bbox in prediction_rows:
        prediction = Prediction(
            run_id=run.id,
            image_id=image.id,
            pred_id=row["pred_id"],
            class_id=class_id,
            score=float(row["score"]),
            x1=bbox[0],
            y1=bbox[1],
            x2=bbox[2],
            y2=bbox[3],
        )
        db.add(prediction)
        db.flush()
        predictions_by_key[(image.id, row["pred_id"])] = prediction

    for row in matches:
        image_key = row.get("image_key")
        if image_key not in images:
            raise ValueError(f"Match references unknown image_key: {image_key!r}")
        image = images[image_key]
        outcome = row.get("outcome")
        if outcome not in {"TP", "FP", "FN"}:
            raise ValueError(f"Invalid match outcome: {outcome!r}")
        class_name = row.get("class")
        if class_name not in class_ids or class_ids[class_name] == 0:
            raise ValueError(f"Unknown match class: {class_name!r}")
        pred_id = row.get("pred_id")
        gt_id = row.get("gt_id")
        pred = (
            predictions_by_key.get((image.id, pred_id)) if pred_id is not None else None
        )
        gt = gt_boxes.get(gt_id) if gt_id is not None else None
        if outcome == "FN" and pred_id is not None:
            raise ValueError("FN matches must not reference a prediction")
        if outcome == "FP" and gt_id is not None:
            raise ValueError("FP matches must not reference a GT box")
        if outcome in {"TP", "FP"} and pred is None:
            raise ValueError(
                f"{outcome} match references an unknown or filtered prediction: {pred_id!r}"
            )
        if outcome in {"TP", "FN"} and (gt is None or gt.image_id != image.id):
            raise ValueError(f"{outcome} match references an unknown GT box: {gt_id!r}")
        if outcome == "TP" and gt.class_id != class_ids[class_name]:
            raise ValueError(f"TP match class does not match GT: {gt_id!r}")
        if outcome == "FN" and gt.class_id != class_ids[class_name]:
            raise ValueError(f"FN match class does not match GT: {gt_id!r}")
        iou = row.get("iou")
        score = row.get("score")
        if iou is not None and not 0 <= float(iou) <= 1:
            raise ValueError("Match IoU must be between 0 and 1")
        if score is not None and not 0 <= float(score) <= 1:
            raise ValueError("Match score must be between 0 and 1")
        db.add(
            Match(
                run_id=run.id,
                image_id=image.id,
                outcome=outcome,
                error_type=row.get("error_type"),
                class_id=class_ids[class_name],
                pred_row_id=pred.id if pred else None,
                gt_row_id=gt.id if gt else None,
                iou=float(iou) if iou is not None else None,
                score=float(score) if score is not None else None,
            )
        )

    metric_rows = metrics_data.get("rows", [])
    for row in metric_rows:
        class_name = row.get("class")
        if class_name is None and "class_id" in row:
            metric_class_id = int(row["class_id"])
            if metric_class_id not in set(class_ids.values()):
                raise ValueError(f"Unknown metric class_id: {metric_class_id}")
        elif class_name in class_ids:
            metric_class_id = class_ids[class_name]
        else:
            raise ValueError(f"Unknown metric class: {class_name!r}")
        db.add(
            Metric(
                run_id=run.id,
                slice_key=row.get("slice", "all"),
                class_id=metric_class_id,
                n_images=int(row["n_images"]),
                n_gt=int(row["n_gt"]),
                map50=row.get("mAP50"),
                map50_95=row.get("mAP50_95"),
                precision=row.get("precision"),
                recall=row.get("recall"),
            )
        )
    return run.id
