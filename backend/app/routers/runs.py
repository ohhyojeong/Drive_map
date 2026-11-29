from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.schemas.responses import RunRead
from app.services.catalog import dataset_or_404, run_or_404, runs
from app.services.matches import run_matches

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("", response_model=list[RunRead])
def list_runs(db: Annotated[Session, Depends(get_db)]) -> list[RunRead]:
    return [
        RunRead.model_validate(
            {**item.__dict__, "dataset_key": item.dataset.dataset_key}
        )
        for item in runs(db)
    ]


@router.get("/{run_id}/matches")
def get_run_matches(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    outcome: str | None = Query(None, pattern="^(TP|FP|FN)$"),
    class_name: str | None = None,
    weather: str | None = None,
    scene: str | None = None,
    timeofday: str | None = None,
) -> dict:
    run = run_or_404(db, run_id)
    dataset = dataset_or_404(db, run.dataset.dataset_key)
    matches, total = run_matches(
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
    items = [
        {
            "image_key": image.image_key,
            "outcome": match.outcome,
            "error_type": match.error_type,
            "class": class_name_value,
            "pred_row_id": match.pred_row_id,
            "gt_row_id": match.gt_row_id,
            "iou": match.iou,
            "score": match.score,
            "weather": image.weather,
            "timeofday": image.timeofday,
        }
        for match, image, class_name_value in matches
    ]
    return {"items": items, "page": page, "page_size": page_size, "total": total}
