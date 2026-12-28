"""Orchestrator for SafarGo Massive Multi-Source Maharashtra Collection (₹0 cost).

Preserves existing Wikidata records (561 raw), adds GeoNames IN.zip (CC BY 4.0),
OurAirports (Public Domain), OpenStreetMap Overpass (ODbL 1.0), and geoBoundaries
ADM2 district polygons (ODbL 1.0) for real point-in-polygon validation.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.geonames_collector import GeoNamesCollector
from Collectors.osm_collector import OSMOverpassCollector
from Collectors.transport_collector import TransportAirportsCollector
from Config.paths import AIDataPaths
from Processing.geo_boundaries import MaharashtraBoundaryIndex
from Processing.massive_pipeline import run_massive_pipeline
from Processing.regional_pipeline import build_district_lookup

GEOBOUNDARIES_ADM2_URL = (
    "https://www.geoboundaries.org/data/snapshots/"
    "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
    "gbOpen/IND/ADM2/geoBoundaries-IND-ADM2_simplified.geojson"
)
USER_AGENT = "SafarGoTravelCollector/1.0 (https://github.com/dinkesh1234/Mega-Project)"


def load_jsonl(path: Path) -> list[dict]:
    items: list[dict] = []
    if not path.is_file():
        return items
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            text = line.strip()
            if text:
                items.append(json.loads(text))
    return items


def download_boundaries(cache_dir: Path) -> Path | None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / "geoBoundaries-IND-ADM2_simplified.geojson"
    if dest.is_file() and dest.stat().st_size > 100_000:
        return dest
    try:
        req = urllib.request.Request(GEOBOUNDARIES_ADM2_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=90) as resp:
            dest.write_bytes(resp.read())
        return dest
    except Exception as exc:
        print(f"[Boundaries] WARNING: failed to download ADM2 GeoJSON: {exc}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo Massive Multi-Source Maharashtra Collector")
    parser.add_argument("--skip-osm", action="store_true", help="Skip live OSM Overpass fetch")
    parser.add_argument("--skip-geonames", action="store_true")
    parser.add_argument("--skip-airports", action="store_true")
    args = parser.parse_args()

    started = time.monotonic()
    region_config = json.loads((AI_ROOT / "Config" / "regions" / "maharashtra.json").read_text(encoding="utf-8"))
    data_paths = AIDataPaths.from_root()
    dirs = data_paths.ensure_regional_dirs("India", "Maharashtra")
    alias_map, _ = build_district_lookup(region_config)

    # 1. ADM2 district polygons (real PIP validation!)
    boundary_index = None
    bpath = download_boundaries(dirs["cache"])
    if bpath:
        boundary_index = MaharashtraBoundaryIndex.from_geojson(bpath, alias_map)
        print(f"[Boundaries] Loaded {len(boundary_index.districts)} Maharashtra district polygons.")

    source_batches: dict[str, list[dict]] = {}

    # 2. Preserve existing Wikidata records from canonical filename
    wd_records = load_jsonl(dirs["raw"] / "wikidata_raw.jsonl")
    source_batches["wikidata"] = wd_records
    print(f"[Wikidata] Preserved existing raw records: {len(wd_records)}")

    # 3. GeoNames bulk dump (CC BY 4.0)
    if not args.skip_geonames:
        try:
            gn_res = GeoNamesCollector(cache_dir=dirs["cache"]).collect()
            source_batches["geonames"] = gn_res.records
            print(f"[GeoNames] Collected Maharashtra records: {len(gn_res.records)}")
        except Exception as exc:
            print(f"[GeoNames] ERROR: {exc}")

    # 4. OurAirports (Public Domain)
    if not args.skip_airports:
        try:
            oa_res = TransportAirportsCollector(cache_dir=dirs["cache"]).collect()
            source_batches["ourairports"] = oa_res.records
            print(f"[OurAirports] Collected Maharashtra aviation records: {len(oa_res.records)}")
        except Exception as exc:
            print(f"[OurAirports] ERROR: {exc}")

    # 5. OpenStreetMap Overpass API (ODbL 1.0)
    if not args.skip_osm:
        osm = OSMOverpassCollector(cache_dir=dirs["cache"])
        osm_res = osm.collect()
        source_batches["openstreetmap"] = osm_res.records
        print(
            f"[OSM] batches={osm.stats.batches_executed} cache_hits={osm.stats.cache_hits} "
            f"retries={osm.stats.retries} errors={len(osm.stats.errors)} collected={len(osm_res.records)}"
        )
        for err in osm_res.warnings:
            print(f"  [OSM Warning] {err}")

    duration = time.monotonic() - started
    audit = run_massive_pipeline(
        source_batches=source_batches,
        region_config=region_config,
        data_paths=data_paths,
        boundary_index=boundary_index,
        collection_duration_sec=duration,
    )
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
