"""Backward-compatible v3.0.0 multilingual, provenance, verification, and licensing enrichment.

Never invents translations, permits, safety claims, or verification evidence.
All localized_names come strictly from source-backed fields and verified Unicode script detection.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Any

# Unicode script blocks for strictly deterministic, non-hallucinated script classification
_SCRIPT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("gu", re.compile(r"[\u0A80-\u0AFF]")),
    ("pa", re.compile(r"[\u0A00-\u0A7F]")),
    ("or", re.compile(r"[\u0B00-\u0B7F]")),
    ("ta", re.compile(r"[\u0B80-\u0BFF]")),
    ("te", re.compile(r"[\u0C00-\u0C7F]")),
    ("kn", re.compile(r"[\u0C80-\u0CFF]")),
    ("ml", re.compile(r"[\u0D00-\u0D7F]")),
    ("si", re.compile(r"[\u0D80-\u0DFF]")),
    ("bo", re.compile(r"[\u0F00-\u0FFF]")),
    ("mni", re.compile(r"[\uABC0-\uABFF]")),
    ("bn_as", re.compile(r"[\u0980-\u09FF]")),
    ("deva", re.compile(r"[\u0900-\u097F]")),
)
_CJK_RE = re.compile(r"[\u4E00-\u9FFF]")

# Default primary Indic language code for resolving ambiguous Bengali/Assamese or Devanagari alt scripts
_STATE_BEN_AS: dict[str, str] = {
    "Assam": "as",
    "West Bengal": "bn",
    "Tripura": "bn",
    "Manipur": "bn",
}
_STATE_DEVA: dict[str, str] = {
    "Maharashtra": "mr",
    "Goa": "kok",
    "Sikkim": "ne",
}

_ALLOWED_RAW_LANGS: frozenset[str] = frozenset({
    "en", "hi", "mr", "gu", "ta", "te", "kn", "ml", "bn", "as", "or", "pa",
    "ne", "kok", "bo", "dz", "mni", "ur", "sd", "sa", "brx", "doi", "mai",
    "sat", "ks", "lus", "kha", "grt", "si",
})

_SOURCE_DEFAULT_LICENSE: dict[str, str] = {
    "wikidata": "CC0-1.0",
    "geonames": "CC-BY-4.0",
    "openstreetmap": "ODbL-1.0",
    "ourairports": "Public-Domain",
    "overturemaps": "CDLA-Permissive-2.0",
}


def merge_licenses(lic_a: str, lic_b: str) -> str:
    """Conservatively combine two source license strings without losing obligations."""
    a = (lic_a or "").strip()
    b = (lic_b or "").strip()
    if not a:
        return b or "UNKNOWN"
    if not b or a == b:
        return a
    if "ODbL" in a or "ODbL" in b or a == "MULTI_SOURCE_SEPARATED" or b == "MULTI_SOURCE_SEPARATED":
        return "MULTI_SOURCE_SEPARATED"
    if "UNKNOWN" in (a, b) or "NOT_VERIFIED" in (a, b):
        return "UNKNOWN"
    parts: set[str] = set()
    for raw in (a, b):
        for tok in raw.split("+"):
            t = tok.strip()
            if t:
                parts.add(t)
    # Drop pure public-domain tokens when stricter attribution licenses are present.
    non_pd = {p for p in parts if p not in ("CC0-1.0", "Public-Domain")}
    if non_pd:
        return "+".join(sorted(non_pd))
    return "CC0-1.0" if "CC0-1.0" in parts else "Public-Domain"


def compute_canonical_id(
    record: dict[str, Any],
    norm_name: str | None = None,
) -> str:
    """Compute a stable, deterministic nationwide canonical entity identifier."""
    sids = record.get("source_identifiers") or {}
    qid = (sids.get("wikidata_qid") or "").strip()
    if qid.startswith("Q") and qid[1:].isdigit():
        return f"sf_wd_{qid}"
    gn = sids.get("geonames_id")
    if gn:
        return f"sf_gn_{gn}"
    oa = sids.get("ourairports_id")
    if oa:
        return f"sf_oa_{oa}"
    ov = (sids.get("overture_id") or "").strip()
    if ov:
        return f"sf_ov_{hashlib.sha256(ov.encode('utf-8')).hexdigest()[:16]}"
    osm_t = str(sids.get("osm_type") or "")
    osm_i = str(sids.get("osm_id") or "")
    if osm_t and osm_i:
        return f"sf_osm_{osm_t[0]}{osm_i}"
    nm = (norm_name or record.get("name") or "").strip().lower()
    raw = f"{record.get('country','')}|{record.get('category','')}|{nm}|{round(float(record['latitude']),4)}|{round(float(record['longitude']),4)}"
    return f"sf_ent_{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


def detect_script_lang(text: str, state: str) -> str | None:
    """Return unambiguous BCP-47 language tag inferred from Indic script block + state, else None."""
    if not text or _CJK_RE.search(text):
        return None
    for code, pat in _SCRIPT_PATTERNS:
        if pat.search(text):
            if code == "bn_as":
                return _STATE_BEN_AS.get(state, "bn")
            if code == "deva":
                return _STATE_DEVA.get(state, "hi")
            return code
    return None


def build_localized_names(
    record: dict[str, Any],
    raw_lang_hints: dict[str, str] | None = None,
) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Build backward-compatible BCP-47 `localized_names` + per-language provenance.

    Never fabricates or translates names; only populates from verified existing fields,
    optional raw source tag hints (e.g., OSM `name:<lang>`), and unambiguous Indic scripts.
    """
    state = str(record.get("state") or "")
    primary_src = str(record.get("primary_source") or "unknown")
    primary_lic = str(record.get("data_license") or _SOURCE_DEFAULT_LICENSE.get(primary_src, "unknown"))
    if primary_lic == "MULTI_SOURCE_SEPARATED":
        primary_lic = _SOURCE_DEFAULT_LICENSE.get(primary_src, "ODbL-1.0")

    loc: dict[str, str] = {}
    prov: dict[str, dict[str, str]] = {}

    def put(lang: str, value: str | None, source: str, license_str: str, method: str) -> None:
        if not value or not isinstance(value, str):
            return
        cleaned = unicodedata.normalize("NFC", value.strip())
        if len(cleaned) < 1 or "\ufffd" in cleaned or lang in loc:
            return
        loc[lang] = cleaned
        prov[lang] = {"source": source, "license": license_str, "method": method}

    raw_name_en = record.get("name_en")
    raw_name = record.get("name")
    if (
        isinstance(raw_name_en, str)
        and raw_name_en.strip()
        and detect_script_lang(raw_name_en, state) is None
        and not _CJK_RE.search(raw_name_en)
    ):
        en_candidate: str | None = raw_name_en
    elif (
        isinstance(raw_name, str)
        and raw_name.strip()
        and detect_script_lang(raw_name, state) is None
        and not _CJK_RE.search(raw_name)
    ):
        en_candidate = raw_name
    else:
        en_candidate = None
    put("en", en_candidate, primary_src, primary_lic, "canonical_field")

    # If `name` or `name_en` holds a native Indic script, route it to its real language code!
    for raw_cand in (raw_name, raw_name_en):
        if isinstance(raw_cand, str) and raw_cand.strip():
            name_script_lang = detect_script_lang(raw_cand, state)
            if name_script_lang and name_script_lang not in loc:
                put(name_script_lang, raw_cand, primary_src, primary_lic, "canonical_native_script_detected")

    # Script-guard existing v2 language fields before promoting them into localized_names.
    nm_mr = record.get("name_mr")
    if isinstance(nm_mr, str) and nm_mr.strip() and re.search(r"[\u0900-\u097F]", nm_mr):
        put("mr", nm_mr, primary_src, primary_lic, "v2_field_script_verified")
    nm_gu = record.get("name_gu")
    if isinstance(nm_gu, str) and nm_gu.strip() and re.search(r"[\u0A80-\u0AFF]", nm_gu):
        put("gu", nm_gu, primary_src, primary_lic, "v2_field_script_verified")
    nm_hi = record.get("name_hi")
    if isinstance(nm_hi, str) and nm_hi.strip() and re.search(r"[\u0900-\u097F]", nm_hi):
        put("hi", nm_hi, primary_src, primary_lic, "v2_field_script_verified")

    # Raw source explicit language tags (e.g. OSM name:ta, or missing name:hi/mr/gu) fill gaps cleanly
    # with explicit ODbL-1.0 provenance when sourced from cached OSM JSON.
    for lang, val in (raw_lang_hints or {}).items():
        if lang in _ALLOWED_RAW_LANGS and lang != "en" and val and isinstance(val, str):
            put(lang, val, "openstreetmap", "ODbL-1.0", "raw_osm_cache_name_tag")

    # Script-verified promotion of remaining Indic labels from `alternative_names`.
    for alt in record.get("alternative_names") or []:
        if not isinstance(alt, str) or len(alt.strip()) < 2:
            continue
        inferred = detect_script_lang(alt, state)
        if inferred and inferred not in loc:
            put(inferred, alt, primary_src, primary_lic, "alternative_names_script_detected")

    return loc, prov


