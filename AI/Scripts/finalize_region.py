"""Reusable Step 3/4/5 regional finalizer for SafarGo (v2.3.0).

Performs:
- Cleanup of invalid/noise records (e.g. student PG hostels, colleges, traffic chorahas/tirahas).
- Strict audit & removal of false locality (`osm_places` / GeoNames `P.*`) POI cross-matches
  and polluted town/village Hindi/Gujarati labels added by those false matches.
- Exact diacritic-folded <=50m same-category duplicate merging (preserving full provenance).
- Resolution of confirmed regional conflicts (e.g. Rajasthan Salasar Balaji 3-source consensus).
- Rebuild of canonical master, verified, knowledge, quarantine, district shards, group-aware
  deterministic train/validation/evaluation splits (zero cross-split near-duplicate leakage),
  audit_report.json, dataset_manifest.json, and finalization_report.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.massive_pipeline import SOURCE_PRIORITY, _write_csv_safe
from Processing.privacy_filter import redact_pii_text, scan_and_filter_privacy
from Processing.regional_pipeline import score_regional_quality
from Processing.regional_verifier import haversine_km
from Processing.schema_validator import load_schema, validate_record
from Processing.splitter import split_dataset
from Processing.storage import (
    CanonicalRegionPaths,
    atomic_write_jsonl,
    atomic_write_text,
    update_dataset_manifest,
)

# Specific POI categories that MUST NOT be verified or labeled using town/village locality nodes.
POI_NON_LOCALITY_CATEGORIES: frozenset[str] = frozenset({
    "religious", "food_culture", "accommodation", "transportation", "fort",
    "monument", "museum", "garden_park", "lake_river", "wildlife_sanctuary",
    "national_park", "mountain_trek", "cave", "waterfall",
})

_NON_TRAVEL_LODGING_TOKENS = (
    "girls pg", "boys pg", "pg hostel", "boys hostel", "girls hostel",
    "ladies hostel", "mens hostel", "men's hostel", "gents hostel", "working women",
    "pg college", "government pg", "co housing", "co-op", "chs",
    "housing society", "apartment", "apartments", "flats", "flat ", "tenement",
)
_LODGING_KEEP_TOKENS = (
    "hotel", "resort", "lodge", "inn", "motel", "guest house", "guesthouse",
    "homestay", "home stay", "dharamshala", "dharamsala", "b&b", "palace",
    "haveli", "villa", "cottage", "camp", "retreat", "holiday", "service ",
    "serviced", "backpacker", "zostel", "studio", "furnished",
)
_HERITAGE_INTERSECTION_TOKENS = ("choraha", "chauraha", "tiraha", "crossing")
_HERITAGE_KEEP_TOKENS = (
    "fort", "qila", "garh", "palace", "mahal", "baori", "bawdi", "stepwell",
    "haveli", "temple", "mandir", "mosque", "masjid", "tomb", "dargah",
    "chhatri", "statue", "memorial", "museum", "ashram", "gate", "darwaza",
)


def fold_diacritics(text: str | None) -> str:
    """Lowercase Unicode-safe normalization: strips Latin diacritics without mangling Indic scripts."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    # Strip combining diacritics strictly in Latin combining blocks so Indic vowel marks stay intact.
    cleaned = "".join(
        ch for ch in decomposed
        if not (unicodedata.combining(ch) and 0x0300 <= ord(ch) <= 0x036F)
    )
    cleaned = unicodedata.normalize("NFC", cleaned)
    return " ".join("".join(ch if (ch.isalnum() or unicodedata.category(ch).startswith("M")) else " " for ch in cleaned.lower()).split())


