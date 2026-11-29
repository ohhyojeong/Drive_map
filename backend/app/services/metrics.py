from sqlalchemy.orm import Session

from app.db.crud.catalog import get_metrics


def run_metrics(db: Session, run_db_id: int) -> list[dict]:
    return [
        {
            "slice": metric.slice_key,
            "class_id": metric.class_id,
            "class_name": class_name,
            "n_images": metric.n_images,
            "n_gt": metric.n_gt,
            "mAP50": metric.map50,
            "mAP50_95": metric.map50_95,
            "precision": metric.precision,
            "recall": metric.recall,
        }
        for metric, class_name in get_metrics(db, run_db_id)
    ]
