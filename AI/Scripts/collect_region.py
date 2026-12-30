"""Unified reusable multi-source regional travel collector for SafarGo.

Works for any Indian state, union territory, or future international country using a single
region config JSON (country, state, state_qid, local_lang, osm_area_iso, geonames_admin1,
ourairports_regions, bounding_box, districts, categories) — zero duplicated collector scripts per state.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.geonames_collector import GeoNamesCollector
from Collectors.osm_collector import OSMOverpassCollector
from Collectors.transport_collector import TransportAirportsCollector
from Collectors.wikidata_collector import RetryConfig, WikidataCollector
from Collectors.wikimedia_verifier import WikimediaCrossVerifier
from Config.paths import AIDataPaths
from Processing.geo_boundaries import RegionBoundaryIndex
from Processing.massive_pipeline import run_massive_pipeline
from Processing.regional_pipeline import build_district_lookup
from Processing.storage import CanonicalRegionPaths

GEOBOUNDARIES_ADM2_URL = (
    "https://www.geoboundaries.org/data/snapshots/"
    "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
    "gbOpen/IND/ADM2/geoBoundaries-IND-ADM2_simplified.geojson"
)
USER_AGENT = "SafarGoTravelCollector/1.0 (https://github.com/dinkesh1234/Mega-Project)"
RAW_SOURCE_NAMES = ("wikidata", "geonames", "ourairports", "openstreetmap", "overturemaps")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def resolve_bulk_cache_dir(region_cache: Path, shared_cache: Path, filename: str, min_bytes: int = 1000) -> Path:
    """Return the cache directory holding a reusable bulk file (region -> shared -> default shared)."""
    rpath = region_cache / filename
    if rpath.is_file() and rpath.stat().st_size >= min_bytes:
        return region_cache
    spath = shared_cache / filename
    if spath.is_file() and spath.stat().st_size >= min_bytes:
        return shared_cache
    shared_cache.mkdir(parents=True, exist_ok=True)
    return shared_cache


def ensure_boundaries_file(region_cache: Path, shared_cache: Path) -> Path | None:
    """Locate or download geoBoundaries IND ADM2 simplified polygons without duplicating per state."""
    filename = "geoBoundaries-IND-ADM2_simplified.geojson"
    chosen_dir = resolve_bulk_cache_dir(region_cache, shared_cache, filename, min_bytes=100_000)
    dest = chosen_dir / filename
    if dest.is_file() and dest.stat().st_size >= 100_000:
        return dest
    try:
        req = urllib.request.Request(GEOBOUNDARIES_ADM2_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=90) as resp:
            dest.write_bytes(resp.read())
        return dest
    except Exception as exc:
        print(f"[Boundaries] WARNING: failed to download ADM2 GeoJSON: {exc}", flush=True)
        return None


def collect_region(
    region_config: dict[str, Any],
    data_paths: AIDataPaths | None = None,
    use_cached_raw_only: bool = False,
    skip_osm: bool = False,
    skip_geonames: bool = False,
    skip_airports: bool = False,
    skip_wikidata: bool = False,
    skip_overture: bool = True,
    verify_wikimedia: bool = False,
    wikidata_limit: int = 1000,
    per_district_wikidata_limit: int = 0,
    shared_cache_dir: Path | None = None,
    overture_release: str | None = None,
    dataset_version: str = "2.1.0",
) -> dict[str, Any]:
    """Run standardized multi-source collection & canonical pipeline for any configured region."""
    started = time.monotonic()
    paths = data_paths or AIDataPaths.from_root()
    country = region_config["country"]
    state = region_config["state"]
    local_lang = region_config.get("local_lang", "mr")
    region_paths = CanonicalRegionPaths.for_region(paths, country, state)
    region_paths.ensure_dirs()
    shared_cache = shared_cache_dir or (paths.metadata / "_shared_cache")
    alias_map, _ = build_district_lookup(region_config)

    boundary_index = None
    bpath = ensure_boundaries_file(region_paths.cache_dir, shared_cache) if not use_cached_raw_only else None
    if use_cached_raw_only:
        cdir = resolve_bulk_cache_dir(
            region_paths.cache_dir, shared_cache, "geoBoundaries-IND-ADM2_simplified.geojson", min_bytes=100_000
        )
        candidate = cdir / "geoBoundaries-IND-ADM2_simplified.geojson"
        bpath = candidate if candidate.is_file() else None
    # Prefer current official OSM admin_level=5 polygons if cached for the region (e.g. Rajasthan 41, MP 55, UP 75 districts).
    raw_low = state.lower()
    slug_low = raw_low.replace(" ", "_")
    cand_raw = region_paths.cache_dir / f"osm_{raw_low}_districts.json"
    cand_slug = region_paths.cache_dir / f"osm_{slug_low}_districts.json"
    if cand_raw.is_file() and (not cand_slug.is_file() or cand_raw.stat().st_size >= cand_slug.stat().st_size):
        osm_poly_path = cand_raw
    else:
        osm_poly_path = cand_slug
    if osm_poly_path.is_file():
        from Processing.regional_verifier import build_updated_gujarat_boundary_index

        boundary_index, _ = build_updated_gujarat_boundary_index(
            geoboundaries_path=bpath or (shared_cache / "geoBoundaries-IND-ADM2_simplified.geojson"),
            osm_split_path=osm_poly_path,
            alias_map=alias_map,
        )
    elif bpath and bpath.is_file():
        boundary_index = RegionBoundaryIndex.from_geojson(bpath, alias_map)

    source_batches: dict[str, list[dict[str, Any]]] = {}

    if use_cached_raw_only:
        for src in RAW_SOURCE_NAMES:
            fpath = region_paths.raw_file(src)
            if fpath.is_file():
                source_batches[src] = load_jsonl(fpath)
    else:
        if not skip_wikidata:
            existing = {r["id"]: r for r in load_jsonl(region_paths.raw_file("wikidata")) if r.get("id")}
            wd = WikidataCollector(
                region_config=region_config,
                cache_dir=region_paths.cache_dir,
                checkpoint_path=region_paths.checkpoint_json,
                retry_config=RetryConfig(timeout_sec=35.0, max_retries=2, backoff_base_sec=1.5, min_interval_sec=0.8),
            )
            res = wd.collect(
                region=f"{state}, {country}",
                limit=wikidata_limit,
                per_district_limit=per_district_wikidata_limit,
                existing_records=existing,
                resume=bool(existing),
            )
            wd_records = res.records
            if verify_wikimedia and wd_records:
                verifier = WikimediaCrossVerifier(cache_dir=region_paths.cache_dir)
                verified_list: list[dict[str, Any]] = []
                for rec in wd_records:
                    if (rec.get("source_identifiers") or {}).get("enwiki_url") and not rec.get("verification_evidence"):
                        verified_list.append(verifier.verify_record(rec))
                    else:
                        verified_list.append(rec)
                wd_records = verified_list
            source_batches["wikidata"] = wd_records
        elif region_paths.raw_file("wikidata").is_file():
            source_batches["wikidata"] = load_jsonl(region_paths.raw_file("wikidata"))

        gn_admin1 = region_config.get("geonames_admin1", "16")
        if not skip_geonames:
            gn_cache = resolve_bulk_cache_dir(region_paths.cache_dir, shared_cache, "geonames_IN.zip", min_bytes=5_000_000)
            gn = GeoNamesCollector(
                cache_dir=gn_cache,
                admin1_code=gn_admin1,
                country=country,
                state=state,
                local_lang=local_lang,
            )
            source_batches["geonames"] = gn.collect().records
        elif region_paths.raw_file("geonames").is_file():
            source_batches["geonames"] = load_jsonl(region_paths.raw_file("geonames"))

        oa_regions = region_config.get("ourairports_regions", ("IN-MH", "IN-MM"))
        if isinstance(oa_regions, list):
            oa_regions = tuple(oa_regions)
        if not skip_airports:
            oa_cache = resolve_bulk_cache_dir(
                region_paths.cache_dir, shared_cache, "ourairports_airports.csv", min_bytes=100_000
            )
            oa = TransportAirportsCollector(
                cache_dir=oa_cache,
                iso_region=oa_regions,
                country=country,
                state=state,
            )
            source_batches["ourairports"] = oa.collect().records
        elif region_paths.raw_file("ourairports").is_file():
            source_batches["ourairports"] = load_jsonl(region_paths.raw_file("ourairports"))

        area_iso = region_config.get("osm_area_iso", "IN-MH")
        if not skip_osm:
            from Collectors.osm_collector import DEFAULT_OVERPASS_BATCHES

            extra_raw = region_config.get("extra_osm_batches") or []
            osm_batches = None
            if extra_raw:
                osm_batches = list(DEFAULT_OVERPASS_BATCHES) + [tuple(b) for b in extra_raw]
            osm = OSMOverpassCollector(cache_dir=region_paths.cache_dir, area_iso=area_iso, country=country, state=state)
            source_batches["openstreetmap"] = osm.collect(batches=osm_batches).records
        elif region_paths.raw_file("openstreetmap").is_file():
            source_batches["openstreetmap"] = load_jsonl(region_paths.raw_file("openstreetmap"))

        if not skip_overture:
            from Collectors.overture_collector import OverturePlacesCollector

            ov = OverturePlacesCollector(
                region_config=region_config,
                cache_dir=shared_cache,
                boundary_index=boundary_index,
                release=overture_release,
            )
            source_batches["overturemaps"] = ov.collect(region=f"{state}, {country}").records
        elif region_paths.raw_file("overturemaps").is_file():
            source_batches["overturemaps"] = load_jsonl(region_paths.raw_file("overturemaps"))

    return run_massive_pipeline(
        source_batches=source_batches,
        region_config=region_config,
        data_paths=paths,
        boundary_index=boundary_index,
        collection_duration_sec=time.monotonic() - started,
        dataset_version=dataset_version,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo Reusable Multi-Source Regional Collector")
    parser.add_argument("--region-config", type=Path, required=True, help="Path to region JSON config")
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--shared-cache-dir", type=Path, default=None)
    parser.add_argument("--offline-rebuild", action="store_true", help="Rebuild canonical outputs from cached raw JSONL")
    parser.add_argument("--skip-osm", action="store_true")
    parser.add_argument("--skip-geonames", action="store_true")
    parser.add_argument("--skip-airports", action="store_true")
    parser.add_argument("--skip-wikidata", action="store_true")
    parser.add_argument("--include-overture", action="store_true", help="Collect Overture Maps Places via DuckDB")
    parser.add_argument("--overture-release", type=str, default=None, help="Pin Overture release version")
    parser.add_argument("--verify-wikimedia", action="store_true", help="Cross-verify Wikidata records via Wikipedia REST API")
    parser.add_argument("--wikidata-limit", type=int, default=1000)
    parser.add_argument("--per-district-wikidata-limit", type=int, default=0)
    parser.add_argument("--dataset-version", type=str, default="2.1.0")
    args = parser.parse_args()

    cfg = json.loads(args.region_config.read_text(encoding="utf-8"))
    audit = collect_region(
        region_config=cfg,
        data_paths=AIDataPaths.from_root(args.data_dir),
        use_cached_raw_only=args.offline_rebuild,
        skip_osm=args.skip_osm,
        skip_geonames=args.skip_geonames,
        skip_airports=args.skip_airports,
        skip_wikidata=args.skip_wikidata,
        skip_overture=not args.include_overture,
        verify_wikimedia=args.verify_wikimedia,
        wikidata_limit=args.wikidata_limit,
        per_district_wikidata_limit=args.per_district_wikidata_limit,
        shared_cache_dir=args.shared_cache_dir,
        overture_release=args.overture_release,
        dataset_version=args.dataset_version,
    )
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