def load_locality_labels(
    rp: CanonicalRegionPaths,
    shared_cache: Path,
    admin1_code: str,
) -> tuple[dict[str, tuple[str | None, str | None]], set[str]]:
    """Return (geonames_id -> (hi, gu)) for GeoNames P.* places & set of osm_places ref_ids."""
    gn_ppl_labels: dict[str, tuple[str | None, str | None]] = {}
    gn_zip = shared_cache / "geonames_IN.zip"
    if gn_zip.is_file():
        import re

        hi_re = re.compile(r"[\u0900-\u097F]")
        gu_re = re.compile(r"[\u0A80-\u0AFF]")
        with zipfile.ZipFile(gn_zip, "r") as zf:
            with zf.open("IN.txt", "r") as raw_fh:
                for raw_line in raw_fh:
                    p = raw_line.decode("utf-8", errors="replace").rstrip("\n").split("\t")
                    if len(p) >= 19 and p[10] == admin1_code and p[6].strip() == "P":
                        alts = [a.strip() for a in p[3].split(",") if a.strip()]
                        hi = next((a for a in alts if hi_re.search(a)), None)
                        gu = next((a for a in alts if gu_re.search(a)), None)
                        gn_ppl_labels[p[0].strip()] = (hi, gu)

    osm_place_labels: dict[str, tuple[str | None, str | None]] = {}
    state_slug = rp.state.lower().replace(" ", "_")
    op_file = rp.metadata_dir / "verification_sources" / f"osm_{state_slug}_places_bulk.json"
    if not op_file.is_file():
        op_file = rp.metadata_dir / "verification_sources" / f"osm_{rp.state.lower()}_places_bulk.json"
    if op_file.is_file():
        data = json.loads(op_file.read_text(encoding="utf-8"))
        for el in data.get("elements") or []:
            tags = el.get("tags") or {}
            et = el.get("type", "node")
            eid = f"{et[0]}{el.get('id')}"
            osm_place_labels[eid] = (tags.get("name:hi"), tags.get("name:gu"))
    return gn_ppl_labels, osm_place_labels


def is_false_locality_evidence(
    cat: str,
    ev: dict[str, Any],
    gn_ppl_labels: dict[str, tuple[str | None, str | None]],
) -> bool:
    if cat not in POI_NON_LOCALITY_CATEGORIES:
        return False
    if ev.get("type") != "bulk_cross_source_match":
        return False
    src = ev.get("source")
    if src == "osm_places":
        return True
    if src == "geonames_full" and str(ev.get("ref_id") or "") in gn_ppl_labels:
        return True
    return False


def is_remaining_poi_noise(rec: dict[str, Any]) -> tuple[bool, str]:
    nl = f" {(rec.get('name') or '').lower()} "
    if str(rec.get("id") or "").startswith("ov_"):
        if rec.get("category") == "accommodation" and rec.get("subcategory") in ("lodging", "hostel", "lodge"):
            if any(b in nl for b in _NON_TRAVEL_LODGING_TOKENS) and not any(k in nl for k in _LODGING_KEEP_TOKENS):
                return True, "non_travel_student_pg_or_college_in_lodging"
        if rec.get("category") == "heritage_site":
            if any(b in nl for b in _HERITAGE_INTERSECTION_TOKENS) and not any(k in nl for k in _HERITAGE_KEEP_TOKENS):
                return True, "traffic_intersection_not_heritage_site"
    return False, ""


def merge_exact_diacritic_dups(
    records: list[dict[str, Any]],
    radius_km: float = 0.05,
) -> tuple[list[dict[str, Any]], int]:
    """Merge exact diacritic-folded same-name + same-category records within 50 m."""
    ordered = sorted(
        records,
        key=lambda r: (-SOURCE_PRIORITY.get(str(r.get("primary_source") or ""), 0), str(r.get("id") or "")),
    )
    kept: list[dict[str, Any]] = []
    grid: dict[tuple[str, str, int, int], list[int]] = {}
    merged_count = 0

    for rec in ordered:
        nm = fold_diacritics(rec.get("name_en") or rec.get("name"))
        cat = str(rec.get("category") or "")
        lat, lon = float(rec["latitude"]), float(rec["longitude"])
        gx, gy = math.floor(lat / 0.002), math.floor(lon / 0.002)

        match_idx: int | None = None
        if len(nm) >= 4:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for idx in grid.get((nm, cat, gx + dx, gy + dy), ()):
                        cand = kept[idx]
                        if haversine_km(lat, lon, float(cand["latitude"]), float(cand["longitude"])) <= radius_km:
                            match_idx = idx
                            break
                    if match_idx is not None:
                        break
                if match_idx is not None:
                    break

        if match_idx is None:
            idx = len(kept)
            kept.append(rec)
            if len(nm) >= 4:
                grid.setdefault((nm, cat, gx, gy), []).append(idx)
        else:
            merged_count += 1
            target = kept[match_idx]
            srcs = list(dict.fromkeys(list(target.get("contributing_sources") or []) + list(rec.get("contributing_sources") or [])))
            target["contributing_sources"] = srcs
            lscope = dict(target.get("license_scope") or {})
            lscope.update(rec.get("license_scope") or {})
            target["license_scope"] = lscope
            if len(set(v for k, v in lscope.items() if k not in ("cross_source_wikipedia_summary", "overture_release") and v)) > 1:
                target["data_license"] = "MULTI_SOURCE_SEPARATED"
            target["source_urls"] = list(dict.fromkeys(list(target.get("source_urls") or []) + list(rec.get("source_urls") or [])))
            for f in ("name_hi", "name_gu", "name_mr", "elevation_m", "official_website"):
                if not target.get(f) and rec.get(f):
                    target[f] = rec[f]
            if rec.get("verification_evidence"):
                target["verification_evidence"] = list(target.get("verification_evidence") or []) + list(rec["verification_evidence"])
            if len(set(srcs)) >= 2 and target.get("verification_status") not in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED", "NEEDS_REVIEW"):
                target["verification_status"] = "CROSS_SOURCE_VERIFIED"
                target["last_verification_timestamp"] = datetime.now(timezone.utc).isoformat()
    return kept, merged_count


