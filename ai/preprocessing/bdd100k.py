"""BDD100K 탐지 라벨 -> 프로젝트 공통 포맷(manifest / gt) 변환 로직.

파일 I/O 없이 순수 함수로만 구성해서 테스트하기 쉽게 만들었다.
파일을 읽고 쓰는 부분은 ai/scripts/convert_bdd.py 가 맡는다.

BDD100K 프레임 하나의 모양 (필요한 키만):
    {
      "name": "b1c66a42-6f7d68ca.jpg",
      "attributes": {"weather": "clear", "scene": "city street", "timeofday": "daytime"},
      "labels": [
        {"category": "car",
         "attributes": {"occluded": false, "truncated": false},
         "box2d": {"x1": 45.2, "y1": 254.5, "x2": 357.0, "y2": 487.1}},
        {"category": "lane", "poly2d": [...]}          # box2d 없음 -> 건너뜀
      ]
    }
"""

from __future__ import annotations

import os
from collections import Counter
from dataclasses import dataclass, field

# BDD 카테고리 -> 우리 프로젝트 클래스 이름 (순서가 곧 class id 1..10)
CLASS_MAP: dict[str, str] = {
    "pedestrian": "pedestrian",
    "rider": "rider",
    "car": "car",
    "truck": "truck",
    "bus": "bus",
    "train": "train",
    "motorcycle": "motorcycle",
    "bicycle": "bicycle",
    "traffic light": "traffic_light",
    "traffic sign": "traffic_sign",
}
CLASSES: list[str] = list(CLASS_MAP.values())

# 이미지 경계로 자른 뒤 한 변이라도 이 값(px)보다 작으면 GT에서 버린다.
MIN_BOX_SIDE = 1.0
UNDEFINED = "undefined"


@dataclass
class ConvertStats:
    """변환 중 무엇을 버리고 고쳤는지 기록한다. 데이터 이해용 요약에도 쓴다."""

    frames: int = 0
    boxes_kept: int = 0
    boxes_clipped: int = 0
    boxes_dropped_tiny: int = 0
    skipped_categories: Counter = field(default_factory=Counter)
    class_counts: Counter = field(default_factory=Counter)
    weather: Counter = field(default_factory=Counter)
    scene: Counter = field(default_factory=Counter)
    timeofday: Counter = field(default_factory=Counter)


def clip_box(
    x1: float, y1: float, x2: float, y2: float, width: int, height: int
) -> tuple[list[float], bool]:
    """박스를 [0, width] x [0, height] 안으로 자른다. (자른 박스, 바뀌었는지) 반환."""
    x1, x2 = sorted((float(x1), float(x2)))
    y1, y2 = sorted((float(y1), float(y2)))
    cx1 = min(max(x1, 0.0), float(width))
    cx2 = min(max(x2, 0.0), float(width))
    cy1 = min(max(y1, 0.0), float(height))
    cy2 = min(max(y2, 0.0), float(height))
    clipped = (cx1, cy1, cx2, cy2) != (x1, y1, x2, y2)
    return [cx1, cy1, cx2, cy2], clipped


def convert_frame(
    frame: dict,
    *,
    file: str,
    width: int,
    height: int,
    split: str,
    stats: ConvertStats,
) -> tuple[dict, list[dict]]:
    """프레임 하나를 (manifest 한 줄, gt 여러 줄)로 바꾼다."""
    name = frame["name"]
    image_key = os.path.splitext(os.path.basename(name))[0]

    attrs = frame.get("attributes") or {}
    weather = attrs.get("weather") or UNDEFINED
    scene = attrs.get("scene") or UNDEFINED
    timeofday = attrs.get("timeofday") or UNDEFINED

    manifest_row = {
        "image_key": image_key,
        "file": file,
        "width": width,
        "height": height,
        "split": split,
        "weather": weather,
        "scene": scene,
        "timeofday": timeofday,
    }

    gt_rows: list[dict] = []
    for label in frame.get("labels") or []:
        box2d = label.get("box2d")
        if not box2d:  # lane, drivable area 등 박스가 없는 라벨
            continue

        category = label.get("category")
        cls = CLASS_MAP.get(category)
        if cls is None:
            stats.skipped_categories[category] += 1
            continue

        box, clipped = clip_box(
            box2d["x1"], box2d["y1"], box2d["x2"], box2d["y2"], width, height
        )
        if box[2] - box[0] < MIN_BOX_SIDE or box[3] - box[1] < MIN_BOX_SIDE:
            stats.boxes_dropped_tiny += 1
            continue
        if clipped:
            stats.boxes_clipped += 1

        label_attrs = label.get("attributes") or {}
        gt_rows.append(
            {
                "gt_id": f"{image_key}:{len(gt_rows)}",
                "image_key": image_key,
                "class": cls,
                "bbox": [round(v, 2) for v in box],
                "occluded": bool(label_attrs.get("occluded", False)),
                "truncated": bool(label_attrs.get("truncated", False)),
            }
        )
        stats.class_counts[cls] += 1

    stats.frames += 1
    stats.boxes_kept += len(gt_rows)
    stats.weather[weather] += 1
    stats.scene[scene] += 1
    stats.timeofday[timeofday] += 1
    return manifest_row, gt_rows
