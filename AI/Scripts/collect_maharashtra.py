"""CLI runner for SafarGo Maharashtra Travel Data Collection (Pilot & 36-District Expansion)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.wikidata_collector import RetryConfig, WikidataCollector
from Collectors.wikimedia_verifier import WikimediaCrossVerifier
from Config.paths import AIDataPaths
from Processing.regional_pipeline import process_regional_dataset


def load_region_config(region_file: str = "maharashtra.json") -> dict:
    path = AI_ROOT / "Config" / "regions" / region_file
    return json.loads(path.read_text(encoding="utf-8"))


def load_existing_raw(raw_path: Path) -> dict[str, dict]:
    existing: dict[str, dict] = {}
    if not raw_path.is_file():
        return existing
    with raw_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            text = line.strip()
            if not text:
                continue
            rec = json.loads(text)
            if rec.get("id"):
                existing[rec["id"]] = rec
    return existing


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo Maharashtra Travel Data Collector")
    parser.add_argument("--region-config", default="maharashtra.json")
    parser.add_argument("--mode", choices=["pilot", "expand", "offline-process"], default="pilot")
    parser.add_argument("--limit", type=int, default=120, help="Total target across category queries")
    parser.add_argument("--per-district-limit", type=int, default=0, help="Records per district (expand mode)")
    parser.add_argument("--verify-limit", type=int, default=0, help="Cross-check N records via Wikipedia REST API")
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()

    region_config = load_region_config(args.region_config)
    data_paths = AIDataPaths.from_root(args.data_dir)
    dirs = data_paths.ensure_regional_dirs(
        country=region_config.get("country", "India"),
        state=region_config.get("state", "Maharashtra"),
    )
    raw_path = dirs["raw"] / "wikidata_raw.jsonl"
    existing = load_existing_raw(raw_path)

    started = time.monotonic()
    warnings: list[str] = []

    if args.mode == "offline-process":
        records = sorted(existing.values(), key=lambda r: r["id"])
    else:
        collector = WikidataCollector(
            region_config=region_config,
            cache_dir=dirs["cache"],
            checkpoint_path=dirs["metadata"] / "checkpoint.json",
            retry_config=RetryConfig(timeout_sec=35.0, max_retries=2, backoff_base_sec=1.5, min_interval_sec=0.8),
        )
        per_dist = args.per_district_limit if args.mode == "expand" else 0
        cat_limit = args.limit if args.mode == "pilot" else max(args.limit, 600)
        result = collector.collect(
            region=f"{region_config['state']}, {region_config['country']}",
            limit=cat_limit,
            per_district_limit=per_dist,
            include_flagships=True,
            resume=not args.no_resume,
            existing_records=existing,
        )
        records = result.records
        warnings.extend(result.warnings)
        print(
            f"[Collector] queries={collector.stats.queries_executed} cache_hits={collector.stats.cache_hits} "
            f"retries={collector.stats.retries} errors={len(collector.stats.errors)} collected={len(records)}"
        )

    if args.verify_limit > 0 and records:
        verifier = WikimediaCrossVerifier(cache_dir=dirs["cache"], min_interval_sec=0.2)
        verified_count = 0
        updated: list[dict] = []
        for rec in records:
            if (
                verified_count < args.verify_limit
                and rec.get("verification_status") in ("SOURCE_COLLECTED", "SCHEMA_VALIDATED")
                and (rec.get("source_identifiers") or {}).get("enwiki_url")
            ):
                new_rec = verifier.verify_record(rec)
                if new_rec.get("verification_status") in ("CROSS_SOURCE_VERIFIED", "NEEDS_REVIEW"):
                    verified_count += 1
                updated.append(new_rec)
            else:
                updated.append(rec)
        records = updated
        print(f"[Verifier] cross-source checked={verified_count}")

    duration = time.monotonic() - started
    stats = process_regional_dataset(
        raw_records=records,
        region_config=region_config,
        data_paths=data_paths,
        collection_duration_sec=duration,
    )
    if warnings:
        stats["collector_warnings"] = warnings
        (dirs["metadata"] / "collection_stats.json").write_text(
            json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
