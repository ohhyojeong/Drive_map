from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Image
from app.db.schemas.responses import BoxRead, ImageRead, PageRead
from app.services.catalog import dataset_or_404, run_or_404
from app.services.images import box_payload, dataset_images, image_or_404
from app.services.storage import image_file_path

router = APIRouter(tags=["images"])


@router.get("/datasets/{dataset_key}/images", response_model=PageRead)
def list_images(
    dataset_key: str,
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    weather: str | None = None,
    scene: str | None = None,
    timeofday: str | None = None,
) -> PageRead:
    dataset = dataset_or_404(db, dataset_key)
    images, total = dataset_images(
        db,
        dataset,
        page=page,
        page_size=page_size,
        weather=weather,
        scene=scene,
        timeofday=timeofday,
    )
    return PageRead(
        items=[_image_response(image) for image in images],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/datasets/{dataset_key}/images/{image_key}", response_model=ImageRead)
def get_image(
    dataset_key: str,
    image_key: str,
    db: Annotated[Session, Depends(get_db)],
    run_id: str | None = None,
    conf: float = Query(0.25, ge=0.0, le=1.0),
) -> ImageRead:
    dataset = dataset_or_404(db, dataset_key)
    image = image_or_404(db, dataset, image_key)
    run = run_or_404(db, run_id) if run_id else None
    if run and run.dataset_id != dataset.id:
        raise HTTPException(
            status_code=400, detail="Run belongs to a different dataset"
        )
    gt_boxes, predictions = box_payload(db, image, run, conf)
    return _image_response(image, gt_boxes, predictions)


@router.get("/datasets/{dataset_key}/images/{image_key}/file")
def get_image_file(
    dataset_key: str,
    image_key: str,
    db: Annotated[Session, Depends(get_db)],
) -> FileResponse:
    dataset = dataset_or_404(db, dataset_key)
    image = image_or_404(db, dataset, image_key)
    return FileResponse(image_file_path(image))


def _image_response(
    image: Image,
    gt_boxes: list[dict] | None = None,
    predictions: list[dict] | None = None,
) -> ImageRead:
    return ImageRead(
        image_key=image.image_key,
        file_path=image.file_path,
        width=image.width,
        height=image.height,
        weather=image.weather,
        scene=image.scene,
        timeofday=image.timeofday,
        gt_boxes=[BoxRead(**box) for box in (gt_boxes or [])],
        predictions=[BoxRead(**box) for box in (predictions or [])],
    )
