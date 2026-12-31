"""Comprehensive Phase 1-7 diagnostic audit scanner across all 28 Indian states.

Streams every raw, canonical, CSV, verified, knowledge, split, and quarantine file on disk.
Never trusts previous audit reports. Writes persistent JSON diagnostics under
`AI Data/Metadata/_master_audit/` for review and execution of deterministic corrections.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Processing.privacy_filter import scan_and_filter_privacy
from Processing.regional_pipeline import build_district_lookup
from Processing.regional_verifier import build_updated_gujarat_boundary_index, haversine_km
from Processing.schema_validator import load_schema, validate_record
from Processing.storage import sha256_file
from Scripts.finalize_region import fold_diacritics

DATA_ROOT = AI_ROOT.parent / "AI Data"
META_INDIA = DATA_ROOT / "Metadata" / "India"
SHARED_CACHE = DATA_ROOT / "Metadata" / "_shared_cache"
AUDIT_DIR = DATA_ROOT / "Metadata" / "_master_audit"
SCHEMA_V2 = DATA_ROOT / "Schemas" / "regional_destination.schema.json"

csv.field_size_limit(10 * 1024 * 1024)

# Landlocked states where `beach` records are geographically impossible.
LANDLOCKED_STATES = frozenset({
    "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Madhya Pradesh", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Punjab", "Rajasthan", "Sikkim", "Telangana",
    "Tripura", "Uttar Pradesh", "Uttarakhand",
})

# Script detection ranges
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
_GURMUKHI_RE = re.compile(r"[\u0A00-\u0A7F]")
_GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")
_ODIA_RE = re.compile(r"[\u0B00-\u0B7F]")
_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_MALAYALAM_RE = re.compile(r"[\u0D00-\u0D7F]")
_TIBETAN_RE = re.compile(r"[\u0F00-\u0FFF]")
_MEITEI_RE = re.compile(r"[\uABC0-\uABFF]")
_CJK_RE = re.compile(r"[\u4E00-\u9FFF]")
_CTRL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_REPLACEMENT_RE = re.compile(r"\uFFFD")

# Non-travel / spam / test / placeholder regexes for Phase 6 audit
_TEST_PLACEHOLDER_RE = re.compile(
    r"^(test|testing|demo|sample|placeholder|asdf|qwer|null|none|unknown|unnamed|n/?a|tbd|xxx+|aaa+|1234+|temp)\b"
    r"|\b(test place|dummy hotel|lorem ipsum|delete me|do not visit)\b",
    re.I,
)
_STUDENT_RESIDENTIAL_RE = re.compile(
    r"\b(girls?\s+hostel|boys?\s+hostel|ladies\s+hostel|mens?\s+hostel|gents\s+hostel|"
    r"student\s+hostel|college\s+hostel|university\s+hostel|nursing\s+hostel|"
    r"working\s+women.?s?\s+hostel|youth\s+hostel\s+for\s+students|"
    r"pg\s+for\s+(boys|girls|ladies|gents)|paying\s+guest|bachelor\s+pg|"
    r"apartment|apartments|flat\s+no|co-?op(?:erative)?\s+housing|chs\b|"
    r"residential\s+complex|police\s+quarter|staff\s+quarter|gpra\s+complex)\b",
    re.I,
)
_NON_TRAVEL_INDUSTRIAL_RE = re.compile(
    r"\b(cement\s+factory|rice\s+mill|flour\s+mill|saw\s+mill|brick\s+kiln|stone\s+crusher|"
    r"ware\s*house|godown|cold\s+storage|transformer|sub\s*station|sewage|dumping\s+ground|"
    r"garbage|crematorium|burial\s+ground|slaughter\s+house|poultry\s+farm|dairy\s+farm|"
    r"auto\s+workshop|tyre\s+puncture|dentist|dental\s+clinic|pathology\s+lab|medical\s+store|"
    r"advocate|chartered\s+accountant|insurance\s+agent|coaching\s+class|tuition\s+center)\b",
    re.I,
)
_GENERIC_STOP = frozenset({
    "the", "of", "and", "in", "at", "to", "for", "a", "an", "hotel", "resort", "lodge",
    "restaurant", "cafe", "temple", "mandir", "mosque", "masjid", "church", "gurudwara",
    "shri", "shree", "sri", "sree", "new", "old", "park", "garden", "station", "stop",
    "bus", "road", "near", "opp", "market", "bazaar", "point", "view", "india",
})


def norm_key(name: str) -> str:
    folded = fold_diacritics(unicodedata.normalize("NFKC", name).lower())
    cleaned = re.sub(r"[^\w\u0900-\u0DFF\u0F00-\u0FFF\uABC0-\uABFF]+", " ", folded)
    return " ".join(cleaned.split())


def token_jaccard(a: str, b: str) -> float:
    ta = {t for t in a.split() if len(t) > 1 and t not in _GENERIC_STOP}
    tb = {t for t in b.split() if len(t) > 1 and t not in _GENERIC_STOP}
    if not ta or not tb:
        return 1.0 if a == b and a else 0.0
    return len(ta & tb) / len(ta | tb)


def detect_scripts(text: str) -> set[str]:
    found: set[str] = set()
    if _DEVANAGARI_RE.search(text):
        found.add("devanagari")
    if _BENGALI_RE.search(text):
        found.add("bengali")
    if _GURMUKHI_RE.search(text):
        found.add("gurmukhi")
    if _GUJARATI_RE.search(text):
        found.add("gujarati")
    if _ODIA_RE.search(text):
        found.add("odia")
    if _TAMIL_RE.search(text):
        found.add("tamil")
    if _TELUGU_RE.search(text):
        found.add("telugu")
    if _KANNADA_RE.search(text):
        found.add("kannada")
    if _MALAYALAM_RE.search(text):
        found.add("malayalam")
    if _TIBETAN_RE.search(text):
        found.add("tibetan")
    if _MEITEI_RE.search(text):
        found.add("meitei")
    if _CJK_RE.search(text):
        found.add("cjk")
    return found


def count_jsonl_lines(path: Path) -> tuple[int, int]:
    """Return (valid_rows, parse_errors)."""
    if not path.is_file():
        return (0, 0)
    ok = errs = 0
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                json.loads(line)
                ok += 1
            except json.JSONDecodeError:
                errs += 1
    return (ok, errs)


def load_region_config(state: str) -> dict[str, Any]:
    slug = state.lower().replace(" ", "_")
    p = AI_ROOT / "Config" / "regions" / f"{slug}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    started = time.monotonic()
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    schema = load_schema(SCHEMA_V2)
    gb_path = SHARED_CACHE / "geoBoundaries-IND-ADM2_simplified.geojson"

    states = sorted(p.name for p in META_INDIA.iterdir() if p.is_dir())
    print(f"[Scan] Auditing {len(states)} states directly from disk...", flush=True)

    # Nationwide indices for Phase 4 deduplication & Phase 2 source independence
    global_ids: dict[str, list[str]] = defaultdict(list)
    global_src_ids: dict[str, list[tuple[str, str, str, float, float, str]]] = defaultdict(list)
    # Spatial grid for cross-state exact/near-dup detection: cell = (int(lat/0.005), int(lon/0.005))
    # Only store compact tuples to keep memory low across 1.07M records.
    spatial_grid: dict[tuple[int, int], list[tuple[str, str, str, str, float, float, str]]] = defaultdict(list)
    # Also track intra-state exact (norm_name, category, rounded 0.0005 deg) duplicates
    intra_exact_buckets: dict[tuple[str, str, str, int, int], list[tuple[str, str, float, float]]] = defaultdict(list)

    # Aggregates
    total_canonical = 0
    total_raw = 0
    total_quarantine_rows = 0
    total_verified_rows = 0
    total_knowledge_rows = 0
    total_train = total_val = total_eval = 0

    cat_tot = Counter()
    subcat_tot = Counter()
    status_tot = Counter()
    lic_tot = Counter()
    lic_scope_tot = Counter()
    ev_lic_tot = Counter()
    src_domain_tot = Counter()
    ov_dataset_tot = Counter()
    primary_src_tot = Counter()
    provider_pair_tot = Counter()
    schema_err_tot = 0
    schema_err_samples: list[dict[str, Any]] = []
    manifest_mismatches: list[dict[str, Any]] = []
    file_issues: list[dict[str, Any]] = []
    by_district_extra_files: list[dict[str, Any]] = []

    coord_issues: list[dict[str, Any]] = []
    elev_issues: list[dict[str, Any]] = []
    unmapped_records: list[dict[str, Any]] = []
    conflict_records: list[dict[str, Any]] = []
    needs_review_records: list[dict[str, Any]] = []
    landlocked_beaches: list[dict[str, Any]] = []
    non_unique_source_indep: list[dict[str, Any]] = []
    single_src_marked_verified: list[dict[str, Any]] = []
    bad_url_samples: list[dict[str, Any]] = []

    unicode_corrupt: list[dict[str, Any]] = []
    cjk_names: list[dict[str, Any]] = []
    wrong_script_mr: list[dict[str, Any]] = []
    wrong_script_gu: list[dict[str, Any]] = []
    wrong_script_hi: list[dict[str, Any]] = []
    test_placeholder_hits: list[dict[str, Any]] = []
    student_res_hits: list[dict[str, Any]] = []
    industrial_hits: list[dict[str, Any]] = []
    privacy_hits: list[dict[str, Any]] = []

    # Cross-split leakage check (nationwide using existing splits!)
    split_ids: dict[str, set[str]] = {"train": set(), "validation": set(), "evaluation": set()}
    split_exact_dups: dict[tuple[str, str, int, int], set[str]] = defaultdict(set)

    # Track state-level stats
    state_stats: dict[str, dict[str, Any]] = {}
    missing_fields_tot = Counter()
    script_coverage_tot = Counter()
    url_count_tot = 0
    empty_desc_count = 0

    for st in states:
        t0 = time.monotonic()
        cfg = load_region_config(st)
        slug = st.lower().replace(" ", "_")
        bbox = cfg["bounding_box"]
        official_dists = {d["name"] for d in cfg["districts"]}

        raw_dir = DATA_ROOT / "Raw" / "India" / st
        cleaned_dir = DATA_ROOT / "Cleaned" / "India" / st
        verified_dir = DATA_ROOT / "Verified" / "India" / st
        knowledge_dir = DATA_ROOT / "Knowledge" / "India" / st
        train_dir = DATA_ROOT / "Training" / "India" / st
        val_dir = DATA_ROOT / "Validation" / "India" / st
        eval_dir = DATA_ROOT / "Evaluation" / "India" / st
        quar_dir = DATA_ROOT / "Quarantine" / "India" / st
        meta_dir = META_INDIA / st

        master_jsonl = cleaned_dir / "master_entities.jsonl"
        master_csv = cleaned_dir / "master_entities.csv"
        verified_jsonl = verified_dir / "verified_entities.jsonl"
        knowledge_jsonl = knowledge_dir / "knowledge.jsonl"
        train_jsonl = train_dir / "train.jsonl"
        val_jsonl = val_dir / "validation.jsonl"
        eval_jsonl = eval_dir / "evaluation.jsonl"
        quar_jsonl = quar_dir / "quarantined.jsonl"
        manifest_json = meta_dir / "dataset_manifest.json"
        audit_json = meta_dir / "audit_report.json"

        # 1. Check manifest SHA-256 & parse integrity
        if not manifest_json.is_file():
            file_issues.append({"state": st, "issue": "missing_manifest"})
        else:
            manifest = json.loads(manifest_json.read_text(encoding="utf-8"))
            for fname, fmeta in (manifest.get("files") or {}).items():
                found_path: Path | None = None
                for base in (raw_dir, cleaned_dir, verified_dir, knowledge_dir, train_dir, val_dir, eval_dir, quar_dir, meta_dir):
                    if (base / fname).is_file():
                        found_path = base / fname
                        break
                if found_path is None:
                    manifest_mismatches.append({"state": st, "file": fname, "error": "missing"})
                elif sha256_file(found_path) != fmeta.get("sha256"):
                    manifest_mismatches.append({"state": st, "file": fname, "error": "sha256_mismatch"})

        # Check raw JSONLs + Overture upstream datasets
        st_raw_counts: dict[str, int] = {}
        st_raw_errs = 0
        for rp in sorted(raw_dir.glob("*_raw.jsonl")):
            src_name = rp.name.replace("_raw.jsonl", "")
            ok, errs = count_jsonl_lines(rp)
            st_raw_counts[src_name] = ok
            st_raw_errs += errs
            if src_name == "overturemaps":
                with rp.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        if not line.strip():
                            continue
                        rr = json.loads(line)
                        for ds in (rr.get("source_identifiers") or {}).get("overture_datasets") or []:
                            ov_dataset_tot[str(ds)] += 1
        st_raw_sum = sum(st_raw_counts.values())
        total_raw += st_raw_sum
        if st_raw_errs:
            file_issues.append({"state": st, "issue": "raw_parse_errors", "count": st_raw_errs})

        # Check CSV row count vs JSONL
        csv_rows = 0
        csv_err = None
        if master_csv.is_file():
            try:
                with master_csv.open("r", encoding="utf-8", newline="") as fh:
                    reader = csv.reader(fh)
                    header = next(reader, None)
                    csv_rows = sum(1 for _ in reader)
            except Exception as exc:
                csv_err = str(exc)
                file_issues.append({"state": st, "issue": "csv_read_error", "error": csv_err})
        else:
            file_issues.append({"state": st, "issue": "missing_csv"})

        # Check by_district extra/unexpected files
        by_dist_dir = cleaned_dir / "by_district"
        by_dist_files = sorted(p.name for p in by_dist_dir.glob("*.jsonl")) if by_dist_dir.is_dir() else []
        expected_slugs = {re.sub(r"[^a-z0-9]+", "_", d.lower()).strip("_") for d in official_dists}
        extra_bd = []
        for fn in by_dist_files:
            stem = fn[:-6].lower()
            if stem not in expected_slugs and re.sub(r"[^a-z0-9]+", "_", stem).strip("_") not in expected_slugs:
                extra_bd.append(fn)
        if extra_bd:
            by_district_extra_files.append({"state": st, "extra_files": extra_bd, "total_files": len(by_dist_files), "official_districts": len(official_dists)})

        # Check split / verified / knowledge / quarantine counts & IDs
        v_ok, v_err = count_jsonl_lines(verified_jsonl)
        k_ok, k_err = count_jsonl_lines(knowledge_jsonl)
        q_ok, q_err = count_jsonl_lines(quar_jsonl)
        total_verified_rows += v_ok
        total_knowledge_rows += k_ok
        total_quarantine_rows += q_ok
        if v_err or k_err or q_err:
            file_issues.append({"state": st, "issue": "derived_parse_errors", "v": v_err, "k": k_err, "q": q_err})

        for sp_name, sp_path in (("train", train_jsonl), ("validation", val_jsonl), ("evaluation", eval_jsonl)):
            if not sp_path.is_file():
                file_issues.append({"state": st, "issue": f"missing_{sp_name}"})
                continue
            with sp_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        file_issues.append({"state": st, "issue": f"{sp_name}_parse_error"})
                        continue
                    rid = str(obj.get("id") or "")
                    split_ids[sp_name].add(rid)
                    if sp_name == "train":
                        total_train += 1
                    elif sp_name == "validation":
                        total_val += 1
                    else:
                        total_eval += 1
                    nm_k = norm_key(obj.get("name") or "")
                    if len(nm_k) >= 4 and obj.get("latitude") is not None and obj.get("longitude") is not None:
                        gx = int(round(float(obj["latitude"]) / 0.0025))
                        gy = int(round(float(obj["longitude"]) / 0.0025))
                        split_exact_dups[(nm_k, str(obj.get("category") or ""), gx, gy)].add(sp_name)

        # Build boundary index for spot-verification? (Checking PIP for all 1.07M would be slow if repeated per record;
        # we check bbox + check PIP only for flagged/border/unmapped/sampled? Wait: fast bbox + PIP check on boundary buffer!)
        # Actually, let's check state bbox + count records per district!
        st_n = 0
        st_parse_errs = 0
        st_cats = Counter()
        st_lics = Counter()
        st_status = Counter()
        st_dists = Counter()
        st_miss = Counter()
        st_scripts = Counter()
        st_schema_errs = 0
        st_unmapped = 0
        st_conflicts = 0
        st_nr = 0
        st_priv = 0
        st_csv_verified = 0
        st_non_indep = 0

        with master_jsonl.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    st_parse_errs += 1
                    continue
                st_n += 1
                rid = str(rec.get("id") or "")
                global_ids[rid].append(st)

                # Schema v2 validation
                errs = validate_record(rec, schema)
                if errs:
                    st_schema_errs += 1
                    schema_err_tot += 1
                    if len(schema_err_samples) < 30:
                        schema_err_samples.append({"state": st, "id": rid, "errors": errs[:3]})

                cat = str(rec.get("category") or "unknown")
                subcat = str(rec.get("subcategory") or "none")
                lic = str(rec.get("data_license") or "MISSING")
                status = str(rec.get("verification_status") or "MISSING")
                psrc = str(rec.get("primary_source") or "MISSING")
                dist = rec.get("district")
                lat = rec.get("latitude")
                lon = rec.get("longitude")
                name = str(rec.get("name") or "")
                desc = rec.get("description") or ""
                elev = rec.get("elevation_m")

                st_cats[cat] += 1; cat_tot[cat] += 1
                subcat_tot[subcat] += 1
                st_lics[lic] += 1; lic_tot[lic] += 1
                st_status[status] += 1; status_tot[status] += 1
                primary_src_tot[psrc] += 1
                st_dists[dist or "UNMAPPED"] += 1

                for sk, sv in (rec.get("license_scope") or {}).items():
                    lic_scope_tot[f"{sk}:{sv}"] += 1

                # Missing fields
                for fld in ("name_en", "name_mr", "name_gu", "name_hi", "district", "description", "elevation_m", "official_website"):
                    val = rec.get(fld)
                    if val is None or (isinstance(val, str) and not val.strip()):
                        st_miss[fld] += 1; missing_fields_tot[fld] += 1
                if not rec.get("alternative_names"):
                    st_miss["alternative_names"] += 1; missing_fields_tot["alternative_names"] += 1
                if not desc.strip():
                    empty_desc_count += 1

                # Source domains & evidence licenses
                for u in rec.get("source_urls") or []:
                    url_count_tot += 1
                    if isinstance(u, str) and u.startswith(("http://", "https://")):
                        dom = u.split("/", 3)[2].lower()
                        src_domain_tot[dom] += 1
                    elif len(bad_url_samples) < 25:
                        bad_url_samples.append({"state": st, "id": rid, "url": str(u)[:80]})
                web = rec.get("official_website")
                if web and (not isinstance(web, str) or not web.startswith(("http://", "https://"))):
                    if len(bad_url_samples) < 25:
                        bad_url_samples.append({"state": st, "id": rid, "official_website": str(web)[:80]})

                ev_providers: set[str] = set()
                for ev in rec.get("verification_evidence") or []:
                    if isinstance(ev, dict):
                        el = ev.get("license")
                        if el:
                            ev_lic_tot[str(el)] += 1
                        ep = ev.get("provider") or ev.get("source")
                        if ep:
                            ev_providers.add(str(ep))

                # Coordinates & bbox check
                if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)) or math.isnan(lat) or math.isnan(lon) or math.isinf(lat) or math.isinf(lon):
                    coord_issues.append({"state": st, "id": rid, "issue": "invalid_nan_or_type", "lat": lat, "lon": lon})
                    continue
                lat_f, lon_f = float(lat), float(lon)
                if lat_f == 0.0 and lon_f == 0.0:
                    coord_issues.append({"state": st, "id": rid, "issue": "zero_zero"})
                elif lat_f > 60 and 6 <= lon_f <= 38:
                    coord_issues.append({"state": st, "id": rid, "issue": "likely_swapped", "name": name, "lat": lat_f, "lon": lon_f})
                elif not (bbox["min_lat"] - 0.15 <= lat_f <= bbox["max_lat"] + 0.15 and bbox["min_lon"] - 0.15 <= lon_f <= bbox["max_lon"] + 0.15):
                    coord_issues.append({"state": st, "id": rid, "issue": "outside_state_bbox_buf_0.15", "name": name, "lat": lat_f, "lon": lon_f, "dist": dist})

                # Elevation check
                if elev is not None:
                    if not isinstance(elev, (int, float)) or math.isnan(elev) or elev < -10 or elev > 8600:
                        elev_issues.append({"state": st, "id": rid, "name": name, "elev": elev, "cat": cat})

                # District / unmapped / conflicts / NEEDS_REVIEW
                if not dist:
                    st_unmapped += 1
                    unmapped_records.append({"state": st, "id": rid, "name": name, "cat": cat, "lat": lat_f, "lon": lon_f, "status": status, "srcs": rec.get("contributing_sources")})
                elif dist not in official_dists:
                    coord_issues.append({"state": st, "id": rid, "issue": "non_official_district_name", "dist": dist, "name": name})
                if rec.get("conflicts"):
                    st_conflicts += 1
                    conflict_records.append({"state": st, "id": rid, "name": name, "cat": cat, "dist": dist, "lat": lat_f, "lon": lon_f, "conflicts": rec["conflicts"]})
                if status == "NEEDS_REVIEW":
                    st_nr += 1
                    needs_review_records.append({"state": st, "id": rid, "name": name, "cat": cat, "dist": dist, "lat": lat_f, "lon": lon_f})

                # Source independence check on CROSS_SOURCE_VERIFIED
                if status == "CROSS_SOURCE_VERIFIED":
                    st_csv_verified += 1
                    cs = sorted(set(rec.get("contributing_sources") or []))
                    if len(cs) >= 2:
                        provider_pair_tot["+".join(cs)] += 1
                    elif not ev_providers or (len(ev_providers) == 1 and cs and next(iter(ev_providers)) in cs[0]):
                        # Check if evidence contains a genuinely independent cross-source match or overture multi-provider
                        has_indep = any(
                            isinstance(e, dict) and e.get("type") in (
                                "cross_source_match", "overture_multi_provider_match",
                                "conflict_resolved", "needs_review_resolution",
                            )
                            for e in (rec.get("verification_evidence") or [])
                        )
                        if not has_indep and not (len(ev_providers) >= 1 and any(p not in psrc for p in ev_providers)):
                            st_non_indep += 1
                            if len(single_src_marked_verified) < 50:
                                single_src_marked_verified.append({"state": st, "id": rid, "name": name, "srcs": cs, "ev_types": [e.get("type") or e.get("source") for e in (rec.get("verification_evidence") or []) if isinstance(e, dict)]})

                # Landlocked beach check
                if cat == "beach" and st in LANDLOCKED_STATES:
                    landlocked_beaches.append({"state": st, "id": rid, "name": name, "dist": dist, "lat": lat_f, "lon": lon_f})

                # Source-ID dedup index across all 28 states
                sids = rec.get("source_identifiers") or {}
                for skey in ("wikidata_qid", "geonames_id", "overture_id", "ourairports_id"):
                    sv = sids.get(skey)
                    if sv:
                        global_src_ids[f"{skey}:{sv}"].append((st, rid, name, lat_f, lon_f, cat))
                if sids.get("osm_type") and sids.get("osm_id"):
                    global_src_ids[f"osm:{sids['osm_type'][0]}{sids['osm_id']}"].append((st, rid, name, lat_f, lon_f, cat))

                # Spatial grid for cross-state/intra-state near-dup detection
                nk = norm_key(name)
                if len(nk) >= 3:
                    gx_c = int(lat_f / 0.005)
                    gy_c = int(lon_f / 0.005)
                    spatial_grid[(gx_c, gy_c)].append((st, rid, nk, cat, lat_f, lon_f, name))
                    gx_e = int(round(lat_f / 0.0005))
                    gy_e = int(round(lon_f / 0.0005))
                    intra_exact_buckets[(st, nk, cat, gx_e, gy_e)].append((rid, name, lat_f, lon_f))

                # Unicode & script audit
                all_text_for_ctrl = name + " " + desc[:500]
                if _REPLACEMENT_RE.search(all_text_for_ctrl) or _CTRL_RE.search(all_text_for_ctrl):
                    if len(unicode_corrupt) < 50:
                        unicode_corrupt.append({"state": st, "id": rid, "name": name[:80]})
                if _CJK_RE.search(name):
                    cjk_names.append({"state": st, "id": rid, "name": name, "cat": cat, "dist": dist})

                for fld, bucket_sc, bad_list in (
                    ("name_mr", {"devanagari"}, wrong_script_mr),
                    ("name_gu", {"gujarati"}, wrong_script_gu),
                    ("name_hi", {"devanagari"}, wrong_script_hi),
                ):
                    fv = rec.get(fld)
                    if isinstance(fv, str) and fv.strip():
                        scs = detect_scripts(fv)
                        non_ascii_sc = scs - {"cjk"}
                        if scs and not (scs & bucket_sc):
                            if len(bad_list) < 50:
                                bad_list.append({"state": st, "id": rid, "field": fld, "val": fv[:60], "scripts": sorted(scs)})
                        st_scripts[fld] += 1; script_coverage_tot[fld] += 1

                # Track Indic/regional script coverage inside alternative_names
                alt_joined = " ".join(str(a) for a in (rec.get("alternative_names") or []))
                if alt_joined:
                    for sc in detect_scripts(alt_joined):
                        st_scripts[f"alt_{sc}"] += 1; script_coverage_tot[f"alt_{sc}"] += 1

                # Phase 6 noise / spam / placeholder / residential / industrial scans
                if _TEST_PLACEHOLDER_RE.search(name) and cat not in ("transportation",):
                    if len(test_placeholder_hits) < 100:
                        test_placeholder_hits.append({"state": st, "id": rid, "name": name, "cat": cat, "dist": dist})
                if cat in ("accommodation", "heritage_site", "monument", "national_park", "wildlife_sanctuary"):
                    if _STUDENT_RESIDENTIAL_RE.search(name):
                        # Exclude genuine backpacker hostels unless student/girls/boys/college
                        low = name.lower()
                        if not ("hostel" in low and not any(k in low for k in ("girl", "boy", "ladies", "men", "gent", "student", "college", "university", "nursing", "working women"))):
                            if len(student_res_hits) < 150:
                                student_res_hits.append({"state": st, "id": rid, "name": name, "cat": cat, "subcat": subcat, "dist": dist})
                if cat not in ("tourist_attraction", "transportation", "food_culture") and _NON_TRAVEL_INDUSTRIAL_RE.search(name):
                    if len(industrial_hits) < 100:
                        industrial_hits.append({"state": st, "id": rid, "name": name, "cat": cat, "dist": dist})

                # Privacy / PII / credential scan across ALL fields!
                ok_priv, pfindings = scan_and_filter_privacy(rec)
                if not ok_priv:
                    st_priv += 1
                    if len(privacy_hits) < 200:
                        privacy_hits.append({"state": st, "id": rid, "name": name[:60], "findings": pfindings})

        total_canonical += st_n
        if st_parse_errs:
            file_issues.append({"state": st, "issue": "master_parse_errors", "count": st_parse_errs})
        if csv_rows != st_n and csv_err is None:
            file_issues.append({"state": st, "issue": "csv_row_mismatch", "csv_rows": csv_rows, "jsonl_rows": st_n})
        if v_ok != st_csv_verified:
            file_issues.append({"state": st, "issue": "verified_count_mismatch", "verified_jsonl": v_ok, "master_csv_status": st_csv_verified})
        if k_ok != st_n:
            file_issues.append({"state": st, "issue": "knowledge_count_mismatch", "knowledge_jsonl": k_ok, "master_jsonl": st_n})

        # Compare against old audit_report.json
        prev_audit = json.loads(audit_json.read_text(encoding="utf-8")) if audit_json.is_file() else {}
        prev_u = (prev_audit.get("totals") or {}).get("unique_travel_entities")
        if prev_u is not None and prev_u != st_n:
            file_issues.append({"state": st, "issue": "audit_report_mismatch", "report_unique": prev_u, "actual_master": st_n})

        state_stats[st] = {
            "raw_counts": st_raw_counts,
            "raw_total": st_raw_sum,
            "canonical_entities": st_n,
            "csv_rows": csv_rows,
            "verified_rows": v_ok,
            "knowledge_rows": k_ok,
            "quarantined_rows": q_ok,
            "cross_source_verified": st_csv_verified,
            "verification_pct": round(100.0 * st_csv_verified / max(1, st_n), 2),
            "official_districts": len(official_dists),
            "covered_districts": sum(1 for d in official_dists if st_dists.get(d, 0) > 0),
            "missing_districts": sorted(d for d in official_dists if st_dists.get(d, 0) == 0),
            "unmapped": st_unmapped,
            "conflicts": st_conflicts,
            "needs_review": st_nr,
            "schema_errors": st_schema_errs,
            "privacy_hits": st_priv,
            "non_independent_verified_flags": st_non_indep,
            "by_category": dict(st_cats),
            "by_license": dict(st_lics),
            "by_status": dict(st_status),
            "missing_fields": dict(st_miss),
            "scripts": dict(st_scripts),
            "elapsed_sec": round(time.monotonic() - t0, 2),
        }
        print(
            f"  {st:18s} | n={st_n:7d} | csv={st_csv_verified:5d} | unm={st_unmapped:2d} | conf={st_conflicts} | "
            f"schema_err={st_schema_errs} | priv={st_priv} | {time.monotonic()-t0:.1f}s",
            flush=True,
        )

    # Nationwide duplicate analyses
    dup_global_ids = {k: v for k, v in global_ids.items() if len(v) > 1}
    dup_src_ids_cross_state = []
    dup_src_ids_intra_state = []
    for sk, entries in global_src_ids.items():
        if len(entries) > 1:
            sts = {e[0] for e in entries}
            rec_info = {"source_key": sk, "count": len(entries), "entries": [list(e) for e in entries[:6]]}
            if len(sts) > 1:
                dup_src_ids_cross_state.append(rec_info)
            else:
                dup_src_ids_intra_state.append(rec_info)

    intra_exact_dups = []
    for (st, nk, cat, gx, gy), items in intra_exact_buckets.items():
        if len(items) > 1 and len(nk) >= 4:
            intra_exact_dups.append({"state": st, "norm_name": nk, "cat": cat, "count": len(items), "items": items[:5]})

    # Cross-state spatial near-duplicates (only check cells spanning >= 2 states!)
    cross_state_near_dups = []
    for cell, items in spatial_grid.items():
        if len({x[0] for x in items}) < 2:
            continue
        for i in range(len(items)):
            s1, id1, nk1, c1, la1, lo1, nm1 = items[i]
            for j in range(i + 1, len(items)):
                s2, id2, nk2, c2, la2, lo2, nm2 = items[j]
                if s1 == s2:
                    continue
                if c1 != c2:
                    continue
                d_km = haversine_km(la1, lo1, la2, lo2)
                if d_km <= 0.35:
                    jac = token_jaccard(nk1, nk2)
                    if nk1 == nk2 or jac >= 0.8:
                        cross_state_near_dups.append({
                            "distance_km": round(d_km, 3),
                            "jaccard": round(jac, 2),
                            "a": [s1, id1, nm1, c1, la1, lo1],
                            "b": [s2, id2, nm2, c2, la2, lo2],
                        })

    # Nationwide cross-split leakage check
    id_leak_tv = len(split_ids["train"] & split_ids["validation"])
    id_leak_te = len(split_ids["train"] & split_ids["evaluation"])
    id_leak_ve = len(split_ids["validation"] & split_ids["evaluation"])
    exact_cross_split_leaks = sum(1 for sps in split_exact_dups.values() if len(sps) > 1)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "duration_sec": round(time.monotonic() - started, 2),
        "states_audited": len(states),
        "totals": {
            "raw_total": total_raw,
            "canonical_entities": total_canonical,
            "verified_jsonl_rows": total_verified_rows,
            "knowledge_jsonl_rows": total_knowledge_rows,
            "quarantine_rows": total_quarantine_rows,
            "splits": {"train": total_train, "validation": total_val, "evaluation": total_eval, "sum": total_train + total_val + total_eval},
            "schema_errors": schema_err_tot,
            "manifest_mismatches": len(manifest_mismatches),
            "file_issues": len(file_issues),
            "by_district_extra_states": len(by_district_extra_files),
            "coord_issues": len(coord_issues),
            "elev_issues": len(elev_issues),
            "unmapped_records": len(unmapped_records),
            "conflict_records": len(conflict_records),
            "needs_review_records": len(needs_review_records),
            "landlocked_beaches": len(landlocked_beaches),
            "single_src_marked_verified_flagged": len(single_src_marked_verified),
            "bad_urls_sampled": len(bad_url_samples),
            "unicode_corrupt_sampled": len(unicode_corrupt),
            "cjk_names_total": len(cjk_names),
            "wrong_script_mr_sampled": len(wrong_script_mr),
            "wrong_script_gu_sampled": len(wrong_script_gu),
            "wrong_script_hi_sampled": len(wrong_script_hi),
            "test_placeholder_sampled": len(test_placeholder_hits),
            "student_residential_sampled": len(student_res_hits),
            "industrial_hits_sampled": len(industrial_hits),
            "privacy_hits_total": sum(s["privacy_hits"] for s in state_stats.values()),
            "dup_global_ids": len(dup_global_ids),
            "dup_src_ids_cross_state": len(dup_src_ids_cross_state),
            "dup_src_ids_intra_state": len(dup_src_ids_intra_state),
            "intra_exact_dup_buckets": len(intra_exact_dups),
            "cross_state_near_dups": len(cross_state_near_dups),
            "cross_split_id_leaks": id_leak_tv + id_leak_te + id_leak_ve,
            "cross_split_exact_name_cat_leaks_250m": exact_cross_split_leaks,
            "empty_descriptions": empty_desc_count,
        },
        "by_status": dict(status_tot.most_common()),
        "by_category": dict(cat_tot.most_common()),
        "by_subcategory_top40": dict(subcat_tot.most_common(40)),
        "by_license": dict(lic_tot.most_common()),
        "by_license_scope_top30": dict(lic_scope_tot.most_common(30)),
        "by_evidence_license": dict(ev_lic_tot.most_common()),
        "by_source_url_domain_top25": dict(src_domain_tot.most_common(25)),
        "by_overture_dataset": dict(ov_dataset_tot.most_common()),
        "by_primary_source": dict(primary_src_tot.most_common()),
        "by_provider_pair_top30": dict(provider_pair_tot.most_common(30)),
        "missing_fields_total": dict(missing_fields_tot),
        "script_coverage_total": dict(script_coverage_tot.most_common()),
        "issues": {
            "manifest_mismatches": manifest_mismatches,
            "file_issues": file_issues,
            "by_district_extra_files": by_district_extra_files,
            "schema_err_samples": schema_err_samples,
            "coord_issues": coord_issues[:200],
            "elev_issues": elev_issues[:200],
            "unmapped_records": unmapped_records,
            "conflict_records": conflict_records,
            "needs_review_records": needs_review_records,
            "landlocked_beaches": landlocked_beaches,
            "single_src_marked_verified": single_src_marked_verified,
            "bad_url_samples": bad_url_samples,
            "unicode_corrupt": unicode_corrupt,
            "cjk_names": cjk_names,
            "wrong_script_mr": wrong_script_mr,
            "wrong_script_gu": wrong_script_gu,
            "wrong_script_hi": wrong_script_hi,
            "test_placeholder_hits": test_placeholder_hits,
            "student_res_hits": student_res_hits,
            "industrial_hits": industrial_hits,
            "privacy_hits": privacy_hits,
            "dup_global_ids": dup_global_ids,
            "dup_src_ids_cross_state": dup_src_ids_cross_state,
            "dup_src_ids_intra_state": dup_src_ids_intra_state[:200],
            "intra_exact_dups": intra_exact_dups[:200],
            "cross_state_near_dups": cross_state_near_dups,
        },
        "state_stats": state_stats,
    }
    out_path = AUDIT_DIR / "phase1_baseline_and_anomalies.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Scan] DONE in {report['duration_sec']}s -> {out_path}")
    print(json.dumps(report["totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
