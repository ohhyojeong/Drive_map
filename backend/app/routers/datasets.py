from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.schemas.responses import DatasetRead
from app.services.catalog import dataset_or_404, datasets

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("", response_model=list[DatasetRead])
def list_datasets(db: Annotated[Session, Depends(get_db)]) -> list[DatasetRead]:
    return [DatasetRead.model_validate(item) for item in datasets(db)]


@router.get("/{dataset_key}", response_model=DatasetRead)
def get_dataset(
    dataset_key: str, db: Annotated[Session, Depends(get_db)]
) -> DatasetRead:
    dataset = dataset_or_404(db, dataset_key)
    return DatasetRead.model_validate(dataset)
