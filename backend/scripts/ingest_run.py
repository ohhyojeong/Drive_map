"""Validate and ingest one experiments/runs/{run_id} directory."""

import argparse
import json
from pathlib import Path

from app.db.database import SessionLocal
from app.db.initialize import initialize_database
from app.services.ingestion import ingest_run, read_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--min-confidence", type=float, default=0.1)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    run_path = args.run_dir / "run.json"
    metrics_path = args.run_dir / "metrics.json"
    if not run_path.is_file():
        raise FileNotFoundError(f"Run metadata not found: {run_path}")
    if not metrics_path.is_file():
        raise FileNotFoundError(f"Metrics file not found: {metrics_path}")
    run_data = json.loads(run_path.read_text(encoding="utf-8"))
    metrics_data = json.loads(metrics_path.read_text(encoding="utf-8"))
    initialize_database()
    with SessionLocal.begin() as db:
        ingest_run(
            db,
            run_data=run_data,
            predictions=read_jsonl(args.run_dir / "predictions.jsonl"),
            matches=read_jsonl(args.run_dir / "matches.jsonl"),
            metrics_data=metrics_data,
            min_confidence=args.min_confidence,
        )
    print(f"Ingested run {run_data['run_id']} (min confidence {args.min_confidence:g})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