def compute_legal_eligibility(record: dict[str, Any]) -> dict[str, Any]:
    """Compute strict per-record legal/license eligibility flags (conservative interpretation)."""
    lic = str(record.get("data_license") or "UNKNOWN")
    status = str(record.get("verification_status") or "SOURCE_COLLECTED")
    ov_ds = (record.get("source_identifiers") or {}).get("overture_datasets") or []
    has_atp = any(str(d).lower() == "alltheplaces" for d in ov_ds)
    has_pinmeto = any(str(d).lower() == "pinmeto" for d in ov_ds)
    is_usable_status = status not in ("QUARANTINED", "NEEDS_REVIEW")

    odbl = lic in ("ODbL-1.0", "MULTI_SOURCE_SEPARATED")
    unknown = lic in ("UNKNOWN", "NOT_VERIFIED", "", "MISSING")
    cc_by_sa = "CC-BY-SA" in lic

    review_flag: str | None = None
    if unknown or cc_by_sa:
        review_flag = "EXCLUDED_UNKNOWN_OR_SA_LICENSE"
    elif odbl:
        review_flag = "ODBL_SHAREALIKE_REVIEW_REQUIRED_FOR_MODEL_WEIGHTS"
    elif has_atp:
        review_flag = "ALLTHEPLACES_UPSTREAM_CRAWL_LEGAL_REVIEW_REQUIRED"
    elif has_pinmeto:
        review_flag = "PINMETO_RELEASE_NOTICE_REVIEW_REQUIRED"

    attribution_req = lic not in ("CC0-1.0", "Public-Domain")
    rag_ok = is_usable_status and not unknown and not cc_by_sa
    comm_ok = is_usable_status and not unknown and not cc_by_sa
    # Conservative ML training eligibility excludes ODbL, CC-BY-SA, unknown, AllThePlaces, PinMeTo, and low-trust statuses.
    ml_ok = (
        is_usable_status
        and not unknown
        and not cc_by_sa
        and not odbl
        and not has_atp
        and not has_pinmeto
        and status in ("GEOGRAPHICALLY_VALIDATED", "CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")
    )
    redistribution = (
        "excluded"
        if (unknown or cc_by_sa or not is_usable_status)
        else ("permitted_with_odbl_sharealike" if odbl else ("permitted_with_attribution" if attribution_req else "permitted_unrestricted"))
    )

    return {
        "rag_eligible": rag_ok,
        "commercial_eligible": comm_ok,
        "ml_training_eligible": ml_ok,
        "odbl_sharealike_applies": odbl,
        "attribution_required": attribution_req,
        "public_redistribution": redistribution,
        "license_review_flag": review_flag,
    }


