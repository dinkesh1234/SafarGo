"""CLI entrypoint to execute SafarGo's independent AI data pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.pipeline import run_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo AI Data Processing Pipeline")
    parser.add_argument(
        "--input",
        type=Path,
        default=AI_ROOT / "Tests" / "fixtures" / "synthetic_destinations.jsonl",
        help="Path to input JSONL file (defaults to clearly labeled synthetic test fixture).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Optional override for AI Data directory (or set SAFARGO_AI_DATA_DIR).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report stats without writing output dataset files.",
    )
    args = parser.parse_args()

    paths = AIDataPaths.from_root(args.data_dir)
    report = run_pipeline(input_jsonl=args.input, data_paths=paths, write_outputs=not args.dry_run)
    print(json.dumps(asdict(report), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
