from pathlib import Path

from fastapi import HTTPException

from app.core.config import settings
from app.db.models import Image


def image_file_path(image: Image) -> Path:
    root = Path(settings.data_root).resolve()
    path = (root / image.file_path).resolve()
    if not path.is_relative_to(root):
        raise HTTPException(
            status_code=400, detail="Image path is outside the configured data root"
        )
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image file not found")
    return path
