"""CLI runner for reusable multi-source factual verification of any configured region."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.regional_verifier import run_gujarat_verification
from Processing.storage import CanonicalRegionPaths


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo Reusable Multi-Source Regional Verifier")
    parser.add_argument("--region-config", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--shared-cache-dir", type=Path, default=None)
    parser.add_argument("--dataset-version", type=str, default="2.2.0")
    args = parser.parse_args()

    cfg = json.loads(args.region_config.read_text(encoding="utf-8"))
    paths = AIDataPaths.from_root(args.data_dir)
    rp = CanonicalRegionPaths.for_region(paths, cfg["country"], cfg["state"])
    shared_cache = args.shared_cache_dir or (paths.metadata / "_shared_cache")

    report = run_gujarat_verification(
        region_config=cfg,
        region_paths=rp,
        shared_cache=shared_cache,
        dataset_version=args.dataset_version,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
