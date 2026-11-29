from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DatasetRead(ORMModel):
    id: int
    dataset_key: str
    name: str
    split: str
    image_count: int
    root_path: str


class ClassBox(BaseModel):
    id: int
    name: str


class BoxRead(BaseModel):
    id: int | None = None
    box_id: str | None = None
    class_name: str
    bbox: list[float]
    score: float | None = None
    outcome: str | None = None
    iou: float | None = None
    error_type: str | None = None


class ImageRead(BaseModel):
    image_key: str
    file_path: str
    width: int
    height: int
    weather: str
    scene: str
    timeofday: str
    gt_boxes: list[BoxRead] = Field(default_factory=list)
    predictions: list[BoxRead] = Field(default_factory=list)


class PageRead(BaseModel):
    items: list[ImageRead]
    page: int
    page_size: int
    total: int


class RunRead(ORMModel):
    run_id: str
    dataset_key: str
    model_name: str
    model_family: str
    pretrained_on: str | None
    finetuned: bool
    dataset_id: int
    imgsz: int
    conf_thres: float
    latency_ms: float | None
    started_at: datetime | None
    finished_at: datetime | None
    notes: str | None


class MetricRead(BaseModel):
    slice: str
    class_id: int
    class_name: str
    n_images: int
    n_gt: int
    mAP50: float | None
    mAP50_95: float | None
    precision: float | None
    recall: float | None


class HealthRead(BaseModel):
    status: str
