from sqlalchemy.orm import Session

from app.db.crud.matches import list_matches
from app.db.models import Dataset, Image, Match, Run


def run_matches(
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
    return list_matches(
        db,
        run,
        dataset,
        page=page,
        page_size=page_size,
        outcome=outcome,
        class_name=class_name,
        weather=weather,
        scene=scene,
        timeofday=timeofday,
    )