def _is_independent_pair(primary_src: str, other_src: str) -> bool:
    """Return True when two source identifiers represent genuinely independent providers."""
    p = primary_src.strip().lower()
    o = other_src.strip().lower()
    if not o or o in ("unknown", "none", "overture", "overture-signals"):
        return False
    if p == o:
        return False
    if p == "overturemaps" and (
        o in ("overture", "overturemaps", "overture-signals") or o.startswith("overture:")
    ):
        return False
    # Wikidata and Wikipedia are Wikimedia sister projects and frequently mirror coordinates/claims.
    wikimedia = {"wikidata", "wikipedia", "wikipedia_en_rest_summary", "wikimedia"}
    if p in wikimedia and o in wikimedia:
        return False
    return True


def has_independent_evidence(record: dict[str, Any]) -> tuple[bool, bool, bool]:
    """Check source independence strictly.

    Returns `(is_independent, has_name_cross_match, has_ov_multi_provider)`.
    """
    primary_src = str(record.get("primary_source") or "").strip().lower()
    cs_norm = {str(s).strip().lower() for s in (record.get("contributing_sources") or []) if s}
    has_distinct_cs = False
    if len(cs_norm) >= 2:
        cs_list = sorted(cs_norm)
        for i in range(len(cs_list)):
            for j in range(i + 1, len(cs_list)):
                if _is_independent_pair(cs_list[i], cs_list[j]):
                    has_distinct_cs = True
                    break
            if has_distinct_cs:
                break

    ev = record.get("verification_evidence") or []
    has_name_cross_match = False
    has_ov_multi = False
    has_explicit_resolution = False

    for e in ev:
        if not isinstance(e, dict):
            continue
        etype = str(e.get("type") or "")
        if etype in ("cross_source_match", "bulk_cross_source_match", "cross_source_match_restored"):
            prov = str(e.get("provider") or e.get("source") or "")
            if _is_independent_pair(primary_src, prov):
                has_name_cross_match = True
        elif etype in ("overture_multi_provider_corroboration", "overture_multi_provider_match"):
            provs = e.get("providers") or e.get("datasets") or []
            clean_p = {
                str(p).strip().lower()
                for p in provs
                if str(p).strip().lower() not in ("overture", "overture-signals", "overturemaps", "")
            }
            if len(clean_p) >= 2:
                has_ov_multi = True
        elif etype in ("conflict_resolved", "needs_review_resolution"):
            has_explicit_resolution = True

    if not has_ov_multi:
        ov_ds = {
            str(d).strip().lower()
            for d in ((record.get("source_identifiers") or {}).get("overture_datasets") or [])
            if str(d).strip().lower() not in ("overture", "overture-signals", "overturemaps", "")
        }
        if len(ov_ds) >= 2:
            has_ov_multi = True

    is_indep = has_distinct_cs or has_name_cross_match or has_ov_multi
    return is_indep, (has_distinct_cs or has_name_cross_match), has_ov_multi


