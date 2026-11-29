from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.schemas.responses import MetricRead
from app.services.catalog import run_or_404
from app.services.metrics import run_metrics

router = APIRouter(tags=["metrics"])


@router.get("/runs/{run_id}/metrics", response_model=list[MetricRead])
def get_run_metrics(
    run_id: str, db: Annotated[Session, Depends(get_db)]
) -> list[MetricRead]:
    run = run_or_404(db, run_id)
    return [MetricRead(**row) for row in run_metrics(db, run.id)]
