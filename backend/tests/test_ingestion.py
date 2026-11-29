from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import Class, Dataset, GTBox, Match, Metric, Prediction, Run
from app.services.ingestion import ingest_dataset, ingest_run


def make_database():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all(
            [Class(id=0, name="all")]
            + [
                Class(id=index, name=name)
                for index, name in enumerate(
                    (
                        "pedestrian",
                        "rider",
                        "car",
                        "truck",
                        "bus",
                        "train",
                        "motorcycle",
                        "bicycle",
                        "traffic_light",
                        "traffic_sign",
                    ),
                    start=1,
                )
            ]
        )
        db.commit()
    return engine


def test_ingest_dataset_and_run_json_contract(tmp_path):
    engine = make_database()
    data_root = tmp_path.resolve()
    image_path = data_root / "raw" / "frame.jpg"
    image_path.parent.mkdir()
    image_path.write_bytes(b"fixture")
    manifest = [
        {
            "image_key": "frame",
            "file": "raw/frame.jpg",
            "width": 20,
            "height": 20,
            "split": "val",
            "weather": "clear",
            "scene": "city street",
            "timeofday": "daytime",
        }
    ]
    gt = [
        {
            "gt_id": "frame:0",
            "image_key": "frame",
            "class": "car",
            "bbox": [0, 0, 10, 10],
            "occluded": False,
            "truncated": False,
        }
    ]

    with Session(engine) as db:
        with db.begin():
            dataset_id = ingest_dataset(
                db,
                dataset_key="fixture",
                dataset_name="Fixture",
                split="val",
                data_root=data_root,
                manifest_rows=manifest,
                gt_rows=gt,
            )
        run_data = {
            "run_id": "model_fixture_test",
            "dataset_key": "fixture",
            "model_name": "Fixture detector",
            "model_family": "test",
            "imgsz": 640,
            "conf_thres": 0.001,
        }
        prediction_rows = [
            {
                "pred_id": "frame:pred:0",
                "image_key": "frame",
                "class": "car",
                "score": 0.8,
                "bbox": [0, 0, 10, 10],
            }
        ]
        match_rows = [
            {
                "image_key": "frame",
                "outcome": "TP",
                "class": "car",
                "pred_id": "frame:pred:0",
                "gt_id": "frame:0",
                "iou": 1.0,
                "score": 0.8,
                "error_type": None,
            }
        ]
        metrics = {
            "rows": [
                {
                    "slice": "all",
                    "class": "all",
                    "n_images": 1,
                    "n_gt": 1,
                    "mAP50": 1.0,
                    "mAP50_95": 1.0,
                    "precision": 1.0,
                    "recall": 1.0,
                }
            ]
        }
        with db.begin():
            run_db_id = ingest_run(
                db,
                run_data=run_data,
                predictions=prediction_rows,
                matches=match_rows,
                metrics_data=metrics,
            )
        assert db.get(Dataset, dataset_id).image_count == 1
        assert db.query(GTBox).count() == 1
        assert db.query(Prediction).filter(Prediction.run_id == run_db_id).count() == 1
        match = db.query(Match).filter(Match.run_id == run_db_id).one()
        assert match.outcome == "TP" and match.gt_row_id is not None
        assert db.query(Metric).filter(Metric.run_id == run_db_id).one().map50 == 1.0
        assert db.query(Run).filter(Run.run_id == run_data["run_id"]).count() == 1
