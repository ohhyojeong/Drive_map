"""BDD100K 탐지 라벨을 프로젝트 공통 포맷으로 변환하는 CLI.

저장소 루트에서 실행:

    python -m ai.scripts.convert_bdd \\
        --labels data/raw/bdd100k/labels/det_20/det_val.json \\
        --images-dir data/raw/bdd100k/images/100k/val \\
        --split val --dataset-key bdd100k_val

학습용 서브셋(예: 10,000장)을 뽑을 때:

    ... --split train --dataset-key bdd100k_train10k --sample 10000 --seed 42

출력 (data/processed/{dataset-key}/):
    manifest.jsonl  이미지당 한 줄
    gt.jsonl        박스당 한 줄
    meta.json       schema_version, 출처, 개수, 속성 분포
그리고 data/processed/classes.json (클래스 id 1~10, 0은 'all' 용도로 예약).

manifest 의 "file" 은 --data-root(기본 data) 기준 상대 경로다.
라벨 파일 경로와 이름은 BDD100K 다운로드 방식에 따라 다를 수 있으니
직접 확인해서 인자로 넘긴다.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from ai.preprocessing.bdd100k import CLASSES, ConvertStats, convert_frame

SCHEMA_VERSION = 1


def load_frames(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "frames" in data:  # scalabel 형식 대비
        data = data["frames"]
    if not isinstance(data, list):
        raise ValueError(f"예상하지 못한 라벨 파일 구조: {path}")
    return data


def read_image_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:  # 헤더만 읽는다
        return im.size  # (width, height)


def write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def classes_payload() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "classes": [{"id": i, "name": n} for i, n in enumerate(CLASSES, start=1)],
        "note": "id 0 is reserved for 'all' in metrics",
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="BDD100K 탐지 라벨 -> manifest/gt 변환")
    p.add_argument("--labels", required=True, help="BDD100K 탐지 라벨 json 경로")
    p.add_argument("--images-dir", required=True, help="이미지가 들어 있는 폴더")
    p.add_argument("--split", required=True, help="manifest 에 기록할 split 이름 (train/val)")
    p.add_argument("--dataset-key", required=True, help="출력 폴더/식별자. 예: bdd100k_val")
    p.add_argument("--data-root", default="data", help="manifest file 경로의 기준 폴더")
    p.add_argument("--out-root", default="data/processed", help="출력 루트")
    p.add_argument("--sample", type=int, default=None, help="무작위로 N장만 사용")
    p.add_argument("--seed", type=int, default=42, help="--sample 시드")
    p.add_argument("--skip-missing", action="store_true", help="이미지 파일이 없는 프레임은 건너뜀")
    return p


def print_summary(stats: ConvertStats, total_in: int, missing: list[str], out_dir: Path) -> None:
    print(f"\n변환 완료 -> {out_dir}")
    print(f"  라벨 파일 프레임 수: {total_in}")
    print(f"  변환된 이미지: {stats.frames}  (이미지 파일 없음으로 건너뜀: {len(missing)})")
    print(f"  GT 박스: {stats.boxes_kept}")
    print(f"  이미지 경계로 잘린 박스: {stats.boxes_clipped}")
    print(f"  너무 작아서 버린 박스: {stats.boxes_dropped_tiny}")
    if stats.skipped_categories:
        print(f"  대상 아닌 카테고리(건너뜀): {dict(stats.skipped_categories)}")
    print("  클래스별 박스 수:")
    for name in CLASSES:
        print(f"    {name:14s} {stats.class_counts.get(name, 0):>9d}")
    for title, counter in (
        ("timeofday", stats.timeofday),
        ("weather", stats.weather),
        ("scene", stats.scene),
    ):
        print(f"  {title} 이미지 수: {dict(counter.most_common())}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    labels_path = Path(args.labels)
    images_dir = Path(args.images_dir)
    data_root = Path(args.data_root)
    out_root = Path(args.out_root)
    out_dir = out_root / args.dataset_key

    # classes.json 이 이미 있으면 내용이 같은지 먼저 확인한다 (쓰기 전에 실패시키기 위해)
    classes_path = out_root / "classes.json"
    payload = classes_payload()
    if classes_path.exists():
        existing = json.loads(classes_path.read_text(encoding="utf-8"))
        if existing != payload:
            print(f"오류: {classes_path} 가 현재 클래스 정의와 다릅니다. 직접 확인하세요.")
            return 1

    frames = load_frames(labels_path)
    total_in = len(frames)
    if args.sample is not None:
        rng = random.Random(args.seed)
        frames = rng.sample(frames, min(args.sample, len(frames)))
    frames = sorted(frames, key=lambda fr: fr["name"])

    # 1) 아무것도 쓰기 전에 이미지 존재 여부를 전부 확인한다
    items: list[tuple[dict, Path]] = []
    missing: list[str] = []
    for fr in frames:
        img_path = images_dir / fr["name"]
        if img_path.is_file():
            items.append((fr, img_path))
        else:
            missing.append(fr["name"])
    if missing and not args.skip_missing:
        print(f"오류: 이미지 파일 {len(missing)}개가 없습니다. 예: {missing[:5]}")
        print("일부만 받았다면 --skip-missing 을 쓰세요.")
        return 1

    # 2) 변환
    stats = ConvertStats()
    manifest_rows: list[dict] = []
    gt_rows: list[dict] = []
    seen_keys: set[str] = set()
    for fr, img_path in items:
        width, height = read_image_size(img_path)
        file_rel = Path(os.path.relpath(img_path, data_root)).as_posix()
        m_row, g_rows = convert_frame(
            fr, file=file_rel, width=width, height=height, split=args.split, stats=stats
        )
        if m_row["image_key"] in seen_keys:
            raise ValueError(f"image_key 중복: {m_row['image_key']}")
        seen_keys.add(m_row["image_key"])
        manifest_rows.append(m_row)
        gt_rows.extend(g_rows)

    # 3) 쓰기
    out_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(out_dir / "manifest.jsonl", manifest_rows)
    write_jsonl(out_dir / "gt.jsonl", gt_rows)
    if not classes_path.exists():
        classes_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    meta = {
        "schema_version": SCHEMA_VERSION,
        "dataset_key": args.dataset_key,
        "source": "bdd100k",
        "split": args.split,
        "labels_file": str(labels_path),
        "sample": {"n": args.sample, "seed": args.seed} if args.sample is not None else None,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "counts": {
            "images": stats.frames,
            "boxes": stats.boxes_kept,
            "boxes_clipped": stats.boxes_clipped,
            "boxes_dropped_tiny": stats.boxes_dropped_tiny,
            "images_missing_file": len(missing),
            "skipped_categories": dict(stats.skipped_categories),
            "per_class": {n: stats.class_counts.get(n, 0) for n in CLASSES},
        },
        "attributes": {
            "timeofday": dict(stats.timeofday),
            "weather": dict(stats.weather),
            "scene": dict(stats.scene),
        },
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print_summary(stats, total_in, missing, out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
