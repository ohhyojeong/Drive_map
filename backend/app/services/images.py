from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.crud import catalog
from app.db.crud import images as crud
from app.db.models import Dataset, Image, Run


def dataset_images(
    db: Session,
    dataset: Dataset,
    *,
    page: int,
    page_size: int,
    weather: str | None,
    scene: str | None,
    timeofday: str | None,
) -> tuple[list[Image], int]:
    return crud.list_images(
        db,
        dataset,
        page=page,
        page_size=page_size,
        weather=weather,
        scene=scene,
        timeofday=timeofday,
    )


def image_or_404(db: Session, dataset: Dataset, image_key: str) -> Image:
    image = crud.get_image(db, dataset.id, image_key)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return image


def box_payload(
    db: Session, image: Image, run: Run | None, conf: float
) -> tuple[list[dict], list[dict]]:
    classes = {row.id: row.name for row in catalog.list_classes(db)}
    gt_boxes = [
        {
            "id": box.id,
            "box_id": box.gt_id,
            "class_name": classes[box.class_id],
            "bbox": [box.x1, box.y1, box.x2, box.y2],
        }
        for box in image.gt_boxes
    ]
    predictions: list[dict] = []
    if run:
        matches = {
            row.pred_row_id: row
            for row in crud.list_image_matches(db, image.id, run.id)
        }
        predictions = [
            {
                "id": box.id,
                "box_id": box.pred_id,
                "class_name": classes[box.class_id],
                "bbox": [box.x1, box.y1, box.x2, box.y2],
                "score": box.score,
                "outcome": matches[box.id].outcome if box.id in matches else None,
                "iou": matches[box.id].iou if box.id in matches else None,
                "error_type": matches[box.id].error_type if box.id in matches else None,
            }
            for box in crud.list_image_predictions(db, image.id, run.id, conf)
        ]
    return gt_boxes, predictions
