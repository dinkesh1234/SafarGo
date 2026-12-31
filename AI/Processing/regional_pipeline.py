"""Regional processing, district normalization, quality scoring, verification & export."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Config.paths import AIDataPaths
from Processing.privacy_filter import scan_and_filter_privacy
from Processing.schema_validator import load_schema, validate_record


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        return records
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            text = line.strip()
            if text:
                records.append(json.loads(text))
    return records


def build_district_lookup(region_config: dict[str, Any]) -> tuple[dict[str, tuple[str, str]], dict[str, str]]:
    """Return (alias_lower -> (official_name, division), official_name -> division)."""
    alias_map: dict[str, tuple[str, str]] = {}
    official_map: dict[str, str] = {}
    for entry in region_config.get("districts", []):
        name = entry["name"]
        div = entry["division"]
        official_map[name] = div
        candidates = [name, f"{name} district"] + list(entry.get("aliases", []))
        for c in candidates:
            alias_map[c.strip().lower()] = (name, div)
    return alias_map, official_map


def standardize_district(
    record: dict[str, Any],
    alias_map: dict[str, tuple[str, str]],
    official_map: dict[str, str],
) -> tuple[str | None, str | None]:
    """Resolve official district & division from explicit district field, admin_label_raw, or alt text."""
    current = record.get("district")
    if isinstance(current, str) and current.strip():
        if current in official_map:
            return current, official_map[current]
        hit = alias_map.get(current.strip().lower())
        if hit:
            return hit

    admin_raw = record.get("admin_label_raw")
    if isinstance(admin_raw, str) and admin_raw.strip():
        low = admin_raw.strip().lower()
        if low in alias_map:
            return alias_map[low]
        for alias_key, target in alias_map.items():
            if len(alias_key) >= 4 and alias_key in low:
                return target

    desc = (record.get("description") or "").lower()
    if desc:
        for alias_key, target in alias_map.items():
            if len(alias_key) >= 5 and f"{alias_key} district" in desc:
                return target

    return None, None


def is_within_bbox(lat: float, lon: float, bbox: dict[str, float]) -> bool:
    return (
        bbox["min_lat"] <= lat <= bbox["max_lat"]
        and bbox["min_lon"] <= lon <= bbox["max_lon"]
    )


def score_regional_quality(record: dict[str, Any]) -> float:
    """Transparent 0-100 completeness/provenance score (does NOT equate to factual verification)."""
    score = 0.0
    if record.get("name_en"):
        score += 15.0
    loc = record.get("localized_names") if isinstance(record.get("localized_names"), dict) else {}
    has_regional = bool(
        record.get("name_mr")
        or record.get("name_gu")
        or any(k not in ("en", "hi") and v for k, v in loc.items())
    )
    if has_regional:
        score += 10.0
    if record.get("name_hi") or loc.get("hi"):
        score += 5.0
    if record.get("district"):
        score += 15.0
    desc = record.get("description") or ""
    if len(desc) >= 25:
        score += 15.0
    elif len(desc) >= 8:
        score += 8.0
    if record.get("official_website"):
        score += 5.0
    if record.get("elevation_m") is not None:
        score += 5.0
    if record.get("source_urls") and record.get("data_license"):
        score += 15.0
    if (record.get("source_identifiers") or {}).get("enwiki_url"):
        score += 10.0
    if record.get("alternative_names"):
        score += 5.0
    return round(min(100.0, score), 1)


def deduplicate_regional(
    records: list[dict[str, Any]],
    coord_tol: float = 0.005,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    unique: list[dict[str, Any]] = []
    dups: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    by_name: dict[str, list[dict[str, Any]]] = {}

    for rec in records:
        rid = str(rec.get("id", "")).lower()
        name_key = str(rec.get("name_en") or rec.get("name") or "").strip().lower()
        is_dup = False
        if rid and rid in seen_ids:
            is_dup = True
        elif name_key and name_key in by_name:
            for ex in by_name[name_key]:
                if (
                    abs(float(ex["latitude"]) - float(rec["latitude"])) <= coord_tol
                    and abs(float(ex["longitude"]) - float(rec["longitude"])) <= coord_tol
                ):
                    is_dup = True
                    break
        if is_dup:
            dups.append(rec)
            continue
        if rid:
            seen_ids.add(rid)
        if name_key:
            by_name.setdefault(name_key, []).append(rec)
        unique.append(rec)

    return unique, dups


def export_csv_summary(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id",
        "name",
        "name_mr",
        "name_hi",
        "division",
        "district",
        "category",
        "latitude",
        "longitude",
        "elevation_m",
        "data_quality_score",
        "verification_status",
        "data_license",
        "source_url",
    ]
    tmp_path = path.with_suffix(".csv.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow({
                "id": r.get("id"),
                "name": r.get("name"),
                "name_mr": r.get("name_mr") or "",
                "name_hi": r.get("name_hi") or "",
                "division": r.get("division") or "",
                "district": r.get("district") or "",
                "category": r.get("category"),
                "latitude": r.get("latitude"),
                "longitude": r.get("longitude"),
                "elevation_m": r.get("elevation_m") if r.get("elevation_m") is not None else "",
                "data_quality_score": r.get("data_quality_score"),
                "verification_status": r.get("verification_status"),
                "data_license": r.get("data_license"),
                "source_url": (r.get("source_urls") or [""])[0],
            })
    try:
        tmp_path.replace(path)
    except PermissionError:
        # Leave updated CSV beside the locked file on Windows without losing dataset outputs.
        fallback_path = path.with_name(f"{path.stem}_latest.csv")
        tmp_path.replace(fallback_path)


def process_regional_dataset(
    raw_records: list[dict[str, Any]],
    region_config: dict[str, Any],
    data_paths: AIDataPaths,
    collection_duration_sec: float = 0.0,
) -> dict[str, Any]:
    """Normalize, validate, deduplicate, score, quarantine & export regional AI datasets."""
    country = region_config.get("country", "India")
    state = region_config.get("state", "Maharashtra")
    dirs = data_paths.ensure_regional_dirs(country=country, state=state)
    schema = load_schema(data_paths.schemas / "regional_destination.schema.json")
    bbox = region_config["bounding_box"]
    alias_map, official_map = build_district_lookup(region_config)

    # Save unmodified raw snapshot using canonical Wikidata filename
    raw_path = dirs["raw"] / "wikidata_raw.jsonl"
    _write_jsonl(raw_path, raw_records)

    valid_candidates: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []

    for orig in raw_records:
        rec = dict(orig)
        # Drop internal helper field from schema-validated copy after resolving district
        district, division = standardize_district(rec, alias_map, official_map)
        rec.pop("admin_label_raw", None)
        rec["district"] = district
        rec["division"] = division

        is_clean, privacy_findings = scan_and_filter_privacy(rec)
        if not is_clean:
            rec["verification_status"] = "QUARANTINED"
            quarantined.append({"reason": "privacy_violation", "details": privacy_findings, "record": rec})
            continue

        lat = rec.get("latitude")
        lon = rec.get("longitude")
        if not (isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and is_within_bbox(lat, lon, bbox)):
            rec["verification_status"] = "QUARANTINED"
            quarantined.append({"reason": "out_of_region_bounds", "details": [f"lat={lat},lon={lon}"], "record": rec})
            continue

        rec["data_quality_score"] = score_regional_quality(rec)
        if rec.get("verification_status") in (None, "SOURCE_COLLECTED"):
            rec["verification_status"] = "SCHEMA_VALIDATED"

        errors = validate_record(rec, schema)
        if errors:
            rec["verification_status"] = "QUARANTINED"
            quarantined.append({"reason": "schema_validation_failed", "details": errors, "record": rec})
            continue

        valid_candidates.append(rec)

    cleaned, duplicates = deduplicate_regional(valid_candidates)
    for dup in duplicates:
        dup_copy = dict(dup)
        dup_copy["verification_status"] = "QUARANTINED"
        quarantined.append({"reason": "duplicate_record", "details": [dup.get("id")], "record": dup_copy})

    # Verified set contains ONLY cross-source or manually verified records
    verified = [
        r for r in cleaned if r.get("verification_status") in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")
    ]
    needs_review = [r for r in cleaned if r.get("verification_status") == "NEEDS_REVIEW"]

    cleaned_path = dirs["cleaned"] / "destinations_cleaned.jsonl"
    cleaned_csv = dirs["cleaned"] / "destinations_cleaned.csv"
    verified_path = dirs["verified"] / "destinations_verified.jsonl"
    quarantine_path = dirs["quarantine"] / "destinations_quarantined.jsonl"
    knowledge_path = dirs["knowledge"] / f"{state.lower()}_knowledge_export.jsonl"

    _write_jsonl(cleaned_path, cleaned)
    export_csv_summary(cleaned_csv, cleaned)
    _write_jsonl(verified_path, verified)
    _write_jsonl(quarantine_path, quarantined)

    # RAG-ready factual knowledge export (static fields only, explicit provenance & license)
    knowledge_entries = []
    for r in cleaned:
        knowledge_entries.append({
            "doc_id": r["id"],
            "title": r["name"],
            "multilingual_names": {
                "en": r.get("name_en"),
                "mr": r.get("name_mr"),
                "hi": r.get("name_hi"),
            },
            "country": r["country"],
            "state": r["state"],
            "division": r.get("division"),
            "district": r.get("district"),
            "category": r["category"],
            "coordinates": {"lat": r["latitude"], "lon": r["longitude"]},
            "elevation_m": r.get("elevation_m"),
            "factual_summary": r.get("description"),
            "official_website": r.get("official_website"),
            "verification_status": r["verification_status"],
            "data_license": r["data_license"],
            "license_scope": r.get("license_scope"),
            "source_urls": r["source_urls"],
            "dynamic_data_included": False,
        })
    _write_jsonl(knowledge_path, knowledge_entries)

    # Statistics
    total_cleaned = len(cleaned)
    district_counts = Counter(r.get("district") or "UNMAPPED" for r in cleaned)
    category_counts = Counter(r.get("category") or "unknown" for r in cleaned)
    status_counts = Counter(r.get("verification_status") or "unknown" for r in cleaned)
    all_36 = [d["name"] for d in region_config.get("districts", [])]
    covered_districts = [d for d in all_36 if district_counts.get(d, 0) > 0]
    missing_districts = [d for d in all_36 if district_counts.get(d, 0) == 0]

    def missing_pct(field: str) -> float:
        if not total_cleaned:
            return 100.0
        missing = sum(1 for r in cleaned if r.get(field) in (None, "", []))
        return round(100.0 * missing / total_cleaned, 1)

    storage_bytes = {
        p.name: p.stat().st_size
        for p in (raw_path, cleaned_path, cleaned_csv, verified_path, quarantine_path, knowledge_path)
        if p.is_file()
    }

    stats = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "region": f"{state}, {country}",
        "collection_duration_sec": round(collection_duration_sec, 2),
        "totals": {
            "raw_collected": len(raw_records),
            "unique_cleaned": total_cleaned,
            "schema_validated_only": status_counts.get("SCHEMA_VALIDATED", 0),
            "cross_source_verified": status_counts.get("CROSS_SOURCE_VERIFIED", 0),
            "manually_verified": status_counts.get("MANUALLY_VERIFIED", 0),
            "needs_review": len(needs_review),
            "duplicates_removed": len(duplicates),
            "quarantined_total": len(quarantined),
        },
        "district_coverage": {
            "total_official_districts": len(all_36),
            "covered_count": len(covered_districts),
            "missing_districts": missing_districts,
            "by_district": dict(sorted(district_counts.items())),
        },
        "by_category": dict(sorted(category_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "missing_field_percentages": {
            "name_en": missing_pct("name_en"),
            "name_mr": missing_pct("name_mr"),
            "name_hi": missing_pct("name_hi"),
            "district": missing_pct("district"),
            "description": missing_pct("description"),
            "elevation_m": missing_pct("elevation_m"),
            "official_website": missing_pct("official_website"),
            "alternative_names": missing_pct("alternative_names"),
        },
        "source_distribution": {"wikidata_cc0": total_cleaned},
        "storage_bytes": storage_bytes,
    }
    stats_path = dirs["metadata"] / "collection_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    return stats
