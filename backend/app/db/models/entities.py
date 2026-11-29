from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Class(Base):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    split: Mapped[str] = mapped_column(String(32))
    image_count: Mapped[int] = mapped_column(Integer, default=0)
    root_path: Mapped[str] = mapped_column(String(1024))
    images: Mapped[list["Image"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    runs: Mapped[list["Run"]] = relationship(back_populates="dataset")


class Image(Base):
    __tablename__ = "images"
    __table_args__ = (
        UniqueConstraint("dataset_id", "image_key", name="uq_images_dataset_key"),
        Index("ix_images_dataset_conditions", "dataset_id", "timeofday", "weather"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), index=True
    )
    image_key: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(1024))
    thumb_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    weather: Mapped[str] = mapped_column(String(64), default="undefined")
    scene: Mapped[str] = mapped_column(String(128), default="undefined")
    timeofday: Mapped[str] = mapped_column(String(64), default="undefined")
    dataset: Mapped[Dataset] = relationship(back_populates="images")
    gt_boxes: Mapped[list["GTBox"]] = relationship(
        back_populates="image", cascade="all, delete-orphan"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="image", cascade="all, delete-orphan"
    )


class GTBox(Base):
    __tablename__ = "gt_boxes"
    __table_args__ = (Index("ix_gt_class_size", "class_id", "size_bucket"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_id: Mapped[int] = mapped_column(
        ForeignKey("images.id", ondelete="CASCADE"), index=True
    )
    gt_id: Mapped[str] = mapped_column(String(300))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    area: Mapped[float] = mapped_column(Float)
    size_bucket: Mapped[str] = mapped_column(String(16))
    occluded: Mapped[bool] = mapped_column(Boolean, default=False)
    truncated: Mapped[bool] = mapped_column(Boolean, default=False)
    image: Mapped[Image] = relationship(back_populates="gt_boxes")


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    model_name: Mapped[str] = mapped_column(String(255))
    model_family: Mapped[str] = mapped_column(String(128))
    pretrained_on: Mapped[str | None] = mapped_column(String(128), nullable=True)
    finetuned: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_run_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id"))
    imgsz: Mapped[int] = mapped_column(Integer)
    conf_thres: Mapped[float] = mapped_column(Float)
    nms_iou: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    dataset: Mapped[Dataset] = relationship(back_populates="runs")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_run_image", "run_id", "image_id"),
        Index("ix_predictions_run_class_score", "run_id", "class_id", "score"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id", ondelete="CASCADE"))
    pred_id: Mapped[str] = mapped_column(String(300))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    score: Mapped[float] = mapped_column(Float)
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    run: Mapped[Run] = relationship(back_populates="predictions")
    image: Mapped[Image] = relationship(back_populates="predictions")


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        Index("ix_matches_run_outcome_class", "run_id", "outcome", "class_id"),
        Index("ix_matches_run_image", "run_id", "image_id"),
        Index("ix_matches_gt_run", "gt_row_id", "run_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id", ondelete="CASCADE"))
    outcome: Mapped[str] = mapped_column(String(2))
    error_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    pred_row_id: Mapped[int | None] = mapped_column(
        ForeignKey("predictions.id"), nullable=True
    )
    gt_row_id: Mapped[int | None] = mapped_column(
        ForeignKey("gt_boxes.id"), nullable=True
    )
    iou: Mapped[float | None] = mapped_column(Float, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)


class Metric(Base):
    __tablename__ = "metrics"
    __table_args__ = (
        UniqueConstraint(
            "run_id", "slice_key", "class_id", name="uq_metrics_run_slice_class"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"))
    slice_key: Mapped[str] = mapped_column(String(255))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    n_images: Mapped[int] = mapped_column(Integer)
    n_gt: Mapped[int] = mapped_column(Integer)
    map50: Mapped[float | None] = mapped_column(Float, nullable=True)
    map50_95: Mapped[float | None] = mapped_column(Float, nullable=True)
    precision: Mapped[float | None] = mapped_column(Float, nullable=True)
    recall: Mapped[float | None] = mapped_column(Float, nullable=True)
