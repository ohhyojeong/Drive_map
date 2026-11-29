from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Dataset, Image, Match, Prediction


def list_images(
    db: Session,
    dataset: Dataset,
    *,
    page: int,
    page_size: int,
    weather: str | None,
    scene: str | None,
    timeofday: str | None,
) -> tuple[list[Image], int]:
    query = select(Image).where(Image.dataset_id == dataset.id)
    for column, value in (
        (Image.weather, weather),
        (Image.scene, scene),
        (Image.timeofday, timeofday),
    ):
        if value:
            query = query.where(column == value)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(Image.image_key).offset((page - 1) * page_size).limit(page_size)
    )
    return list(rows), total


def get_image(db: Session, dataset_id: int, image_key: str) -> Image | None:
    return db.scalar(
        select(Image).where(
            Image.dataset_id == dataset_id, Image.image_key == image_key
        )
    )


def list_image_predictions(
    db: Session, image_id: int, run_db_id: int, conf: float
) -> list[Prediction]:
    return list(
        db.scalars(
            select(Prediction).where(
                Prediction.image_id == image_id,
                Prediction.run_id == run_db_id,
                Prediction.score >= conf,
            )
        )
    )


def list_image_matches(db: Session, image_id: int, run_db_id: int) -> list[Match]:
    return list(
        db.scalars(
            select(Match).where(Match.image_id == image_id, Match.run_id == run_db_id)
        )
    )
