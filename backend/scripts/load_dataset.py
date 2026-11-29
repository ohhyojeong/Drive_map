"""Load converted dataset JSONL files into the database."""

import argparse
from pathlib import Path

from app.core.config import settings
from app.db.database import SessionLocal
from app.db.initialize import initialize_database
from app.services.ingestion import ingest_dataset, read_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-key", required=True)
    parser.add_argument(
        "--processed-root", type=Path, default=Path("../data/processed")
    )
    parser.add_argument("--data-root", type=Path, default=Path(settings.data_root))
    parser.add_argument("--name", default=None)
    parser.add_argument("--split", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dataset_dir = args.processed_root / args.dataset_key
    meta_path = dataset_dir / "meta.json"
    import json

    if not meta_path.is_file():
        raise FileNotFoundError(f"Dataset metadata not found: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("dataset_key") != args.dataset_key:
        raise ValueError("meta.json dataset_key does not match --dataset-key")
    initialize_database()
    with SessionLocal.begin() as db:
        image_count = ingest_dataset(
            db,
            dataset_key=args.dataset_key,
            dataset_name=args.name or args.dataset_key,
            split=args.split or meta.get("split", "unknown"),
            data_root=args.data_root.resolve(),
            manifest_rows=read_jsonl(dataset_dir / "manifest.jsonl"),
            gt_rows=read_jsonl(dataset_dir / "gt.jsonl"),
        )
    print(f"Loaded dataset {args.dataset_key}: {image_count} images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
