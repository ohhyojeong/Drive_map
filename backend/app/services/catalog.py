from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.crud import catalog as crud
from app.db.models import Dataset, Run


def datasets(db: Session) -> list[Dataset]:
    return crud.list_datasets(db)


def dataset_or_404(db: Session, dataset_key: str) -> Dataset:
    dataset = crud.get_dataset(db, dataset_key)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


def runs(db: Session) -> list[Run]:
    return crud.list_runs(db)


def run_or_404(db: Session, run_id: str) -> Run:
    run = crud.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
