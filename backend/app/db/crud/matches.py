from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Class, Dataset, Image, Match, Run


def list_matches(
    db: Session,
    run: Run,
    dataset: Dataset,
    *,
    page: int,
    page_size: int,
    outcome: str | None,
    class_name: str | None,
    weather: str | None,
    scene: str | None,
    timeofday: str | None,
) -> tuple[list[tuple[Match, Image, str]], int]:
    query = (
        select(Match, Image, Class.name)
        .join(Image, Match.image_id == Image.id)
        .join(Class, Match.class_id == Class.id)
        .where(Match.run_id == run.id, Image.dataset_id == dataset.id)
    )
    if outcome:
        query = query.where(Match.outcome == outcome)
    if class_name:
        query = query.where(Class.name == class_name)
    if weather:
        query = query.where(Image.weather == weather)
    if scene:
        query = query.where(Image.scene == scene)
    if timeofday:
        query = query.where(Image.timeofday == timeofday)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(Image.image_key, Match.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(rows.all()), total