def check_cross_split_near_dups(splits: dict[str, list[dict[str, Any]]], radius_km: float = 0.25) -> int:
    grid: dict[tuple[str, str, int, int], list[tuple[str, float, float]]] = {}
    leaks = 0
    for sname, rlist in splits.items():
        for r in rlist:
            nm = fold_diacritics(r.get("title"))
            if len(nm) < 4:
                continue
            lat, lon = float(r["coordinates"]["lat"]), float(r["coordinates"]["lon"])
            cat = str(r.get("category") or "")
            gx, gy = math.floor(lat / 0.005), math.floor(lon / 0.005)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for other_s, olat, olon in grid.get((nm, cat, gx + dx, gy + dy), ()):
                        if other_s != sname and haversine_km(lat, lon, olat, olon) <= radius_km:
                            leaks += 1
            grid.setdefault((nm, cat, gx, gy), []).append((sname, lat, lon))
    return leaks


def finalize_region(
    region_config: dict[str, Any],
    data_paths: AIDataPaths | None = None,
    dataset_version: str = "2.3.0",
    preserve_states: tuple[str, ...] = (
        "Gujarat", "Rajasthan", "Maharashtra", "Madhya Pradesh",
        "Uttar Pradesh", "Bihar", "Jharkhand", "Chhattisgarh",
        "Odisha", "West Bengal", "Telangana", "Andhra Pradesh",
        "Karnataka", "Tamil Nadu", "Kerala", "Goa", "Punjab", "Haryana",
        "Himachal Pradesh", "Uttarakhand", "Assam", "Meghalaya",
        "Manipur", "Mizoram", "Nagaland", "Tripura",
    ),
) -> dict[str, Any]:
    paths = data_paths or AIDataPaths.from_root()
    country = region_config["country"]
    state = region_config["state"]
    state_low = state.lower()
    rp = CanonicalRegionPaths.for_region(paths, country, state)
    shared_cache = paths.metadata / "_shared_cache"
    schema = load_schema(paths.schemas / "regional_destination.schema.json")
    now_iso = datetime.now(timezone.utc).isoformat()

    storage_before = sum(f.stat().st_size for f in paths.root.rglob("*") if f.is_file() and state in str(f))
    rows: list[dict[str, Any]] = [json.loads(l) for l in rp.master_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
    quarantined: list[dict[str, Any]] = []
    if rp.quarantined_jsonl.is_file():
        quarantined = [json.loads(l) for l in rp.quarantined_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]

    gn_ppl_labels, osm_place_labels = load_locality_labels(rp, shared_cache, region_config.get("geonames_admin1", ""))
    actions = Counter()
    cleaned_rows: list[dict[str, Any]] = []
    temple_rechecks: dict[str, Any] = {}

    for orig in rows:
        rec = dict(orig)
        rid = str(rec.get("id") or "")
        cat = str(rec.get("category") or "")

        # 1. Remove confirmed remaining PG/boys/girls hostel/college/choraha/tiraha noise
        is_noise, noise_reason = is_remaining_poi_noise(rec)
        if is_noise:
            quarantined.append({"reason": noise_reason, "id": rid, "name": rec.get("name")})
            actions["quarantined_remaining_noise"] += 1
            continue

        # 2. Strip FALSE locality (`osm_places` / GeoNames `P.*`) evidence on specific POIs
        evs = list(rec.get("verification_evidence") or [])
        kept_evs: list[dict[str, Any]] = []
        removed_loc_evs: list[dict[str, Any]] = []
        for ev in evs:
            if is_false_locality_evidence(cat, ev, gn_ppl_labels):
                removed_loc_evs.append(ev)
            else:
                kept_evs.append(ev)

        if removed_loc_evs:
            actions["false_locality_evidence_removed"] += len(removed_loc_evs)
            actions["entities_cleaned_from_locality_match"] += 1
            rec["verification_evidence"] = kept_evs
            lscope = dict(rec.get("license_scope") or {})
            for rev in removed_loc_evs:
                src = rev.get("source")
                rid_ev = str(rev.get("ref_id") or "")
                # Remove license_scope & URL ONLY if no kept evidence still uses that source
                if src == "osm_places" and not any(e.get("source") == "osm_places" for e in kept_evs):
                    lscope.pop("osm_places", None)
                if src == "geonames_full" and not any(e.get("source") == "geonames_full" for e in kept_evs):
                    lscope.pop("geonames_full", None)
                if rev.get("url") and rev["url"] in (rec.get("source_urls") or []):
                    # Never remove canonical URL matching primary contributing source
                    if src == "osm_places" or (src == "geonames_full" and "geonames" not in (rec.get("contributing_sources") or [])):
                        rec["source_urls"] = [u for u in rec["source_urls"] if u != rev["url"]]

                # Clean polluted town/village name_hi / name_gu ONLY if it exactly equals the removed locality label
                # and is NOT present in the entity's own name string.
                loc_hi, loc_gu = (
                    osm_place_labels.get(rid_ev, (None, None))
                    if src == "osm_places"
                    else gn_ppl_labels.get(rid_ev, (None, None))
                )
                own_text = (rec.get("name") or "") + " " + " ".join(rec.get("alternative_names") or [])
                if loc_hi and rec.get("name_hi") == loc_hi and loc_hi not in own_text:
                    rec["name_hi"] = None
                    actions["polluted_name_hi_cleared"] += 1
                if loc_gu and rec.get("name_gu") == loc_gu and loc_gu not in own_text:
                    rec["name_gu"] = None
                    actions["polluted_name_gu_cleared"] += 1
            rec["license_scope"] = lscope

            # Downgrade if entity has NO remaining independent corroboration
            srcs_now = set(rec.get("contributing_sources") or [])
            has_valid_ev = any(
                e.get("type") in ("bulk_cross_source_match", "overture_multi_provider_corroboration", "cross_source_match_restored")
                or (e.get("source") == "wikipedia_en_rest_summary" and e.get("wikibase_item_match") is True and e.get("coordinate_check") == "matched")
                for e in kept_evs
            )
            if rec.get("verification_status") == "CROSS_SOURCE_VERIFIED" and len(srcs_now) < 2 and not has_valid_ev:
                rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED" if rec.get("district") else "SCHEMA_VALIDATED"
                rec["last_verification_timestamp"] = None
                actions["downgraded_after_locality_fix"] += 1

        # 3. Confirmed multi-source coordinate conflict consensus fixes (idempotent)
        if state_low == "rajasthan" and rid == "wd_Q3764808" and rec.get("conflicts"):
            old_coords = [rec["latitude"], rec["longitude"]]
            rec["latitude"] = 27.72585
            rec["longitude"] = 74.724257
            rec["conflicts"] = []
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "conflict_resolved",
                "reason": "multi_source_exact_temple_consensus",
                "kept_source": "openstreetmap",
                "alternate_source": "wikidata",
                "ref_id": "3577977212",
                "url": "https://www.openstreetmap.org/node/3577977212",
                "distance_km": 1.55,
                "details": f"Updated rounded Wikidata coord {old_coords} to 3-source temple consensus (OSM + 2 Overture POIs within 15 m).",
                "checked_at": now_iso,
            }]
            rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
            rec["last_verification_timestamp"] = now_iso
            actions["salasar_balaji_conflict_resolved"] += 1
        elif state_low == "jharkhand" and rid == "wd_Q3694612" and rec.get("conflicts"):
            old_coords = [rec["latitude"], rec["longitude"]]
            rec["latitude"] = 23.450583
            rec["longitude"] = 85.666114
            rec["conflicts"] = []
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "conflict_resolved",
                "reason": "multi_source_exact_waterfall_consensus",
                "kept_source": "openstreetmap",
                "alternate_source": "wikidata",
                "ref_id": "2827211755",
                "url": "https://www.openstreetmap.org/node/2827211755",
                "distance_km": 1.65,
                "details": f"Updated rounded Wikidata coord {old_coords} to 3-source consensus: OSM osm_n2827211755 (23.450583, 85.666114), GeoNames gn_11627646 (23.45059, 85.66612), Overture ov_943d50a3 (23.450136, 85.666771).",
                "checked_at": now_iso,
            }]
            rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
            rec["last_verification_timestamp"] = now_iso
            actions["hundru_falls_conflict_resolved"] += 1
        elif state_low == "odisha" and rid == "wd_Q3635669" and rec.get("conflicts"):
            old_coords = [rec["latitude"], rec["longitude"]]
            rec["latitude"] = 20.242687
            rec["longitude"] = 85.840503
            rec["conflicts"] = []
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "conflict_resolved",
                "reason": "multi_source_exact_temple_consensus",
                "kept_source": "openstreetmap",
                "alternate_source": "wikidata",
                "ref_id": "1337725739",
                "url": "https://www.openstreetmap.org/way/1337725739",
                "distance_km": 1.19,
                "details": f"Updated Wikidata coord {old_coords} (~1.19 km east) to 3-source Old Town Bhubaneswar consensus: OSM osm_w1337725739 (20.242687, 85.840503), Wikipedia Q3635669 (20.2427, 85.840392), Overture ov_b725a0d3 (20.242682, 85.840454), adjacent to Siddheswara Temple wd_Q22813712.",
                "checked_at": now_iso,
            }]
            rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
            rec["last_verification_timestamp"] = now_iso
            actions["muktesvara_deula_conflict_resolved"] += 1

        if rid in ("wd_Q125314936", "wd_Q140632171", "wd_Q140644956"):
            temple_rechecks[rid] = {
                "name": rec.get("name"),
                "status": rec.get("verification_status"),
                "name_hi": rec.get("name_hi"),
                "remaining_evidence_sources": [e.get("source") or e.get("type") for e in (rec.get("verification_evidence") or [])],
            }

        cleaned_rows.append(rec)

    # 4. Merge exact diacritic-folded same-name + same-category <=50 m duplicates
    deduped, dups_merged = merge_exact_diacritic_dups(cleaned_rows, radius_km=0.05)
    actions["exact_diacritic_duplicates_merged_50m"] = dups_merged

    # Recompute quality score & run strict validation gates
    seen_ids: set[str] = set()
    dup_ids = schema_errors = privacy_hits = single_no_ev = 0
    for ent in deduped:
        # Redact any upstream PII (e.g. phone numbers embedded in OSM/Overture matched names) in evidence text.
        if ent.get("verification_evidence"):
            for ev in ent["verification_evidence"]:
                for k, v in list(ev.items()):
                    if isinstance(v, str) and k not in ("ref_id", "url", "checked_at", "type", "source", "provider", "license"):
                        cleaned_v, did_redact = redact_pii_text(v)
                        if did_redact:
                            ev[k] = cleaned_v
                            actions["privacy_evidence_pii_redacted"] += 1
        ent["data_quality_score"] = score_regional_quality(ent)
        if ent["id"] in seen_ids:
            dup_ids += 1
        seen_ids.add(ent["id"])
        if validate_record(ent, schema):
            schema_errors += 1
        if not scan_and_filter_privacy(ent)[0]:
            privacy_hits += 1
        if ent.get("verification_status") == "CROSS_SOURCE_VERIFIED":
            if len(set(ent.get("contributing_sources") or [])) < 2 and not ent.get("verification_evidence"):
                single_no_ev += 1

    # Rebuild canonical files
    storage_bytes: dict[str, int] = {}
    storage_bytes[rp.master_jsonl.name] = atomic_write_jsonl(rp.master_jsonl, deduped)
    csv_written, csv_size = _write_csv_safe(rp.master_csv, deduped)
    storage_bytes[csv_written.name] = csv_size

    verified_only = [e for e in deduped if e.get("verification_status") in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")]
    storage_bytes[rp.verified_jsonl.name] = atomic_write_jsonl(rp.verified_jsonl, verified_only)
    storage_bytes[rp.quarantined_jsonl.name] = atomic_write_jsonl(rp.quarantined_jsonl, quarantined)

    # Rebuild district shards (and delete any obsolete shard such as empty unmapped.jsonl)
    deleted_files: list[str] = []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for ent in deduped:
        dkey = (ent.get("district") or "unmapped").lower().replace(" ", "_").replace("-", "_")
        grouped.setdefault(dkey, []).append(ent)
    for existing_shard in list(rp.by_district_dir.glob("*.jsonl")):
        if existing_shard.stem not in grouped:
            deleted_files.append(str(existing_shard))
            existing_shard.unlink()
    for dkey, dlist in grouped.items():
        atomic_write_jsonl(rp.by_district_dir / f"{dkey}.jsonl", dlist)

    # Rebuild RAG-ready knowledge.jsonl
    rag_entries = [
        {
            "doc_id": e["id"],
            "title": e["name"],
            "names": {"en": e.get("name_en"), "mr": e.get("name_mr"), "gu": e.get("name_gu"), "hi": e.get("name_hi")},
            "country": e["country"],
            "state": e["state"],
            "division": e.get("division"),
            "district": e.get("district"),
            "district_boundary_source": e.get("district_boundary_source"),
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
        for e in deduped
    ]
    storage_bytes[rp.knowledge_jsonl.name] = atomic_write_jsonl(rp.knowledge_jsonl, rag_entries)

    # Group-aware deterministic splits + near-duplicate leakage verification
    splits = split_dataset(rag_entries, group_near_duplicates=True, near_dup_radius_km=0.30)
    near_dup_leaks = check_cross_split_near_dups(splits, radius_km=0.25)
    atomic_write_jsonl(rp.train_jsonl, splits["train"])
    atomic_write_jsonl(rp.validation_jsonl, splits["validation"])
    atomic_write_jsonl(rp.evaluation_jsonl, splits["evaluation"])

    # Stats & audit report
    status_counts = Counter(e.get("verification_status") for e in deduped)
    cat_counts = Counter(e.get("category") for e in deduped)
    dist_counts = Counter(e.get("district") or "UNMAPPED" for e in deduped)
    lic_counts = Counter(e.get("data_license") or "unknown" for e in deduped)
    official_districts = [d["name"] for d in region_config.get("districts", [])]
    missing_districts = [d for d in official_districts if dist_counts.get(d, 0) == 0]
    total_final = len(deduped)

    def missing_pct(field: str) -> float:
        return round(100.0 * sum(1 for e in deduped if e.get(field) in (None, "", [])) / max(1, total_final), 1)

    source_raw_counts = {}
    for src in ("wikidata", "geonames", "ourairports", "openstreetmap", "overturemaps"):
        fp = rp.raw_file(src)
        if fp.is_file():
            with fp.open("r", encoding="utf-8") as fh:
                source_raw_counts[src] = sum(1 for line in fh if line.strip())

    # Preservation checksum checks
    preserved_ok: dict[str, Any] = {}
    for pstate in preserve_states:
        if pstate == state:
            continue
        prp = CanonicalRegionPaths.for_region(paths, country, pstate)
        if prp.manifest_json.is_file() and prp.master_jsonl.is_file():
            pm = json.loads(prp.manifest_json.read_text(encoding="utf-8"))
            actual_sha = hashlib.sha256(prp.master_jsonl.read_bytes()).hexdigest()
            preserved_ok[pstate] = {
                "version": pm.get("current_version"),
                "sha256_intact": actual_sha == pm["files"]["master_entities.jsonl"]["sha256"],
            }

    prev_audit = json.loads(rp.audit_report_json.read_text(encoding="utf-8")) if rp.audit_report_json.is_file() else {}
    boundary_sources = (prev_audit.get("district_coverage") or {}).get("boundary_sources", {})

    audit = {
        "generated_at": now_iso,
        "dataset_version": dataset_version,
        "region": f"{state}, {country}",
        "source_raw_counts": source_raw_counts,
        "totals": {
            "raw_total": sum(source_raw_counts.values()),
            "unique_travel_entities": total_final,
            "geographically_validated": status_counts.get("GEOGRAPHICALLY_VALIDATED", 0),
            "cross_source_verified": status_counts.get("CROSS_SOURCE_VERIFIED", 0),
            "manually_verified": status_counts.get("MANUALLY_VERIFIED", 0),
            "schema_validated_only": status_counts.get("SCHEMA_VALIDATED", 0),
            "needs_review": status_counts.get("NEEDS_REVIEW", 0),
            "quarantined_total": len(quarantined),
            "records_with_conflicts": sum(1 for r in deduped if r.get("conflicts")),
            "verification_pct": round(100.0 * status_counts.get("CROSS_SOURCE_VERIFIED", 0) / max(1, total_final), 2),
        },
        "target_progress": {
            "min_target_20k_pct": round(100.0 * total_final / 20_000, 2),
            "preferred_50k_pct": round(100.0 * total_final / 50_000, 2),
            "stretch_100k_pct": round(100.0 * total_final / 100_000, 2),
        },
        "district_coverage": {
            "total_official_districts": len(official_districts),
            "covered_count": len(official_districts) - len(missing_districts),
            "missing_districts": missing_districts,
            "unmapped_count": dist_counts.get("UNMAPPED", 0),
            "boundary_sources": boundary_sources,
            "by_district": dict(sorted(dist_counts.items())),
        },
        "by_category": dict(sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "license_distribution": dict(lic_counts.most_common()),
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
        "split_integrity": {
            "group_near_duplicates": True,
            "near_dup_radius_km": 0.30,
            "exact_name_same_cat_250m_cross_split_leaks": near_dup_leaks,
        },
        "storage_bytes": storage_bytes,
    }
    atomic_write_text(rp.audit_report_json, json.dumps(audit, indent=2, ensure_ascii=False))

    storage_after = sum(f.stat().st_size for f in paths.root.rglob("*") if f.is_file() and state in str(f))
    final_report = {
        "generated_at": now_iso,
        "dataset_version": dataset_version,
        "region": f"{state}, {country}",
        "step3_cleanup": {
            "deleted_files": deleted_files,
            "temp_or_obsolete_exports_found": 0,
            "storage_before_mb": round(storage_before / (1024 * 1024), 2),
            "storage_after_mb": round(storage_after / (1024 * 1024), 2),
        },
        "step4_recheck": {
            "inspected_count": len(rows),
            "actions": dict(sorted(actions.items())),
            "temple_rechecks": temple_rechecks,
            "schema_errors": schema_errors,
            "privacy_hits": privacy_hits,
            "duplicate_ids": dup_ids,
            "single_source_no_evidence_verified": single_no_ev,
            "remaining_conflicts": audit["totals"]["records_with_conflicts"],
            "remaining_unmapped": audit["district_coverage"]["unmapped_count"],
        },
        "step5_finalization": {
            "final_unique_entities": total_final,
            "cross_source_verified": audit["totals"]["cross_source_verified"],
            "verification_pct": audit["totals"]["verification_pct"],
            "districts_covered": f"{audit['district_coverage']['covered_count']}/{audit['district_coverage']['total_official_districts']}",
            "district_shards_count": len(list(rp.by_district_dir.glob("*.jsonl"))),
            "splits": audit["splits"],
            "cross_split_near_duplicate_leaks_250m": near_dup_leaks,
            "preserved_regions": preserved_ok,
            "cost_usd": 0.0,
        },
    }
    report_path = rp.metadata_dir / "finalization_report.json"
    atomic_write_text(report_path, json.dumps(final_report, indent=2, ensure_ascii=False))

    tracked = [
        *[rp.raw_file(s) for s in source_raw_counts],
        rp.master_jsonl,
        csv_written,
        rp.verified_jsonl,
        rp.knowledge_jsonl,
        rp.train_jsonl,
        rp.validation_jsonl,
        rp.evaluation_jsonl,
        rp.quarantined_jsonl,
        rp.audit_report_json,
        rp.metadata_dir / "verification_report.json",
        report_path,
    ]
    update_dataset_manifest(
        region_paths=rp,
        dataset_version=dataset_version,
        tracked_files=tracked,
        summary=audit["totals"],
    )
    return final_report


def main() -> int:
    parser = argparse.ArgumentParser(description="SafarGo Reusable Regional Finalizer (Steps 3/4/5)")
    parser.add_argument("--region-config", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--dataset-version", type=str, default="2.3.0")
    args = parser.parse_args()
    cfg = json.loads(args.region_config.read_text(encoding="utf-8"))
    print(json.dumps(finalize_region(cfg, AIDataPaths.from_root(args.data_dir), args.dataset_version), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
