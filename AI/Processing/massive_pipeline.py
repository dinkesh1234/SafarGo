"""Multi-source entity resolution, PIP district validation, license separation & audit for SafarGo.

Preserves all existing valid records, assigns exact districts via ADM2 polygons, deduplicates
carefully across independent sources (Wikidata CC0, GeoNames CC-BY-4.0, OSM ODbL-1.0,
OurAirports Public Domain), tracks field-level verification & conflicts, and writes
structured exports under AI Data/*/India/Maharashtra/.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Config.paths import AIDataPaths
from Processing.geo_boundaries import MaharashtraBoundaryIndex
from Processing.privacy_filter import scan_and_filter_privacy
from Processing.regional_pipeline import (
    build_district_lookup,
    is_within_bbox,
    score_regional_quality,
    standardize_district,
)
from Processing.splitter import split_dataset
from Processing.storage import (
    CanonicalRegionPaths,
    atomic_write_jsonl,
    atomic_write_text,
    update_dataset_manifest,
)

# Source precedence for filling canonical fields (never erases provenance!)
SOURCE_PRIORITY = {
    "wikidata": 4,
    "ourairports": 3,
    "overturemaps": 2,
    "geonames": 2,
    "openstreetmap": 1,
}

# Tighter merge radius for dense urban POIs so distinct nearby temples/hotels aren't falsely merged.
CATEGORY_MERGE_RADIUS_DEG = {
    "accommodation": 0.0015,
    "food_culture": 0.0012,
    "religious": 0.0018,
    "transportation": 0.0040,
    "fort": 0.0060,
    "beach": 0.0080,
    "hill_station": 0.0150,
    "national_park": 0.0250,
    "wildlife_sanctuary": 0.0250,
    "lake_river": 0.0100,
    "mountain_trek": 0.0100,
}
DEFAULT_MERGE_RADIUS_DEG = 0.0030

# Max allowed distance when linking two records via a shared Wikidata Q-ID.
# Prevents bad OSM wikidata tags (e.g. multiple distant bus stops sharing one city/stand Q-ID)
# from collapsing distinct physical locations into one entity.
QID_MAX_DISTANCE_DEG = {
    "national_park": 0.50,
    "wildlife_sanctuary": 0.50,
    "lake_river": 0.35,
    "mountain_trek": 0.35,
    "hill_station": 0.15,
}
DEFAULT_QID_MAX_DISTANCE_DEG = 0.05


def _source_of(rec: dict[str, Any]) -> str:
    rid = str(rec.get("id") or "")
    if rid.startswith("wd_"):
        return "wikidata"
    if rid.startswith("gn_"):
        return "geonames"
    if rid.startswith("osm_"):
        return "openstreetmap"
    if rid.startswith("oa_"):
        return "ourairports"
    if rid.startswith("ov_"):
        return "overturemaps"
    return "unknown"


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return path.stat().st_size


def _write_csv_safe(path: Path, records: list[dict[str, Any]]) -> tuple[Path, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id",
        "name",
        "name_mr",
        "name_gu",
        "name_hi",
        "division",
        "district",
        "category",
        "subcategory",
        "latitude",
        "longitude",
        "elevation_m",
        "primary_source",
        "sources_count",
        "data_quality_score",
        "verification_status",
        "data_license",
        "source_url",
    ]
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow({
                "id": r.get("id"),
                "name": r.get("name"),
                "name_mr": r.get("name_mr") or "",
                "name_gu": r.get("name_gu") or "",
                "name_hi": r.get("name_hi") or "",
                "division": r.get("division") or "",
                "district": r.get("district") or "",
                "category": r.get("category") or "",
                "subcategory": r.get("subcategory") or "",
                "latitude": r.get("latitude"),
                "longitude": r.get("longitude"),
                "elevation_m": r.get("elevation_m") if r.get("elevation_m") is not None else "",
                "primary_source": r.get("primary_source") or "",
                "sources_count": len(r.get("contributing_sources") or []),
                "data_quality_score": r.get("data_quality_score"),
                "verification_status": r.get("verification_status"),
                "data_license": r.get("data_license"),
                "source_url": (r.get("source_urls") or [""])[0],
            })
    try:
        tmp.replace(path)
        return path, path.stat().st_size
    except PermissionError:
        alt = path.with_name(f"{path.stem}_latest.csv")
        tmp.replace(alt)
        return alt, alt.stat().st_size


def _grid_key(lat: float, lon: float, cell_deg: float = 0.02) -> tuple[int, int]:
    return (math.floor(lat / cell_deg), math.floor(lon / cell_deg))


def _norm_name(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.lower().replace("-", " ").replace("_", " ").split())


def resolve_entities(
    all_source_records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int, int]:
    """Cross-source entity resolution preserving provenance & detecting field conflicts.

    Returns (unique_entities, duplicates_merged_count, supporting_fact_records_count).
    """
    # Process higher-priority sources first so Wikidata/OurAirports anchor canonical entities.
    ordered = sorted(
        all_source_records,
        key=lambda r: (-SOURCE_PRIORITY.get(_source_of(r), 0), str(r.get("id") or "")),
    )

    entities: list[dict[str, Any]] = []
    by_entity_id: dict[str, int] = {}
    by_wikidata_qid: dict[str, int] = {}
    spatial_grid: dict[tuple[int, int], list[int]] = {}
    duplicates_merged = 0
    supporting_records = 0

    for rec in ordered:
        src = _source_of(rec)
        rid = str(rec.get("id") or "")
        qid = (rec.get("source_identifiers") or {}).get("wikidata_qid")
        lat = float(rec["latitude"])
        lon = float(rec["longitude"])
        cat = str(rec.get("category") or "tourist_attraction")
        nname = _norm_name(rec.get("name_en") or rec.get("name"))
        radius = CATEGORY_MERGE_RADIUS_DEG.get(cat, DEFAULT_MERGE_RADIUS_DEG)

        match_idx: int | None = None
        # 1. Exact ID match
        if rid and rid in by_entity_id:
            match_idx = by_entity_id[rid]
        # 2. Shared Wikidata Q-ID across sources ONLY if spatially compatible
        #    (prevents distant bus stops/landmarks sharing a miscoded OSM wikidata tag from merging).
        elif qid and qid in by_wikidata_qid:
            cand_idx = by_wikidata_qid[qid]
            cand = entities[cand_idx]
            max_qid_dist = QID_MAX_DISTANCE_DEG.get(cat, DEFAULT_QID_MAX_DISTANCE_DEG)
            if (
                abs(float(cand["latitude"]) - lat) <= max_qid_dist
                and abs(float(cand["longitude"]) - lon) <= max_qid_dist
            ):
                match_idx = cand_idx
        # 3. Same normalized name + compatible category + tight proximity
        if match_idx is None and nname:
            gx, gy = _grid_key(lat, lon)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for cand_idx in spatial_grid.get((gx + dx, gy + dy), []):
                        cand = entities[cand_idx]
                        if cand.get("category") != cat:
                            continue
                        if _norm_name(cand.get("name_en") or cand.get("name")) != nname:
                            continue
                        if abs(float(cand["latitude"]) - lat) <= radius and abs(float(cand["longitude"]) - lon) <= radius:
                            match_idx = cand_idx
                            break
                    if match_idx is not None:
                        break
                if match_idx is not None:
                    break

        if match_idx is None:
            entity = dict(rec)
            entity["primary_source"] = src
            entity["contributing_sources"] = [src]
            entity["license_scope"] = dict(rec.get("license_scope") or {src: rec.get("data_license")})
            entity["license_scope"][src] = rec.get("data_license")
            entity["source_urls"] = list(dict.fromkeys(rec.get("source_urls") or []))
            entity["conflicts"] = []
            idx = len(entities)
            entities.append(entity)
            if rid:
                by_entity_id[rid] = idx
            if qid:
                by_wikidata_qid[qid] = idx
            spatial_grid.setdefault(_grid_key(lat, lon), []).append(idx)
            supporting_records += 1
        else:
            duplicates_merged += 1
            supporting_records += 1
            target = entities[match_idx]
            existing_sources = list(target.get("contributing_sources") or [])
            if src not in existing_sources:
                existing_sources.append(src)
                target["contributing_sources"] = existing_sources

            # Track separate license scope for each contributing source
            lscope = dict(target.get("license_scope") or {})
            lscope[src] = rec.get("data_license")
            target["license_scope"] = lscope
            if len(set(v for k, v in lscope.items() if k != "cross_source_wikipedia_summary" and v)) > 1:
                target["data_license"] = "MULTI_SOURCE_SEPARATED"

            # Merge identifiers & URLs
            t_ids = dict(target.get("source_identifiers") or {})
            for ik, iv in (rec.get("source_identifiers") or {}).items():
                if iv and ik not in t_ids:
                    t_ids[ik] = iv
            target["source_identifiers"] = t_ids
            target["source_urls"] = list(
                dict.fromkeys(list(target.get("source_urls") or []) + list(rec.get("source_urls") or []))
            )

            # Enrich missing fields without silently overwriting conflicts
            for field_name in ("name_mr", "name_gu", "name_hi", "elevation_m", "official_website", "nearest_city", "accessibility_info"):
                if not target.get(field_name) and rec.get(field_name):
                    target[field_name] = rec[field_name]
            if (not target.get("description") or len(str(target.get("description"))) < 20) and rec.get("description"):
                target["description"] = rec["description"]

            # Merge alternative names
            if rec.get("alternative_names"):
                target["alternative_names"] = sorted(
                    set(target.get("alternative_names") or []) | set(rec["alternative_names"])
                )[:20]

            # Detect coordinate disagreement (> ~1 km)
            if abs(float(target["latitude"]) - lat) > 0.01 or abs(float(target["longitude"]) - lon) > 0.01:
                conflicts = list(target.get("conflicts") or [])
                conflicts.append({
                    "field": "coordinates",
                    "kept": [target["latitude"], target["longitude"], target["primary_source"]],
                    "alternate": [lat, lon, src],
                })
                target["conflicts"] = conflicts

            # Upgrade verification status when >= 2 truly independent sources agree!
            independent = set(existing_sources)
            if len(independent) >= 2 and target.get("verification_status") not in ("NEEDS_REVIEW", "MANUALLY_VERIFIED"):
                target["verification_status"] = "CROSS_SOURCE_VERIFIED"
                target["last_verification_timestamp"] = datetime.now(timezone.utc).isoformat()

    return entities, duplicates_merged, supporting_records


def run_massive_pipeline(
    source_batches: dict[str, list[dict[str, Any]]],
    region_config: dict[str, Any],
    data_paths: AIDataPaths,
    boundary_index: MaharashtraBoundaryIndex | None = None,
    collection_duration_sec: float = 0.0,
    dataset_version: str = "2.1.0",
) -> dict[str, Any]:
    """Run full multi-source cleaning, PIP district mapping, entity resolution, and audit export."""
    country = region_config.get("country", "India")
    state = region_config.get("state", "Maharashtra")
    region_paths = CanonicalRegionPaths.for_region(data_paths, country=country, state=state)
    region_paths.ensure_dirs()
    bbox = region_config["bounding_box"]
    alias_map, official_map = build_district_lookup(region_config)

    raw_storage: dict[str, int] = {}
    all_valid_raw: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    source_raw_counts: dict[str, int] = {}
    raw_files_written: list[Path] = []

    # 1. Write license-separated raw source files + filter invalid/privacy/out-of-bounds
    for src_name, recs in source_batches.items():
        source_raw_counts[src_name] = len(recs)
        src_raw_path = region_paths.raw_file(src_name)
        raw_storage[src_raw_path.name] = atomic_write_jsonl(src_raw_path, recs)
        raw_files_written.append(src_raw_path)

        for orig in recs:
            rec = dict(orig)
            is_clean, findings = scan_and_filter_privacy(rec)
            if not is_clean:
                rec["verification_status"] = "QUARANTINED"
                quarantined.append({"reason": "privacy_violation", "source": src_name, "details": findings, "id": rec.get("id")})
                continue

            try:
                lat = float(rec["latitude"])
                lon = float(rec["longitude"])
            except (KeyError, TypeError, ValueError):
                quarantined.append({"reason": "invalid_coordinates", "source": src_name, "id": rec.get("id")})
                continue

            if not is_within_bbox(lat, lon, bbox):
                quarantined.append({"reason": "outside_state_bbox", "source": src_name, "id": rec.get("id"), "coords": [lat, lon]})
                continue

            # Real point-in-polygon district assignment first; alias fallback second!
            pip_hit = boundary_index.lookup(lat, lon) if boundary_index else None
            if pip_hit:
                rec["district"], rec["division"] = pip_hit
                if rec.get("verification_status") in (None, "SOURCE_COLLECTED", "SCHEMA_VALIDATED"):
                    rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED"
            else:
                dist, div = standardize_district(rec, alias_map, official_map)
                if dist:
                    rec["district"], rec["division"] = dist, div

            rec.pop("admin_label_raw", None)
            all_valid_raw.append(rec)

    # 2. Cross-source entity resolution
    entities, dups_merged, supporting_total = resolve_entities(all_valid_raw)

    # 3. Quality score & status summary
    for ent in entities:
        ent["data_quality_score"] = score_regional_quality(ent)
        if ent.get("verification_status") == "SOURCE_COLLECTED":
            ent["verification_status"] = "SCHEMA_VALIDATED"

    verified = [e for e in entities if e.get("verification_status") in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")]
    geo_validated = [e for e in entities if e.get("verification_status") == "GEOGRAPHICALLY_VALIDATED"]
    needs_review = [e for e in entities if e.get("verification_status") == "NEEDS_REVIEW"]
    manually_verified = [e for e in entities if e.get("verification_status") == "MANUALLY_VERIFIED"]

    # 4. Write canonical master entity index, verified set, quarantine, district shards, RAG export, and splits
    storage_bytes: dict[str, int] = dict(raw_storage)
    storage_bytes[region_paths.master_jsonl.name] = atomic_write_jsonl(region_paths.master_jsonl, entities)

    csv_written, csv_size = _write_csv_safe(region_paths.master_csv, entities)
    storage_bytes[csv_written.name] = csv_size

    storage_bytes[region_paths.verified_jsonl.name] = atomic_write_jsonl(region_paths.verified_jsonl, verified)
    storage_bytes[region_paths.quarantined_jsonl.name] = atomic_write_jsonl(region_paths.quarantined_jsonl, quarantined)

    # District-wise datasets
    grouped_dist: dict[str, list[dict[str, Any]]] = {}
    for ent in entities:
        dkey = (ent.get("district") or "unmapped").lower().replace(" ", "_")
        grouped_dist.setdefault(dkey, []).append(ent)
    for dkey, dlist in grouped_dist.items():
        atomic_write_jsonl(region_paths.by_district_dir / f"{dkey}.jsonl", dlist)

    # RAG-ready knowledge export (static factual fields only + explicit license scope)
    rag_entries = [
        {
            "doc_id": e["id"],
            "title": e["name"],
            "names": {
                "en": e.get("name_en"),
                "mr": e.get("name_mr"),
                "gu": e.get("name_gu"),
                "hi": e.get("name_hi"),
            },
            "country": e["country"],
            "state": e["state"],
            "division": e.get("division"),
            "district": e.get("district"),
            "category": e["category"],
            "subcategory": e.get("subcategory"),
            "coordinates": {"lat": e["latitude"], "lon": e["longitude"]},
            "elevation_m": e.get("elevation_m"),
            "summary": e.get("description"),
            "official_website": e.get("official_website"),
            "verification_status": e["verification_status"],
            "contributing_sources": e.get("contributing_sources"),
            "data_license": e["data_license"],
            "license_scope": e.get("license_scope"),
            "source_urls": e.get("source_urls"),
            "dynamic_data_included": False,
        }
        for e in entities
    ]
    storage_bytes[region_paths.knowledge_jsonl.name] = atomic_write_jsonl(region_paths.knowledge_jsonl, rag_entries)

    # Deterministic group-aware train / validation / evaluation splits inside regional folders (no leakage)
    splits = split_dataset(rag_entries, group_near_duplicates=True, near_dup_radius_km=0.30)
    atomic_write_jsonl(region_paths.train_jsonl, splits["train"])
    atomic_write_jsonl(region_paths.validation_jsonl, splits["validation"])
    atomic_write_jsonl(region_paths.evaluation_jsonl, splits["evaluation"])

    # 5. Audit counts
    district_counts = Counter(e.get("district") or "UNMAPPED" for e in entities)
    category_counts = Counter(e.get("category") or "unknown" for e in entities)
    source_contrib = Counter(s for e in entities for s in (e.get("contributing_sources") or []))
    official_districts = [d["name"] for d in region_config.get("districts", [])]
    missing_districts = [d for d in official_districts if district_counts.get(d, 0) == 0]
    total_entities = len(entities)

    def missing_pct(field: str) -> float:
        if not total_entities:
            return 100.0
        return round(100.0 * sum(1 for e in entities if e.get(field) in (None, "", [])) / total_entities, 1)

    audit = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_version": dataset_version,
        "region": f"{state}, {country}",
        "collection_duration_sec": round(collection_duration_sec, 2),
        "source_raw_counts": source_raw_counts,
        "totals": {
            "raw_total": sum(source_raw_counts.values()),
            "unique_travel_entities": total_entities,
            "supporting_fact_records": supporting_total,
            "duplicates_merged": dups_merged,
            "geographically_validated": len(geo_validated),
            "cross_source_verified": len(verified),
            "manually_verified": len(manually_verified),
            "needs_review": len(needs_review),
            "quarantined_total": len(quarantined),
            "records_with_conflicts": sum(1 for e in entities if e.get("conflicts")),
        },
        "target_progress": {
            "min_target_20k_pct": round(100.0 * total_entities / 20_000, 2),
            "preferred_50k_pct": round(100.0 * total_entities / 50_000, 2),
            "stretch_100k_pct": round(100.0 * total_entities / 100_000, 2),
        },
        "district_coverage": {
            "total_official_districts": len(official_districts),
            "covered_count": len(official_districts) - len(missing_districts),
            "missing_districts": missing_districts,
            "unmapped_count": district_counts.get("UNMAPPED", 0),
            "by_district": dict(sorted(district_counts.items())),
        },
        "by_category": dict(sorted(category_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "source_contribution_to_entities": dict(source_contrib),
        "missing_field_percentages": {
            "name_en": missing_pct("name_en"),
            "name_mr": missing_pct("name_mr"),
            "name_gu": missing_pct("name_gu"),
            "name_hi": missing_pct("name_hi"),
            "district": missing_pct("district"),
            "description": missing_pct("description"),
            "elevation_m": missing_pct("elevation_m"),
            "official_website": missing_pct("official_website"),
            "alternative_names": missing_pct("alternative_names"),
        },
        "splits": {k: len(v) for k, v in splits.items()},
        "storage_bytes": storage_bytes,
    }
    atomic_write_text(region_paths.audit_report_json, json.dumps(audit, indent=2, ensure_ascii=False))
    update_dataset_manifest(
        region_paths=region_paths,
        dataset_version=dataset_version,
        tracked_files=[
            *raw_files_written,
            region_paths.master_jsonl,
            csv_written,
            region_paths.verified_jsonl,
            region_paths.knowledge_jsonl,
            region_paths.train_jsonl,
            region_paths.validation_jsonl,
            region_paths.evaluation_jsonl,
            region_paths.quarantined_jsonl,
            region_paths.audit_report_json,
        ],
        summary=audit["totals"],
    )
    return audit
