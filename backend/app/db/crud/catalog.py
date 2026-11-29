from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Class, Dataset, Image, Metric, Run


def list_datasets(db: Session) -> list[Dataset]:
    return list(db.scalars(select(Dataset).order_by(Dataset.dataset_key)))


def get_dataset(db: Session, dataset_key: str) -> Dataset | None:
    return db.scalar(select(Dataset).where(Dataset.dataset_key == dataset_key))


def list_runs(db: Session) -> list[Run]:
    return list(db.scalars(select(Run).order_by(Run.started_at.desc(), Run.run_id)))


def get_run(db: Session, run_id: str) -> Run | None:
    return db.scalar(select(Run).where(Run.run_id == run_id))


def list_classes(db: Session) -> list[Class]:
    return list(db.scalars(select(Class)))


def get_metrics(db: Session, run_db_id: int) -> list[tuple[Metric, str]]:
    statement = (
        select(Metric, Class.name)
        .join(Class, Metric.class_id == Class.id)
        .where(Metric.run_id == run_db_id)
        .order_by(Metric.slice_key, Metric.class_id)
    )
    return list(db.execute(statement).all())


def count_dataset_images(db: Session, dataset_id: int) -> int:
    return (
        db.scalar(select(func.count(Image.id)).where(Image.dataset_id == dataset_id))
        or 0
    )