def has_independent_corroboration(record: dict[str, Any]) -> bool:
    """Return True if record carries genuinely independent cross-source corroboration."""
    return has_independent_evidence(record)[0]


def compute_field_verification_and_uncertainty(record: dict[str, Any]) -> tuple[dict[str, str], list[str], float]:
    """Attach honest field-level verification tags, uncertainty flags, and confidence score."""
    status = str(record.get("verification_status") or "SOURCE_COLLECTED")
    ev = list(record.get("verification_evidence") or [])
    conflicts = list(record.get("conflicts") or [])
    ov_ds = (record.get("source_identifiers") or {}).get("overture_datasets") or []

    is_indep, has_name_cross_match, has_ov_multi = has_independent_evidence(record)
    has_coord_fix = any(
        isinstance(e, dict)
        and (
            e.get("type") == "coordinate_correction"
            or (
                e.get("type") == "master_audit_fix"
                and "elevation_feet_to_meters" not in str(e.get("reason") or "")
                and "consensus" in str(e.get("reason") or "")
            )
        )
        for e in ev
    )
    has_cross_match = has_name_cross_match or has_ov_multi
    has_redirect_mismatch = any(
        isinstance(e, dict) and e.get("resolution") in ("wikipedia_article_subject_mismatch", "wikipedia_redirect_to_host_palace", "wikipedia_wikibase_item_mismatch")
        for e in ev
    )
    has_elev = record.get("elevation_m") is not None
    has_web = bool(record.get("official_website"))
    dist = record.get("district")

    if conflicts:
        coord_state = "conflict_retained"
    elif has_name_cross_match or has_coord_fix:
        coord_state = "cross_source_corroborated"
    elif has_ov_multi:
        coord_state = "overture_conflated_multi_contributor"
    elif dist:
        coord_state = "polygon_validated_single_source"
    else:
        coord_state = "single_source_unmapped"

    fv = {
        "coordinates": coord_state,
        "name": (
            "multi_source_corroborated"
            if (status == "CROSS_SOURCE_VERIFIED" and has_name_cross_match)
            else ("overture_conflated_multi_contributor" if has_ov_multi else "single_source_present")
        ),
        "category": "rule_audited" if any(isinstance(e, dict) and e.get("type") == "category_correction" for e in ev) else "source_mapped",
        "district": "boundary_polygon_verified" if dist else "unmapped_or_border_uncertain",
        "elevation_m": (
            "unit_corrected_audited"
            if any(isinstance(e, dict) and "elevation_feet_to_meters" in str(e.get("reason") or "") for e in ev)
            else ("source_present" if has_elev else "missing")
        ),
        "official_website": "url_syntax_valid_unprobed" if has_web else "missing",
        "operating_status": "not_live_verified",
    }

    flags: list[str] = []
    if not is_indep:
        flags.append("uncorroborated_single_source")
    if not has_elev:
        flags.append("missing_elevation")
    if not dist:
        flags.append("unmapped_border_or_disputed_location")
    if conflicts:
        flags.append("retained_coordinate_conflict")
    if has_redirect_mismatch:
        flags.append("wikipedia_subject_mismatch_excluded")
    if status == "NEEDS_REVIEW":
        flags.append("needs_human_review")
    if any(str(d).lower() == "alltheplaces" for d in ov_ds):
        flags.append("alltheplaces_upstream_review")
    if any(str(d).lower() == "pinmeto" for d in ov_ds):
        flags.append("pinmeto_notice_review")

    conf = 0.45
    if status == "MANUALLY_VERIFIED":
        conf = 0.95
    elif status == "CROSS_SOURCE_VERIFIED":
        conf = 0.85 if not conflicts else 0.72
    elif status == "GEOGRAPHICALLY_VALIDATED":
        conf = 0.62 if has_elev or has_web else 0.55
    elif status == "SCHEMA_VALIDATED":
        conf = 0.40
    elif status == "NEEDS_REVIEW":
        conf = 0.30
    else:
        conf = 0.25

    return fv, flags, round(conf, 2)
