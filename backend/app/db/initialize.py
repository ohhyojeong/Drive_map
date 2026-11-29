from app.db.database import Base, SessionLocal, engine
from app.db.models import Class

CLASS_NAMES = (
    "pedestrian",
    "rider",
    "car",
    "truck",
    "bus",
    "train",
    "motorcycle",
    "bicycle",
    "traffic_light",
    "traffic_sign",
)


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as db:
        existing = {row.name for row in db.query(Class).all()}
        if "all" not in existing:
            db.add(Class(id=0, name="all"))
        for class_id, name in enumerate(CLASS_NAMES, start=1):
            if name not in existing:
                db.add(Class(id=class_id, name=name))
