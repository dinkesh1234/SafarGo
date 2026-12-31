"""Executable SafarGo Master Dataset Audit, Correction, Deduplication & v3.0.0 Finalizer.

Runs deterministically across all 28 Indian states (never touches Raw/!):
  1. Applies empirically verified coordinate, elevation-unit, and conflict fixes.
  2. Cleans Unicode corruption, wrong-script name assignments, placeholder/test names,
     student/girls/boys/ladies hostels, non-travel clinical/industrial junk, and
     foreign-locale CJK duplicate/spam pins (preserving real restaurants & Himalayan border peaks).
  3. Performs source-independence verification on all CROSS_SOURCE_VERIFIED records
     and a nationwide bulk cross-source verification pass against all cached independent refs
     (GeoNames IN.zip nationwide, OurAirports nationwide, all 28 states' OSM places bulk dumps).
  4. Performs nationwide deduplication across all 28 states (exact IDs, confirmed same-entity
     source IDs — never merging brand/operator Q-IDs — exact intra-state dups, and <=350 m
     cross-state near-duplicates), preserving legitimate cross-border features via `shared_states`
     and writing a reversible `duplicate_merge_audit_trail.jsonl`.
  5. Enriches every record to backward-compatible schema v3.0.0 (`canonical_id`, `localized_names`,
     `localized_names_provenance`, `legal_eligibility`, `field_verification`, `uncertainty_flags`,
     `verification_confidence`).
  6. Rebuilds nationwide entity-grouped, leakage-free deterministic splits (train/val/eval),
     license-segregated `permissive_non_odbl.jsonl` + `_ml_permissive` exports, state-wise
     CSV/by_district/verified/knowledge/quarantine outputs, and SHA-256 manifests (`v3.0.0`).
"""

from __future__ import annotations

import csv
import gc
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.multilingual_schema import (
    _ALLOWED_RAW_LANGS,
    build_localized_names,
    compute_canonical_id,
    compute_field_verification_and_uncertainty,
    compute_legal_eligibility,
    has_independent_corroboration,
    merge_licenses,
)
from Processing.privacy_filter import redact_pii_text, scan_and_filter_privacy
from Processing.regional_pipeline import score_regional_quality
from Processing.regional_verifier import haversine_km
from Processing.schema_validator import load_schema, validate_record
from Processing.storage import (
    CanonicalRegionPaths,
    atomic_write_jsonl,
    atomic_write_text,
    sha256_file,
    update_dataset_manifest,
)
from Scripts.finalize_region import fold_diacritics

DATA_ROOT = AI_ROOT.parent / "AI Data"
META_INDIA = DATA_ROOT / "Metadata" / "India"
SHARED_CACHE = DATA_ROOT / "Metadata" / "_shared_cache"
AUDIT_DIR = DATA_ROOT / "Metadata" / "_master_audit"
SCHEMA_V3 = DATA_ROOT / "Schemas" / "regional_destination.v3.schema.json"

# Empirically confirmed elevation-unit, coordinate, category & conflict fixes (verified via Phase 1-3 audit)
CONFIRMED_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q28173156": {
        "elevation_m": 3048.0,
        "reason": "dzuluk_elevation_feet_to_meters_fix",
        "details": "Corrected impossible elevation 10000.0 m (10,000 ft entered as meters) to 3048.0 m (10,000 ft * 0.3048).",
    },
    "wd_Q18126101": {
        "latitude": 26.96683,
        "longitude": 93.638792,
        "elevation_m": 100.0,
        "clear_conflicts": True,
        "reason": "itanagar_airport_ourairports_osm_consensus",
        "details": "Updated rounded Wikidata coord (26.97, 93.664722) to OurAirports IN-0308 exact ARP (26.96683, 93.638792, elev 328 ft = 100.0 m), corroborated by OSM (26.969815, 93.641925).",
    },
    "wd_Q7142134": {
        "latitude": 28.064786,
        "longitude": 95.336952,
        "elevation_m": 145.4,
        "clear_conflicts": True,
        "reason": "pasighat_airport_ourairports_osm_consensus",
        "details": "Updated rounded Wikidata coord (28.1, 95.383333, ~5.99 km NE) to OurAirports VEPG exact ARP (28.064786, 95.336952, elev 477 ft = 145.4 m), 86 m from OSM (28.065492, 95.336512).",
    },
    "wd_Q3065077": {
        "clear_conflicts": True,
        "reason": "ravangla_town_centroid_variance_resolved",
        "details": "Minor 1.49 km hill-town center variance between Wikidata (27.2925, 88.359444) and OSM (27.305127, 88.364472); both inside Namchi district, Sikkim.",
    },
    "wd_Q6933740": {
        "latitude": 9.900182,
        "longitude": 76.387564,
        "district": "Ernakulam",
        "division": "Kerala State",
        "reason": "mulanthuruthy_church_osm_consensus",
        "details": "Corrected Wikidata mislocation in Malappuram (11.175, 75.9187; ~150.7 km north) to exact Ernakulam cathedral location (9.900182, 76.387564) corroborated by OSM w716028819.",
    },
    "wd_Q4849778": {
        "latitude": 20.48475,
        "longitude": 86.43903,
        "district": "Kendrapara",
        "division": "Central Division",
        "reason": "baladevjew_temple_osm_consensus",
        "details": "Corrected Wikidata mislocation in Puri (20.03333, 86.03333; ~65.6 km SW) to exact Kendrapara temple location (20.48475, 86.43903) corroborated by OSM w502811933.",
    },
    "wd_Q5792262": {
        "latitude": 8.754665,
        "longitude": 77.024322,
        "reason": "tbgri_palode_osm_consensus",
        "details": "Corrected Wikidata city-center coord (8.5036, 76.9521) to exact Palode campus (8.754665, 77.024322) corroborated by OSM n5296963918.",
    },
    "wd_Q4789425": {
        "latitude": 15.444894,
        "longitude": 73.96645,
        "reason": "mangueshi_temple_osm_consensus",
        "details": "Corrected Wikidata offset coord (15.51631, 73.983; ~8.1 km N) to exact Priol/Mardol temple coord (15.444894, 73.96645) corroborated by OSM w614843591.",
    },
    "wd_Q471838": {
        "latitude": 11.479226,
        "longitude": 77.863938,
        "reason": "sankagiri_fort_osm_consensus",
        "details": "Corrected Wikidata offset coord (11.77, 78.203; ~49.1 km NE) to exact Sankagiri Fort coord (11.479226, 77.863938) corroborated by OSM n7689382152.",
    },
    "wd_Q7683141": {
        "latitude": 12.013035,
        "longitude": 78.396544,
        "reason": "tangrakottai_fort_osm_consensus",
        "details": "Corrected rounded Wikidata coord (12.07, 78.16; ~26.5 km W) to exact Thenkaraikottai fort coord (12.013035, 78.396544) corroborated by OSM w1152520631.",
    },
    "wd_Q6430437": {
        "latitude": 22.80766,
        "longitude": 85.36451,
        "elevation_m": 600.0,
        "reason": "hirni_falls_osm_consensus",
        "details": "Corrected rounded Wikidata coord (22.8667, 85.3333; ~7.3 km NW) to exact Hirni Falls coord (22.80766, 85.36451, elev 600 m) corroborated by OSM n9261962909.",
    },
    "osm_n2498267012": {
        "latitude": 10.234851,
        "longitude": 76.33099,
        "reason": "annamanada_temple_overture_consensus",
        "details": "Corrected OSM offset coord (10.45093, 76.330914; ~24.0 km N) to exact Annamanada Mahadeva Temple coord (10.234851, 76.33099) corroborated by Overture & Wikipedia/Mapcarta.",
    },
    "wd_Q7588954": {
        "latitude": 19.121741,
        "longitude": 72.874401,
        "district": "Mumbai Suburban",
        "division": "Konkan Division",
        "reason": "st_john_baptist_seepz_osm_consensus",
        "details": "Corrected Wikidata Thane coord (19.194967, 72.975816) on 'St. John the Baptist Church, Mumbai' to exact ruined SEEPZ Marol Mumbai Suburban location (19.121741, 72.874401) corroborated by OSM n5936660853.",
    },
    "wd_Q7444210": {
        "category": "garden_park",
        "reason": "secretariat_park_category_fix",
        "details": "Reclassified urban park 'Secretariat Park, Chennai' from wildlife_sanctuary to garden_park.",
    },
    "oa_26571": {
        "district": "Pathankot",
        "division": "Jalandhar division",
        "reason": "pathankot_airport_district_fix",
        "details": "Assigned Pathankot Airport (32.23361, 75.63444) to Pathankot district, Punjab (border polygon gap).",
    },
    "osm_w297287260": {
        "state": "Punjab",
        "district": "Pathankot",
        "division": "Jalandhar division",
        "reason": "pathankot_afs_state_district_fix",
        "details": "Assigned Pathankot Air Force Station (32.23801, 75.62739) to Pathankot district, Punjab (duplicate copy previously mapped to Kangra, HP).",
    },
}

# Confirmed wrong foreign Wikidata Q-IDs attached by upstream editors to distinct real-world places
CLEAR_MISMATCHED_QID_RECORDS: dict[str, str] = {
    "osm_w555716222": "Gingee's Krishnagiri Fort (Viluppuram) mistakenly carried Q6437519 (Krishnagiri Fort in Krishnagiri district, 133 km away).",
    "osm_w691012449": "Secretariat Colony Govt Park (Adambakkam) mistakenly carried Q7444210 (Secretariat Park, Fort St. George, 16.6 km away).",
}

# Confirmed duplicate pairs that share the same Wikidata Q-ID after consensus fix (minor spelling variance)
CONFIRMED_SAME_QID_MERGES: frozenset[str] = frozenset({
    "Q6933740", "Q4849778", "Q5792262", "Q4789425", "Q471838", "Q7683141",
    "Q6430437", "Q4767889", "Q7588954", "Q3364480", "Q3445863", "Q390831",
    "Q3064830", "Q5312103",
})

_VALID_URL_RE = re.compile(r"^https?://[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}(?:[:/?#][^\s\x00-\x1f]*)?$", re.I)
_WKT_POINT_RE = re.compile(r"Point\(\s*([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s*\)")
_WD_TYPE_CAT_MAP: tuple[tuple[str, str], ...] = (
    ("wildlife sanctuary", "wildlife_sanctuary"),
    ("national park", "national_park"),
    ("bird sanctuary", "wildlife_sanctuary"),
    ("tiger reserve", "wildlife_sanctuary"),
    ("waterfall", "waterfall"),
    ("museum", "museum"),
    ("beach", "beach"),
    ("cave", "cave"),
    ("fort", "fort"),
    ("castle", "fort"),
    ("palace", "monument"),
    ("monument", "monument"),
    ("memorial", "monument"),
    ("tomb", "monument"),
    ("mausoleum", "monument"),
    ("stepwell", "heritage_site"),
    ("archaeological", "heritage_site"),
    ("heritage", "heritage_site"),
    ("temple", "religious"),
    ("mosque", "religious"),
    ("church", "religious"),
    ("gurdwara", "religious"),
    ("gurudwara", "religious"),
    ("shrine", "religious"),
    ("monastery", "religious"),
    ("dargah", "religious"),
    ("railway station", "transportation"),
    ("train station", "transportation"),
    ("airport", "transportation"),
    ("airfield", "transportation"),
    ("helipad", "transportation"),
    ("bus station", "transportation"),
    ("river", "lake_river"),
    ("lake", "lake_river"),
    ("reservoir", "lake_river"),
    ("dam", "lake_river"),
    ("mountain", "mountain_trek"),
    ("peak", "mountain_trek"),
    ("hill station", "hill_station"),
    ("hill", "mountain_trek"),
    ("garden", "garden_park"),
    ("park", "garden_park"),
    ("hotel", "accommodation"),
    ("resort", "accommodation"),
    ("restaurant", "food_culture"),
    ("village", "locality"),
    ("town", "locality"),
    ("city", "locality"),
)
_PRE2000_OR_BORDER_FLAGS: dict[str, str] = {
    "gn_1440872": "possible_interstate_admin_mismatch_uttarakhand",
    "gn_1440971": "possible_interstate_admin_mismatch_uttarakhand",
    "gn_1440979": "possible_interstate_admin_mismatch_uttarakhand",
    "gn_8432850": "possible_interstate_admin_mismatch_uttar_pradesh",
    "osm_w277887026": "possible_interstate_border_delhi_up",
    "gn_1256429": "historical_or_eroded_coastal_feature",
    "osm_w791717307": "restricted_defense_facility_not_public_tourism",
}

_CTRL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")
_CJK_RE = re.compile(r"[\u4E00-\u9FFF\u3040-\u30C3\u30C5-\u30FF]")

_BORDER_CJK_ALLOW_STATES = frozenset({"Arunachal Pradesh", "Sikkim", "Uttarakhand", "Himachal Pradesh"})
_LEGIT_CJK_FOOD_RE = re.compile(
    r"(japanese|ramen|sushi|izakaya|bakery|cafe|coffee|restaurant|hotel|momo|club|miyabi|daikichi|kufuraku|ichizen|pan|kobo)",
    re.I,
)
_EXACT_PLACEHOLDER_RE = re.compile(
    r"^(?:na|n/a|temp\s*ref|unnamed|test|testing|demo|sample|placeholder|null|none|unknown|unknown\s+services|tbd|asdf|qwer|x{3,}|\?+|-+|0{3,}|1234+|9999+|[1-8]\d{5})$",
    re.I,
)
_GARBAGE_TITLE_RE = re.compile(
    r"(?:^#__new__movies__|bhag\s+milkha\s+bhag|\[duplicate\])",
    re.I,
)
_CLOSED_DISUSED_RE = re.compile(
    r"\b(?:permanently\s+closed|closed\s+permanently|disused\s+station|demolished|now\s+defunct|no\s+longer\s+exists?)\b",
    re.I,
)
_INSURANCE_AGENT_RE = re.compile(r"\b(?:insurance\s+agent|lic\s+agent|hdfc\s+ergo)\b", re.I)
_DENTAL_CLINIC_RE = re.compile(
    r"\b(?:dental\s+clinic|orthodontic|pathology\s+lab|diagnostic\s+cent(?:er|re)|medical\s+store|chemist\s+and\s+druggist)\b",
    re.I,
)
_TUITION_COACH_RE = re.compile(
    r"\b(?:tuition\s+cent(?:er|re)|coaching\s+class(?:es)?|coaching\s+cent(?:er|re))\b",
    re.I,
)
_ADVOCATE_PERSONAL_RE = re.compile(r"^\s*adv(?:ocate|\.)\s+[A-Z]|badodra\s+advocate\b|\badvocate\s*$", re.I)
_SUBSTATION_UTIL_RE = re.compile(
    r"\b(?:\d{2,3}\s*kv\b|geb\s+substation|electricity\s+substation|sewage\s+treatment|dumping\s+ground)\b",
    re.I,
)
_REAL_ESTATE_SPAM_RE = re.compile(r"\bvillas?\s+flats?\s+plots?\b|\bplots?\s+for\s+sale\b", re.I)
_STUDENT_HOSTEL_RE = re.compile(
    r"\b(?:girls?\s+hostel|boys?\s+hostel|boy\s+hostel|ladies\s+hostel|mens?\s+hostel|gents\s+hostel|"
    r"working\s+wom[ae]n.?s?\s+hostel|working\s+men.?s?\s+hostel|student\s+hostel|"
    r"college\s+hostel|university\s+hostel|nursing\s+hostel|govt\.?\s+girls?\s+hostel|"
    r"government\s+girls?\s+hostel|government\s+boys?\s+hostel|"
    r"pg\s+for\s+(?:boys|girls|ladies|gents)|paying\s+guest\s+for\s+(?:boys|girls|ladies|gents)|bachelor\s+pg|"
    r"police\s+quarter|staff\s+quarter|gpra\s+complex|co-?op(?:erative)?\s+housing\s+society)\b",
    re.I,
)
_STRICT_NON_TRAVEL_RE = re.compile(
    r"\b(?:sub\s*station|transformer|slaughter\s+house|cold\s+storage|poultry\s+farm|"
    r"brick\s+kiln|stone\s+crusher|tyre\s+puncture|auto\s+workshop)\b",
    re.I,
)
_MILL_GODOWN_RE = re.compile(r"\b(?:rice\s+mill|flour\s+mill|saw\s+mill|godown|cement\s+factory)\b", re.I)
_TRAVEL_RESCUE_RE = re.compile(
    r"\b(?:temple|mandir|masjid|mosque|church|gurudwara|dargah|hotel|resort|lodge|inn|"
    r"restaurant|cafe|dhaba|suites|loft|park|garden|lake|museum|fort|palace|ghat|falls|waterfall|vegan)\b",
    re.I,
)
_ROAD_RESCUE_RE = re.compile(r"\b(?:road|rd|chowk|circle|square|marg|street|lane|colony\s+gurudwara|bus\s+stop|station)\b", re.I)

# Facility-type headword groups that must NOT cross-match as the same real-world place.
_FACILITY_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"hotel", "resort", "resorts", "lodge", "inn", "motel", "homestay", "hostel", "villa", "suites"}),
    frozenset({"temple", "mandir", "mosque", "masjid", "church", "gurudwara", "dargah", "shrine", "ashram", "math"}),
    frozenset({"restaurant", "cafe", "bakery", "dhaba", "bistro", "pizzeria", "eatery", "canteen", "mess"}),
    frozenset({"airport", "airfield", "helipad", "railway", "junction", "bus", "stop", "stand", "metro"}),
    frozenset({"park", "garden", "sanctuary", "reserve"}),
)
_CHAIN_BRAND_EXACT = frozenset({
    "kfc", "domino s", "dominos", "pizza hut", "mcdonald s", "mcdonalds", "subway", "starbucks",
    "burger king", "haldiram s", "haldirams", "cafe coffee day", "ccd", "barista", "oyo",
    "sbi", "hdfc", "icici", "axis bank", "indian oil", "bharat petroleum", "hp petrol pump",
    "baskin robbins", "monginis", "mio amore", "reliance", "jio", "airtel",
})
_ADDRESS_EXTRACT_RE = re.compile(r"Address:\s*([^.]{6,220})\.?", re.I)
_CAT_FIX_NAT_CATS = frozenset({
    "national_park", "wildlife_sanctuary", "fort", "monument", "heritage_site",
    "beach", "waterfall", "cave", "lake_river", "mountain_trek", "hill_station",
})
_CAT_FIX_ACCOM_RE = re.compile(
    r"\b(?:hotel|hotels|resort|resorts|homestay|home\s+stay|guest\s+house|guesthouse|"
    r"lodge|jungle\s+camp|safari\s+camp|taj\s+safari|farm\s+villa|villa|villas|motel|suites|inn)\b",
    re.I,
)
_CAT_FIX_FOOD_RE = re.compile(
    r"\b(?:restaurant|cafe|café|dhaba|bakery|bistro|pizzeria|eatery|bar\s+&\s+grill)\b",
    re.I,
)

# Categories allowed to be cross-source verified if matching within radius
_VERIFY_COMPAT = {
    "fort": {"fort", "monument", "heritage_site", "tourist_attraction", "locality"},
    "monument": {"monument", "fort", "heritage_site", "tourist_attraction", "museum", "religious", "locality"},
    "heritage_site": {"heritage_site", "monument", "fort", "museum", "tourist_attraction", "religious", "cave", "locality"},
    "museum": {"museum", "heritage_site", "monument", "tourist_attraction"},
    "religious": {"religious", "heritage_site", "monument", "tourist_attraction"},
    "beach": {"beach", "tourist_attraction", "locality"},
    "waterfall": {"waterfall", "tourist_attraction", "mountain_trek"},
    "cave": {"cave", "heritage_site", "religious", "tourist_attraction"},
    "mountain_trek": {"mountain_trek", "hill_station", "tourist_attraction", "locality"},
    "hill_station": {"hill_station", "mountain_trek", "tourist_attraction", "locality"},
    "lake_river": {"lake_river", "wildlife_sanctuary", "tourist_attraction", "garden_park", "locality"},
    "national_park": {"national_park", "wildlife_sanctuary", "tourist_attraction", "garden_park"},
    "wildlife_sanctuary": {"wildlife_sanctuary", "national_park", "lake_river", "tourist_attraction", "garden_park"},
    "garden_park": {"garden_park", "tourist_attraction", "wildlife_sanctuary", "lake_river"},
    "accommodation": {"accommodation", "food_culture", "tourist_attraction"},
    "food_culture": {"food_culture", "accommodation", "tourist_attraction"},
    "transportation": {"transportation", "tourist_attraction", "locality"},
    "tourist_attraction": {"tourist_attraction", "locality", "fort", "monument", "heritage_site", "museum", "religious", "beach", "waterfall", "cave", "mountain_trek", "hill_station", "lake_river", "national_park", "wildlife_sanctuary", "garden_park", "transportation", "food_culture", "accommodation"},
}
_GENERIC_SINGLE_NAMES = frozenset({
    "temple", "mandir", "mosque", "masjid", "church", "hotel", "restaurant", "cafe",
    "fuel", "petrol pump", "bus stop", "bus stand", "station", "park", "garden",
    "beach", "lake", "dam", "river", "fort", "museum", "market", "bazaar", "mall",
    "cinema", "theatre", "guest house", "resort", "hostel", "bakery", "sweets", "tea",
    "shiv mandir", "shiva temple", "hanuman mandir", "hanuman temple", "mahadev mandir",
    "ram mandir", "krishna temple", "kali mandir", "ganesh mandir", "jama masjid",
    "durga mandir", "sai baba temple", "india", "home", "office", "palace", "residency",
})
_STOP_WORDS = frozenset({
    "the", "of", "and", "in", "at", "by", "for", "to", "a", "an",
    "shree", "shri", "sri", "sree", "new", "old", "main", "hotel", "resort", "lodge",
    "restaurant", "cafe", "temple", "mandir", "masjid", "mosque", "church", "gurudwara",
    "park", "garden", "station", "stop", "stand", "road", "near", "opp", "india",
})


def norm_key(name: str) -> str:
    folded = fold_diacritics(unicodedata.normalize("NFKC", name or "").lower())
    cleaned = re.sub(r"[^\w\u0900-\u0DFF\u0F00-\u0FFF\uABC0-\uABFF]+", " ", folded)
    return " ".join(cleaned.split())


def token_jaccard(a: str, b: str) -> float:
    ta = {t for t in a.split() if len(t) > 1 and t not in _STOP_WORDS}
    tb = {t for t in b.split() if len(t) > 1 and t not in _STOP_WORDS}
    if not ta or not tb:
        return 1.0 if a == b and a else 0.0
    return len(ta & tb) / len(ta | tb)


def is_safe_name_match(nm_a: str, nm_b: str, min_jaccard: float = 0.85) -> bool:
    """Return True only when two normalized names match without conflicting facility headwords."""
    if not nm_a or not nm_b:
        return False
    if nm_a == nm_b:
        return True
    toks_a = set(nm_a.split())
    toks_b = set(nm_b.split())
    grp_a = {idx for idx, grp in enumerate(_FACILITY_GROUPS) if toks_a & grp}
    grp_b = {idx for idx, grp in enumerate(_FACILITY_GROUPS) if toks_b & grp}
    if grp_a and grp_b and not (grp_a & grp_b):
        return False
    ta = {t for t in toks_a if len(t) > 1 and t not in _STOP_WORDS}
    tb = {t for t in toks_b if len(t) > 1 and t not in _STOP_WORDS}
    if not ta or not tb:
        return False
    return (len(ta & tb) / len(ta | tb)) >= min_jaccard


def extract_address_key(desc: str) -> str:
    """Extract normalized Address substring from Overture-style descriptions, if specific."""
    m = _ADDRESS_EXTRACT_RE.search(desc or "")
    if not m:
        return ""
    norm = norm_key(m.group(1))
    # Require >= 2 tokens and >= 10 chars so generic city-only addresses never trigger merges.
    return norm if (len(norm) >= 10 and len(norm.split()) >= 2) else ""


def fix_obvious_category_mismatch(rec: dict[str, Any], now_iso: str) -> str | None:
    """Reclassify unambiguous Overture lodging/dining records mislabeled as natural/heritage POIs."""
    if rec.get("primary_source") != "overturemaps":
        return None
    cat = str(rec.get("category") or "")
    if cat not in _CAT_FIX_NAT_CATS:
        return None
    nm = str(rec.get("name") or "")
    subcat = str(rec.get("subcategory") or "").lower()
    # Preserve authentic forts, palaces, memorials, ruins, and monuments even if operating a heritage hotel.
    if cat in ("fort", "monument", "heritage_site") and re.search(
        r"\b(?:fort|palace|monument|memorial|tomb|stepwell|baori|ruins|archaeological|pillar|citadel|mahal)\b",
        nm,
        re.I,
    ):
        return None
    new_cat: str | None = None
    if _CAT_FIX_ACCOM_RE.search(nm):
        new_cat = "accommodation"
    elif _CAT_FIX_FOOD_RE.search(nm):
        new_cat = "food_culture"
    if not new_cat or new_cat == cat:
        return None
    rec["category"] = new_cat
    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
        "type": "category_correction",
        "field": "category",
        "old_value": cat,
        "new_value": new_cat,
        "reason": "overture_business_name_mislabeled_as_natural_or_heritage_poi",
        "checked_at": now_iso,
    }]
    return f"{cat}->{new_cat}"


def load_osm_cache_lang_hints(state: str) -> dict[str, dict[str, str]]:
    """Load authentic OSM `name:<lang>` tags from local cached Overpass JSON files (0 API calls)."""
    cache_dir = META_INDIA / state / "cache"
    if not cache_dir.is_dir():
        return {}
    hints: dict[str, dict[str, str]] = {}
    for jf in sorted(cache_dir.glob("osm_*.json")):
        if "districts" in jf.name or "boundary" in jf.name or "enclave" in jf.name:
            continue
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for el in data.get("elements") or []:
            tags = el.get("tags") or {}
            if not tags:
                continue
            et = str(el.get("type") or "")
            eid = el.get("id")
            if not et or eid is None:
                continue
            rid = f"osm_{et[0]}{eid}"
            for k, v in tags.items():
                if not k.startswith("name:") or not isinstance(v, str):
                    continue
                lang = k[5:].strip().lower()
                if lang in _ALLOWED_RAW_LANGS and lang != "en":
                    val = unicodedata.normalize("NFC", v.strip())
                    if val and "\ufffd" not in val:
                        hints.setdefault(rid, {})[lang] = val
    return hints


def save_audit_checkpoint(phase: str, payload: dict[str, Any]) -> None:
    ckpt_path = AUDIT_DIR / "checkpoint.json"
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "phase": phase,
        **payload,
    }
    atomic_write_text(ckpt_path, json.dumps(data, indent=2, ensure_ascii=False))


def source_completeness(rec: dict[str, Any]) -> tuple[int, int, int, int]:
    """Deterministic ranking when choosing canonical winner during deduplication."""
    status_rank = {
        "MANUALLY_VERIFIED": 5,
        "CROSS_SOURCE_VERIFIED": 4,
        "GEOGRAPHICALLY_VALIDATED": 3,
        "SCHEMA_VALIDATED": 2,
        "SOURCE_COLLECTED": 1,
        "NEEDS_REVIEW": 0,
    }.get(str(rec.get("verification_status") or ""), 0)
    src_rank = {"wikidata": 5, "geonames": 4, "ourairports": 4, "openstreetmap": 3, "overturemaps": 2}.get(
        str(rec.get("primary_source") or ""), 1
    )
    return (
        status_rank,
        len(set(rec.get("contributing_sources") or [])),
        src_rank,
        int(rec.get("data_quality_score") or 0),
    )


def has_independent_verification(rec: dict[str, Any]) -> bool:
    """Delegate to the single source-of-truth independence check in `multilingual_schema`."""
    return has_independent_corroboration(rec)


def build_national_ref_grid(states: list[str]) -> dict[tuple[int, int], list[tuple[str, str, str, str, str, float, float]]]:
    """Load compact nationwide independent reference index (GeoNames IN + OurAirports + OSM places bulk)."""
    # Tuple: (provider, license, ref_id, norm_name, cat, lat, lon)
    grid: dict[tuple[int, int], list[tuple[str, str, str, str, str, float, float]]] = defaultdict(list)

    # 1. GeoNames IN.zip (CC-BY-4.0) — airports, peaks, lakes, rivers, parks, shrines, monuments, towns
    gn_zip = SHARED_CACHE / "geonames_IN.zip"
    if gn_zip.is_file():
        with zipfile.ZipFile(gn_zip) as z:
            with z.open("IN.txt") as f:
                for line in f:
                    p = line.decode("utf-8", "replace").split("\t")
                    if len(p) < 11:
                        continue
                    fc, fcode = p[6], p[7]
                    if fc not in ("P", "S", "T", "H", "L"):
                        continue
                    try:
                        lat, lon = float(p[4]), float(p[5])
                    except ValueError:
                        continue
                    nm = norm_key(p[1])
                    if len(nm) < 3:
                        continue
                    cat = "locality" if fc == "P" else (
                        "transportation" if fcode in ("AIRP", "AIRF", "HELIP", "RSTN", "BUSTN", "BUSTP") else (
                            "lake_river" if fc == "H" else (
                                "mountain_trek" if fc == "T" else "tourist_attraction"
                            )
                        )
                    )
                    grid[(int(lat / 0.02), int(lon / 0.02))].append(("geonames", "CC-BY-4.0", p[0], nm, cat, lat, lon))

    # 2. OurAirports (Public-Domain) — India only
    oa_csv = SHARED_CACHE / "ourairports_airports.csv"
    if oa_csv.is_file():
        with oa_csv.open("r", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                if r.get("iso_country") != "IN" or r.get("type") == "closed":
                    continue
                if "[duplicate]" in (r.get("name") or "").lower():
                    continue
                try:
                    lat, lon = float(r["latitude_deg"]), float(r["longitude_deg"])
                except (ValueError, KeyError):
                    continue
                nm = norm_key(r.get("name") or "")
                if len(nm) >= 3:
                    grid[(int(lat / 0.02), int(lon / 0.02))].append(("ourairports", "Public-Domain", r["id"], nm, "transportation", lat, lon))

    # 3. All 28 states' OSM places bulk (ODbL-1.0)
    seen_osm: set[str] = set()
    for st in states:
        slug = st.lower().replace(" ", "_")
        p = META_INDIA / st / "verification_sources" / f"osm_{slug}_places_bulk.json"
        if not p.is_file():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        for el in data.get("elements") or []:
            et, eid = el.get("type", "node"), str(el.get("id"))
            key = f"{et[0]}{eid}"
            if key in seen_osm:
                continue
            seen_osm.add(key)
            tags = el.get("tags") or {}
            nm = norm_key(tags.get("name:en") or tags.get("name") or "")
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lon = el.get("lon") or (el.get("center") or {}).get("lon")
            if len(nm) < 3 or lat is None or lon is None:
                continue
            lat_f, lon_f = float(lat), float(lon)
            grid[(int(lat_f / 0.02), int(lon_f / 0.02))].append(("openstreetmap", "ODbL-1.0", key, nm, "locality", lat_f, lon_f))

    # 4. All cached Wikidata bulk P625 dumps (CC0-1.0 — 58,921 Q-IDs across BI/GJ/MP/MH/RJ/UP!)
    seen_wd: set[str] = set()
    for wp in sorted(META_INDIA.glob("*/verification_sources/wikidata_*_bulk_p625.jsonl")):
        with wp.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                qid = str(obj.get("qid") or "")
                if not qid or qid in seen_wd:
                    continue
                m = _WKT_POINT_RE.search(str(obj.get("coord") or ""))
                if not m:
                    continue
                lon_f, lat_f = float(m.group(1)), float(m.group(2))
                tlabel = str(obj.get("type_label") or "").lower()
                mapped_cat = None
                for needle, cval in _WD_TYPE_CAT_MAP:
                    if needle in tlabel:
                        mapped_cat = cval
                        break
                if mapped_cat is None:
                    continue
                nm = norm_key(obj.get("name_en") or obj.get("name_hi") or obj.get("name_mr") or "")
                if len(nm) < 3:
                    continue
                seen_wd.add(qid)
                grid[(int(lat_f / 0.02), int(lon_f / 0.02))].append(("wikidata", "CC0-1.0", qid, nm, mapped_cat, lat_f, lon_f))

    return grid


def write_csv_v3(path: Path, records: list[dict[str, Any]]) -> int:
    cols = [
        "canonical_id", "id", "name", "name_en", "name_hi", "name_mr", "name_gu",
        "country", "state", "shared_states", "district", "division", "category", "subcategory",
        "latitude", "longitude", "elevation_m", "verification_status", "verification_confidence",
        "data_quality_score", "data_license", "ml_training_eligible", "rag_eligible",
        "odbl_sharealike_applies", "official_website", "description", "localized_names_json",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in records:
            le = r.get("legal_eligibility") or {}
            def s(v: Any) -> str:
                txt = "" if v is None else str(v)
                return f"'{txt}" if txt and txt[0] in ("=", "+", "-", "@", "\t", "\r") else txt
            w.writerow([
                s(r.get("canonical_id")), s(r.get("id")), s(r.get("name")), s(r.get("name_en")),
                s(r.get("name_hi")), s(r.get("name_mr")), s(r.get("name_gu")),
                s(r.get("country")), s(r.get("state")),
                s("|".join(r.get("shared_states") or [])),
                s(r.get("district")), s(r.get("division")), s(r.get("category")), s(r.get("subcategory")),
                r.get("latitude"), r.get("longitude"), "" if r.get("elevation_m") is None else r.get("elevation_m"),
                s(r.get("verification_status")), r.get("verification_confidence"),
                r.get("data_quality_score"), s(r.get("data_license")),
                le.get("ml_training_eligible"), le.get("rag_eligible"), le.get("odbl_sharealike_applies"),
                s(r.get("official_website")), s((r.get("description") or "")[:400]),
                json.dumps(r.get("localized_names") or {}, ensure_ascii=False),
            ])
    os.replace(tmp, path)
    return path.stat().st_size


def merge_record_into(winner: dict[str, Any], loser: dict[str, Any]) -> None:
    """Merge loser metadata, aliases, source refs, and shared_states safely into winner."""
    w_states = list(winner.get("shared_states") or [winner["state"]])
    for st in (loser.get("shared_states") or [loser["state"]]):
        if st and st not in w_states:
            w_states.append(st)
    if loser["state"] not in w_states:
        w_states.append(loser["state"])
    winner["shared_states"] = sorted(set(w_states))

    merged_ids = list(winner.get("merged_ids") or [])
    if loser["id"] not in merged_ids and loser["id"] != winner["id"]:
        merged_ids.append(loser["id"])
    for mid in loser.get("merged_ids") or []:
        if mid not in merged_ids and mid != winner["id"]:
            merged_ids.append(mid)
    winner["merged_ids"] = merged_ids

    alts = set(winner.get("alternative_names") or [])
    if loser.get("name") and loser["name"] != winner["name"]:
        alts.add(loser["name"])
    alts.update(loser.get("alternative_names") or [])
    winner["alternative_names"] = sorted(a for a in alts if isinstance(a, str) and a.strip())[:50]

    cs = sorted(set(winner.get("contributing_sources") or []) | set(loser.get("contributing_sources") or []))
    winner["contributing_sources"] = cs

    urls = list(dict.fromkeys((winner.get("source_urls") or []) + (loser.get("source_urls") or [])))
    winner["source_urls"] = urls[:20]

    # Merge license conservatively using single helper (preserves combined permissive licenses & ODbL flag).
    winner["data_license"] = merge_licenses(
        str(winner.get("data_license") or ""),
        str(loser.get("data_license") or ""),
    )

    for fld in ("name_mr", "name_gu", "name_hi", "elevation_m", "official_website", "description"):
        if not winner.get(fld) and loser.get(fld):
            winner[fld] = loser[fld]

    if not winner.get("district") and loser.get("district"):
        # Never attach a district from another state onto a record claiming winner["state"]!
        if winner.get("state") == loser.get("state"):
            winner["district"] = loser["district"]
            winner["division"] = loser.get("division")
            winner["district_boundary_source"] = loser.get("district_boundary_source")
        else:
            # Winner was unmapped on the border while loser is polygon-verified in loser["state"].
            winner["state"] = loser["state"]
            winner["district"] = loser["district"]
            winner["division"] = loser.get("division")
            winner["district_boundary_source"] = loser.get("district_boundary_source")

    # Combine unique source identifiers AND union `overture_datasets` so license flags never vanish!
    wsid = dict(winner.get("source_identifiers") or {})
    lsid = loser.get("source_identifiers") or {}
    for k, v in lsid.items():
        if k == "overture_datasets":
            merged_ds = sorted({str(d) for d in (wsid.get("overture_datasets") or []) + (v or []) if d})
            if merged_ds:
                wsid["overture_datasets"] = merged_ds
        elif v and not wsid.get(k):
            wsid[k] = v
    winner["source_identifiers"] = wsid

    # Combine evidence (dedup by tuple representation, capped at 25)
    ev = list(winner.get("verification_evidence") or [])
    seen_ev = {json.dumps(e, sort_keys=True, ensure_ascii=False) for e in ev if isinstance(e, dict)}
    for e in loser.get("verification_evidence") or []:
        if isinstance(e, dict):
            ek = json.dumps(e, sort_keys=True, ensure_ascii=False)
            if ek not in seen_ev and len(ev) < 25:
                ev.append(e)
                seen_ev.add(ek)
    winner["verification_evidence"] = ev

    # Promote status only if genuinely independently corroborated.
    if has_independent_corroboration(winner) and winner.get("verification_status") == "GEOGRAPHICALLY_VALIDATED":
        winner["verification_status"] = "CROSS_SOURCE_VERIFIED"
        winner["last_verification_timestamp"] = datetime.now(timezone.utc).isoformat()


def check_noise_or_spam(rec: dict[str, Any], state: str) -> tuple[bool, str]:
    nm = (rec.get("name") or "").strip()
    cat = str(rec.get("category") or "")

    if _EXACT_PLACEHOLDER_RE.match(nm) or _GARBAGE_TITLE_RE.search(nm):
        return True, "placeholder_or_dummy_name"

    if _CLOSED_DISUSED_RE.search(nm):
        return True, "permanently_closed_or_disused"

    if _REAL_ESTATE_SPAM_RE.search(nm):
        return True, "non_travel_real_estate_listing"

    if _INSURANCE_AGENT_RE.search(nm):
        return True, "non_travel_insurance_agent"

    if _DENTAL_CLINIC_RE.search(nm) and not (cat == "transportation" and _ROAD_RESCUE_RE.search(nm)):
        return True, "non_travel_clinical_or_pharmacy"

    if _TUITION_COACH_RE.search(nm) and not (cat == "transportation" and _ROAD_RESCUE_RE.search(nm)):
        return True, "non_travel_tuition_or_coaching"

    if _ADVOCATE_PERSONAL_RE.search(nm) and not _ROAD_RESCUE_RE.search(nm):
        return True, "non_travel_personal_advocate"

    if _SUBSTATION_UTIL_RE.search(nm) and not _TRAVEL_RESCUE_RE.search(nm):
        return True, "non_travel_utility_substation"

    if cat in ("accommodation", "heritage_site", "monument", "national_park", "wildlife_sanctuary"):
        if _STUDENT_HOSTEL_RE.search(nm):
            return True, "non_travel_student_or_residential_hostel"

    if cat not in ("tourist_attraction", "transportation", "food_culture"):
        if _STRICT_NON_TRAVEL_RE.search(nm) and not _TRAVEL_RESCUE_RE.search(nm):
            return True, "non_travel_clinical_industrial_or_agent"
        if _MILL_GODOWN_RE.search(nm) and not _TRAVEL_RESCUE_RE.search(nm):
            return True, "non_travel_mill_or_godown"

    # Non-border CJK duplicate/spam pins (preserve Himalayan border features, genuine eateries, & lone decorative 'ツ' smileys)
    if state not in _BORDER_CJK_ALLOW_STATES and _CJK_RE.search(nm):
        if cat == "food_culture" and _LEGIT_CJK_FOOD_RE.search(nm):
            return False, ""
        # Keep genuine Japanese/Chinese businesses with ASCII restaurant/hotel markers
        if cat in ("accommodation", "tourist_attraction") and _LEGIT_CJK_FOOD_RE.search(nm) and re.search(r"[A-Za-z]{4,}", nm):
            return False, ""
        # Otherwise foreign-locale duplicate of Indian landmark/city/state (e.g. 泰姬陵, 風の宮殿, SBI証券)
        if not re.search(r"[\u0900-\u0DFF]", nm):
            return True, "foreign_locale_cjk_dup_or_irrelevant"

    return False, ""


def nationwide_split_labels(records: list[dict[str, Any]]) -> list[str]:
    """Return deterministic leakage-free split label per record (70/15/15)."""
    n = len(records)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    cid_owner: dict[str, int] = {}
    grid: dict[tuple[str, str, int, int], list[tuple[int, float, float]]] = defaultdict(list)

    for idx, r in enumerate(records):
        cid = str(r["canonical_id"])
        if cid in cid_owner:
            union(idx, cid_owner[cid])
        else:
            cid_owner[cid] = idx
        nk = norm_key(r.get("name") or "")
        if len(nk) >= 3:
            lat, lon = float(r["latitude"]), float(r["longitude"])
            cat = str(r.get("category") or "")
            gx, gy = int(round(lat / 0.003)), int(round(lon / 0.003))
            bucket_key = (nk, cat, gx, gy)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for other_idx, olat, olon in grid.get((nk, cat, gx + dx, gy + dy), ()):
                        if abs(lat - olat) <= 0.0028 and abs(lon - olon) <= 0.0028:
                            if haversine_km(lat, lon, olat, olon) <= 0.30:
                                union(idx, other_idx)
            grid[bucket_key].append((idx, lat, lon))

    del cid_owner, grid

    comp_min_cid: dict[int, str] = {}
    for idx, r in enumerate(records):
        root = find(idx)
        cid = str(r["canonical_id"])
        if root not in comp_min_cid or cid < comp_min_cid[root]:
            comp_min_cid[root] = cid

    split_cache: dict[str, str] = {}
    labels: list[str] = []
    for idx in range(n):
        key = comp_min_cid[find(idx)]
        sp = split_cache.get(key)
        if sp is None:
            h = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100
            sp = "train" if h < 70 else ("validation" if h < 85 else "evaluation")
            split_cache[key] = sp
        labels.append(sp)
    return labels


def nationwide_leakage_free_split(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Deterministic nationwide connected-component split (70% train / 15% val / 15% eval).

    Groups by canonical_id AND exact normalized (name, category) within 300 m across ALL 28 states
    so zero duplicate or near-duplicate entities can ever leak across train/validation/evaluation!
    """
    labels = nationwide_split_labels(records)
    splits: dict[str, list[dict[str, Any]]] = {"train": [], "validation": [], "evaluation": []}
    for r, sp in zip(records, labels):
        splits[sp].append(r)
    return splits


def build_knowledge_record(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "canonical_id": r["canonical_id"],
        "id": r["id"],
        "name": r["name"],
        "localized_names": r["localized_names"],
        "localized_names_provenance": r.get("localized_names_provenance") or {},
        "alternative_names": r.get("alternative_names") or [],
        "country": r["country"],
        "state": r["state"],
        "shared_states": r.get("shared_states") or [r["state"]],
        "district": r.get("district"),
        "category": r["category"],
        "subcategory": r.get("subcategory"),
        "coordinates": {"lat": r["latitude"], "lon": r["longitude"]},
        "elevation_m": r.get("elevation_m"),
        "description": r.get("description"),
        "official_website": r.get("official_website"),
        "verification_status": r["verification_status"],
        "verification_confidence": r["verification_confidence"],
        "field_verification": r["field_verification"],
        "field_verification_dates": r.get("field_verification_dates") or {},
        "uncertainty_flags": r["uncertainty_flags"],
        "data_quality_score": r["data_quality_score"],
        "data_license": r["data_license"],
        "legal_eligibility": r["legal_eligibility"],
        "contributing_sources": r.get("contributing_sources") or [],
        "source_urls": r.get("source_urls") or [],
        "schema_version": "3.0.0",
    }


def main() -> int:
    started = time.monotonic()
    now_iso = datetime.now(timezone.utc).isoformat()
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    paths = AIDataPaths.from_root()
    schema_v3 = load_schema(SCHEMA_V3)
    states = sorted(p.name for p in META_INDIA.iterdir() if p.is_dir())
    assert len(states) == 28, f"Expected 28 states, found {len(states)}"

    print("[MasterAudit] Loading nationwide independent reference index...", flush=True)
    nat_ref_grid = build_national_ref_grid(states)
    print(f"[MasterAudit] Loaded {len(nat_ref_grid):,} spatial cells of independent refs.", flush=True)

    # Pass 1: Load all 28 states, apply surgical fixes, noise/PII/Unicode cleanup, independence check, national cross-match
    corrections = Counter()
    all_records: list[dict[str, Any]] = []
    state_quarantined: dict[str, list[dict[str, Any]]] = {}
    state_raw_counts: dict[str, dict[str, int]] = {}
    merge_trail: list[dict[str, Any]] = []
    orig_total_by_state: dict[str, int] = {}
    orig_verified_by_state: dict[str, int] = {}
    state_corrections: dict[str, Counter] = defaultdict(Counter)
    raw_lang_hints_all: dict[str, dict[str, str]] = {}
    save_audit_checkpoint("pass1_start", {"states": len(states)})

    print("[MasterAudit] Pass 1: Auditing, cleaning, fixing & cross-verifying all 28 states...", flush=True)
    for st in states:
        rp = CanonicalRegionPaths.for_region(paths, "India", st)
        raw_counts: dict[str, int] = {}
        for rf in sorted(rp.raw_dir.glob("*_raw.jsonl")):
            with rf.open("r", encoding="utf-8") as fh:
                raw_counts[rf.name.replace("_raw.jsonl", "")] = sum(1 for l in fh if l.strip())
        state_raw_counts[st] = raw_counts

        quarantined: list[dict[str, Any]] = []
        if rp.quarantined_jsonl.is_file():
            with rp.quarantined_jsonl.open("r", encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        quarantined.append(json.loads(line))
        state_quarantined[st] = quarantined

        # Load authentic OSM `name:<lang>` tags from local Overpass JSON cache (ODbL-1.0 only).
        state_osm_hints = load_osm_cache_lang_hints(st)
        raw_lang_hints_all.update(state_osm_hints)
        if state_osm_hints:
            corrections["osm_cache_lang_records_loaded"] += len(state_osm_hints)

        st_orig = st_orig_csv = st_kept = 0
        with rp.master_jsonl.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                st_orig += 1
                if rec.get("verification_status") == "CROSS_SOURCE_VERIFIED":
                    st_orig_csv += 1
                rid = str(rec.get("id") or "")

                # 1a. Empirically confirmed elevation-unit, coordinate, category, district & state fixes
                if rid in CONFIRMED_FIXES:
                    fix = CONFIRMED_FIXES[rid]
                    for fld in ("latitude", "longitude", "elevation_m", "district", "division", "state", "category"):
                        if fld in fix:
                            rec[fld] = fix[fld]
                    if "district" in fix:
                        rec["district_boundary_source"] = "master_audit_consensus_override"
                    if fix.get("clear_conflicts"):
                        rec["conflicts"] = []
                        corrections["conflicts_resolved"] += 1
                        state_corrections[st]["conflicts_resolved"] += 1
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "master_audit_fix",
                        "reason": fix["reason"],
                        "details": fix["details"],
                        "checked_at": now_iso,
                    }]
                    if "elevation_m" in fix and rid == "wd_Q28173156":
                        corrections["elevation_unit_fixed"] += 1
                        state_corrections[st]["elevation_unit_fixed"] += 1
                    elif "category" in fix:
                        corrections["category_corrected"] += 1
                        state_corrections[st]["category_corrected"] += 1
                    elif "latitude" in fix:
                        corrections["coordinates_fixed_master"] += 1
                        state_corrections[st]["coordinates_fixed_master"] += 1
                    elif "district" in fix:
                        corrections["district_fixed_master"] += 1
                        state_corrections[st]["district_fixed_master"] += 1

                # 1a-ii. Clear confirmed mismatched foreign Wikidata Q-IDs on distinct places
                if rid in CLEAR_MISMATCHED_QID_RECORDS:
                    sids_fix = dict(rec.get("source_identifiers") or {})
                    old_qid = sids_fix.pop("wikidata_qid", None)
                    if old_qid:
                        rec["source_identifiers"] = sids_fix
                        rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                            "type": "source_id_correction",
                            "field": "source_identifiers.wikidata_qid",
                            "old_value": old_qid,
                            "new_value": None,
                            "reason": CLEAR_MISMATCHED_QID_RECORDS[rid],
                            "checked_at": now_iso,
                        }]
                        corrections["mismatched_qid_cleared"] += 1
                        state_corrections[st]["mismatched_qid_cleared"] += 1

                # 1a-iii. Clear malformed official_website URLs (never drop legitimate entity!)
                web = rec.get("official_website")
                if web is not None and (not isinstance(web, str) or not _VALID_URL_RE.match(web.strip())):
                    rec["official_website"] = None
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "url_syntax_cleanup",
                        "field": "official_website",
                        "old_value": str(web)[:120],
                        "new_value": None,
                        "reason": "malformed_url_cleared",
                        "checked_at": now_iso,
                    }]
                    corrections["malformed_website_cleared"] += 1
                    state_corrections[st]["malformed_website_cleared"] += 1

                # 1b. Clean ASCII control chars & GBK apostrophe mojibake; strip lone \uFFFD in description
                for tfld in ("name", "name_en", "description"):
                    val = rec.get(tfld)
                    if isinstance(val, str):
                        cleaned = _CTRL_RE.sub("", val).replace("\u921e", "\u2019")
                        if tfld == "description" and "\ufffd" in cleaned:
                            cleaned = cleaned.replace("\ufffd", "")
                        if cleaned != val:
                            rec[tfld] = cleaned.strip()
                            corrections["unicode_cleaned"] += 1
                            state_corrections[st]["unicode_cleaned"] += 1

                if "\ufffd" in (rec.get("name") or ""):
                    cleaned_nm = (rec.get("name") or "").replace("\ufffd", "").strip()
                    if len(cleaned_nm) >= 3 and re.search(r"[A-Za-z0-9\u0900-\u0DFF]", cleaned_nm):
                        rec["name"] = cleaned_nm
                        if rec.get("name_en") and "\ufffd" in rec["name_en"]:
                            rec["name_en"] = cleaned_nm
                        corrections["unicode_replacement_char_cleaned"] += 1
                        state_corrections[st]["unicode_replacement_char_cleaned"] += 1
                    else:
                        quarantined.append({"reason": "corrupted_unicode_name", "id": rid, "name": rec.get("name"), "stage": "master_audit"})
                        corrections["quarantined_unicode_corrupt"] += 1
                        state_corrections[st]["quarantined_unicode_corrupt"] += 1
                        continue

                # 1c. Wrong-script fixes on name_mr / name_gu / name_hi
                alts = list(rec.get("alternative_names") or [])
                for fld, script_re in (("name_mr", _DEVANAGARI_RE), ("name_gu", _GUJARATI_RE), ("name_hi", _DEVANAGARI_RE)):
                    fv = rec.get(fld)
                    if isinstance(fv, str) and fv.strip() and not script_re.search(fv):
                        if fv.strip() not in alts:
                            alts.append(fv.strip())
                        rec[fld] = None
                        rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                            "type": "multilingual_label_correction",
                            "field": fld,
                            "reason": "wrong_script_moved_to_alternative_names",
                            "moved_value": fv.strip()[:120],
                            "checked_at": now_iso,
                        }]
                        corrections["wrong_script_fixed"] += 1
                        state_corrections[st]["wrong_script_fixed"] += 1
                rec["alternative_names"] = alts

                # 1d. Noise / placeholder / student hostel / industrial / foreign-CJK spam quarantine
                is_noise, nreason = check_noise_or_spam(rec, st)
                if is_noise:
                    quarantined.append({"reason": nreason, "id": rid, "name": rec.get("name"), "category": rec.get("category"), "stage": "master_audit"})
                    corrections[f"quarantined_{nreason}"] += 1
                    state_corrections[st][f"quarantined_{nreason}"] += 1
                    continue

                # 1d-ii. Reclassify unambiguous Overture lodging/dining mislabeled as natural/heritage POIs
                cat_fix = fix_obvious_category_mismatch(rec, now_iso)
                if cat_fix:
                    corrections["category_corrected"] += 1
                    state_corrections[st]["category_corrected"] += 1

                # 1e. Privacy / PII double-check & evidence redaction
                if rec.get("verification_evidence"):
                    for ev in rec["verification_evidence"]:
                        if isinstance(ev, dict):
                            for k, v in list(ev.items()):
                                if isinstance(v, str) and k not in ("ref_id", "url", "checked_at", "type", "source", "provider", "license"):
                                    cv, did = redact_pii_text(v)
                                    if did:
                                        ev[k] = cv
                                        corrections["evidence_pii_redacted"] += 1
                ok_priv, pfindings = scan_and_filter_privacy(rec)
                if not ok_priv:
                    quarantined.append({"reason": "privacy_violation_master_audit", "id": rid, "details": pfindings, "stage": "master_audit"})
                    corrections["quarantined_privacy"] += 1
                    state_corrections[st]["quarantined_privacy"] += 1
                    continue

                # 1f. Source-independence audit on CROSS_SOURCE_VERIFIED records
                if rec.get("verification_status") == "CROSS_SOURCE_VERIFIED" and not has_independent_verification(rec):
                    rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED" if rec.get("district") else "SCHEMA_VALIDATED"
                    rec["last_verification_timestamp"] = None
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "independence_downgrade",
                        "reason": "insufficient_independent_provider_evidence",
                        "checked_at": now_iso,
                    }]
                    corrections["downgraded_non_independent"] += 1
                    state_corrections[st]["downgraded_non_independent"] += 1

                # 1g. Nationwide cross-source corroboration pass for unverified records (strict independence!)
                if rec.get("verification_status") in ("GEOGRAPHICALLY_VALIDATED", "SCHEMA_VALIDATED"):
                    nm_k = norm_key(rec.get("name") or "")
                    if len(nm_k) >= 4 and nm_k not in _GENERIC_SINGLE_NAMES:
                        lat_f, lon_f = float(rec["latitude"]), float(rec["longitude"])
                        cat = str(rec.get("category") or "tourist_attraction")
                        compat = _VERIFY_COMPAT.get(cat, {cat})
                        self_src = str(rec.get("primary_source") or "")
                        self_srcs = set(rec.get("contributing_sources") or [])
                        gx, gy = int(lat_f / 0.02), int(lon_f / 0.02)
                        max_r = 2.0 if cat in ("lake_river", "mountain_trek", "hill_station", "national_park", "wildlife_sanctuary") else 0.45
                        best_match = None
                        best_d = 999.0
                        for dx in (-1, 0, 1):
                            for dy in (-1, 0, 1):
                                for prov, lic, ref_id, rnm, rcat, rlat, rlon in nat_ref_grid.get((gx + dx, gy + dy), ()):
                                    if prov == self_src or prov in self_srcs:
                                        continue
                                    if rcat not in compat:
                                        continue
                                    d_km = haversine_km(lat_f, lon_f, rlat, rlon)
                                    if d_km > max_r or d_km >= best_d:
                                        continue
                                    if is_safe_name_match(nm_k, rnm, 0.85):
                                        best_d = d_km
                                        best_match = (prov, lic, ref_id, rnm, d_km)
                        if best_match:
                            prov, lic, ref_id, rnm, d_km = best_match
                            rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
                            rec["last_verification_timestamp"] = now_iso
                            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                                "type": "cross_source_match",
                                "provider": prov,
                                "license": lic,
                                "ref_id": ref_id,
                                "distance_km": round(d_km, 3),
                                "method": "nationwide_independent_bulk_ref",
                                "checked_at": now_iso,
                            }]
                            corrections["newly_verified_nationwide"] += 1
                            state_corrections[st]["newly_verified_nationwide"] += 1

                rec.setdefault("shared_states", [rec.get("state") or st])
                if not rec.get("state"):
                    rec["state"] = st
                all_records.append(rec)
                st_kept += 1

        orig_total_by_state[st] = st_orig
        orig_verified_by_state[st] = st_orig_csv
        print(f"  P1 {st:18s} | orig={st_orig:6d} -> kept_pre_dedup={st_kept:6d}", flush=True)

    # Free the large nationwide reference index immediately after Pass 1 to minimize RAM pressure.
    del nat_ref_grid
    gc.collect()

    # Pass 2: Nationwide Deduplication across ALL 28 states (reversible audit trail!)
    save_audit_checkpoint("pass1_done", {"pre_dedup_records": len(all_records), "corrections": dict(corrections)})
    print(f"\n[MasterAudit] Pass 2: Nationwide deduplication across {len(all_records):,} records...", flush=True)
    dropped: set[int] = set()

    # 2a. Exact duplicate `id` across states
    by_id: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(all_records):
        by_id[str(r["id"])].append(i)
    for rid, idxs in by_id.items():
        if len(idxs) > 1:
            idxs_sorted = sorted(idxs, key=lambda idx: (source_completeness(all_records[idx]), -idx), reverse=True)
            win = idxs_sorted[0]
            for lose in idxs_sorted[1:]:
                if lose in dropped:
                    continue
                loser_snap = dict(all_records[lose])
                merge_record_into(all_records[win], all_records[lose])
                dropped.add(lose)
                merge_trail.append({
                    "reason": "exact_duplicate_id_nationwide",
                    "winner_id": all_records[win]["id"],
                    "winner_state": all_records[win]["state"],
                    "loser_id": all_records[lose]["id"],
                    "loser_state": all_records[lose]["state"],
                    "name": all_records[win]["name"],
                    "loser_snapshot": loser_snap,
                })
                corrections["merged_exact_dup_id"] += 1

    # 2b. Confirmed duplicate source IDs (ONLY when distance <= 2.5 km & compatible category & not generic operator!)
    by_sid: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(all_records):
        if i in dropped:
            continue
        sids = r.get("source_identifiers") or {}
        for skey in ("wikidata_qid", "geonames_id", "overture_id", "ourairports_id"):
            sv = sids.get(skey)
            if sv:
                by_sid[f"{skey}:{sv}"].append(i)
        if sids.get("osm_type") and sids.get("osm_id"):
            by_sid[f"osm:{sids['osm_type'][0]}{sids['osm_id']}"].append(i)

    shared_or_mismatch_ids: set[str] = set()
    for sk, idxs in by_sid.items():
        if len(idxs) < 2:
            continue
        if len(idxs) > 4:
            # >4 indicates operator/brand Q-ID (e.g. PMPML/MSRTC/Zostel/Rani Laxmi Bai) tagged across distinct places!
            if sk.startswith("wikidata_qid:"):
                for idx in idxs:
                    shared_or_mismatch_ids.add(str(all_records[idx]["id"]))
            continue
        alive = [idx for idx in idxs if idx not in dropped]
        alive.sort(key=lambda idx: (source_completeness(all_records[idx]), -idx), reverse=True)
        qid_tok = sk.split(":", 1)[1] if sk.startswith("wikidata_qid:") else ""
        for p_pos in range(len(alive)):
            win = alive[p_pos]
            if win in dropped:
                continue
            wr = all_records[win]
            wnk = norm_key(wr.get("name") or "")
            wcat = str(wr.get("category") or "")
            for q_pos in range(p_pos + 1, len(alive)):
                lose = alive[q_pos]
                if lose in dropped:
                    continue
                lr = all_records[lose]
                lnk = norm_key(lr.get("name") or "")
                lcat = str(lr.get("category") or "")
                if lcat not in _VERIFY_COMPAT.get(wcat, {wcat}):
                    if sk.startswith("wikidata_qid:"):
                        shared_or_mismatch_ids.add(str(wr["id"]))
                        shared_or_mismatch_ids.add(str(lr["id"]))
                    continue
                d_km = haversine_km(float(wr["latitude"]), float(wr["longitude"]), float(lr["latitude"]), float(lr["longitude"]))
                # Allow wider distance (up to 10 km) for natural waterfalls/parks/peaks sharing exact QID and name
                limit_km = 10.0 if (wcat in ("waterfall", "national_park", "wildlife_sanctuary", "lake_river", "mountain_trek") and (wnk == lnk or token_jaccard(wnk, lnk) >= 0.7)) else 2.5
                is_confirmed_qid = qid_tok in CONFIRMED_SAME_QID_MERGES and d_km <= 0.5
                if is_confirmed_qid or (d_km <= limit_km and (wnk == lnk or token_jaccard(wnk, lnk) >= 0.75)):
                    loser_snap = dict(lr)
                    merge_record_into(wr, lr)
                    dropped.add(lose)
                    merge_trail.append({
                        "reason": f"confirmed_duplicate_source_id:{sk}",
                        "distance_km": round(d_km, 3),
                        "winner_id": wr["id"],
                        "winner_state": wr["state"],
                        "loser_id": lr["id"],
                        "loser_state": lr["state"],
                        "name": wr["name"],
                        "loser_snapshot": loser_snap,
                    })
                    corrections["merged_dup_source_id"] += 1
                elif sk.startswith("wikidata_qid:") and d_km > 2.5:
                    shared_or_mismatch_ids.add(str(wr["id"]))
                    shared_or_mismatch_ids.add(str(lr["id"]))

    # 2c. Precompute normalized names once (O(N)), then run exact-name intra/cross-state dedup in O(N)
    #     and fuzzy cross-state border dedup only on cells spanning >= 2 states!
    norm_names: list[str] = [norm_key(r.get("name") or "") for r in all_records]
    exact_grid: dict[tuple[str, str, int, int], list[int]] = defaultdict(list)
    cell_states: dict[tuple[str, int, int], set[str]] = defaultdict(set)
    spatial_grid_all: dict[tuple[str, int, int], list[int]] = defaultdict(list)
    for i, r in enumerate(all_records):
        if i in dropped:
            continue
        nk = norm_names[i]
        if len(nk) < 4 or nk in _GENERIC_SINGLE_NAMES:
            continue
        cat = str(r["category"])
        gx, gy = int(float(r["latitude"]) / 0.005), int(float(r["longitude"]) / 0.005)
        exact_grid[(cat, nk, gx, gy)].append(i)
        cell_states[(cat, gx, gy)].add(r["state"])
        spatial_grid_all[(cat, gx, gy)].append(i)

    def _try_merge_pair(idx_a: int, idx_b: int, allow_fuzzy_cross_state: bool) -> bool:
        if idx_a in dropped or idx_b in dropped or idx_a == idx_b:
            return False
        if source_completeness(all_records[idx_b]) > source_completeness(all_records[idx_a]):
            win, lose = idx_b, idx_a
        else:
            win, lose = idx_a, idx_b
        wr, lr = all_records[win], all_records[lose]
        wnk, lnk = norm_names[win], norm_names[lose]
        same_state = wr["state"] == lr["state"]
        same_source = wr.get("primary_source") == lr.get("primary_source")
        d_km = haversine_km(float(wr["latitude"]), float(wr["longitude"]), float(lr["latitude"]), float(lr["longitude"]))

        if not same_state:
            if d_km > 0.35:
                return False
            if wnk != lnk and not (allow_fuzzy_cross_state and is_safe_name_match(wnk, lnk, 0.85)):
                return False
            reason_tag = "cross_state_border_dup"
        elif not same_source:
            if d_km > 0.06 or wnk != lnk:
                return False
            reason_tag = "intra_state_cross_source_exact_dup"
        else:
            if wnk in _CHAIN_BRAND_EXACT or wnk != lnk:
                return False
            if d_km <= 0.05:
                reason_tag = "intra_state_same_source_exact_dup_50m"
            elif wr.get("primary_source") == "overturemaps" and d_km <= 1.0:
                waddr = extract_address_key(wr.get("description") or "")
                laddr = extract_address_key(lr.get("description") or "")
                if not waddr or waddr != laddr:
                    return False
                reason_tag = "intra_state_overture_same_address_dup"
            else:
                return False

        loser_snap = dict(lr)
        merge_record_into(wr, lr)
        dropped.add(lose)
        merge_trail.append({
            "reason": reason_tag,
            "distance_km": round(d_km, 3),
            "winner_id": wr["id"],
            "winner_state": wr["state"],
            "loser_id": lr["id"],
            "loser_state": lr["state"],
            "name": wr["name"],
            "loser_snapshot": loser_snap,
        })
        corrections["merged_spatial_dup"] += 1
        return True

    _NEIGHBOR_OFFSETS = ((0, 0), (1, 0), (0, 1), (1, 1), (1, -1))
    # 2c-i. Exact normalized-name matching across cell & 4 forward neighbor cells (O(N), ultra fast!)
    for (cat, nk, gx, gy), idxs in exact_grid.items():
        alive = sorted((i for i in idxs if i not in dropped), key=lambda idx: (source_completeness(all_records[idx]), -idx), reverse=True)
        for ox, oy in _NEIGHBOR_OFFSETS:
            if ox == 0 and oy == 0:
                cands = alive
                same_cell = True
            else:
                cands_raw = exact_grid.get((cat, nk, gx + ox, gy + oy))
                if not cands_raw:
                    continue
                cands = [i for i in cands_raw if i not in dropped]
                same_cell = False
            for p_pos in range(len(alive)):
                ia = alive[p_pos]
                if ia in dropped:
                    continue
                start_q = p_pos + 1 if same_cell else 0
                for q_pos in range(start_q, len(cands)):
                    ib = cands[q_pos]
                    if _try_merge_pair(ia, ib, allow_fuzzy_cross_state=False) and ia in dropped:
                        break

    # 2c-ii. Fuzzy cross-state border matching ONLY on cells touching >= 2 states!
    for (cat, gx, gy), idxs in spatial_grid_all.items():
        st_here = cell_states[(cat, gx, gy)]
        for ox, oy in _NEIGHBOR_OFFSETS:
            st_other = cell_states.get((cat, gx + ox, gy + oy))
            if not st_other:
                continue
            if len(st_here) < 2 and st_here == st_other:
                continue
            alive = [i for i in idxs if i not in dropped]
            cands = alive if (ox == 0 and oy == 0) else [i for i in spatial_grid_all[(cat, gx + ox, gy + oy)] if i not in dropped]
            for p_pos in range(len(alive)):
                ia = alive[p_pos]
                if ia in dropped:
                    continue
                st_a = all_records[ia]["state"]
                start_q = p_pos + 1 if (ox == 0 and oy == 0) else 0
                for q_pos in range(start_q, len(cands)):
                    ib = cands[q_pos]
                    if ib in dropped or all_records[ib]["state"] == st_a:
                        continue
                    if _try_merge_pair(ia, ib, allow_fuzzy_cross_state=True) and ia in dropped:
                        break

    # 2d. Second targeted pass for Overture same-name + identical-Address duplicates spread 0.5-1.0 km
    #     across adjacent 0.005-deg grid cells (e.g. Goa restaurant '1961' x3!).
    addr_buckets: dict[tuple[str, str, str, str], list[int]] = defaultdict(list)
    for i, r in enumerate(all_records):
        if i in dropped or r.get("primary_source") != "overturemaps":
            continue
        nk = norm_key(r.get("name") or "")
        if len(nk) < 4 or nk in _GENERIC_SINGLE_NAMES or nk in _CHAIN_BRAND_EXACT:
            continue
        akey = extract_address_key(r.get("description") or "")
        if akey:
            addr_buckets[(r["state"], str(r["category"]), nk, akey)].append(i)
    for _, idxs in addr_buckets.items():
        if len(idxs) < 2:
            continue
        alive = sorted((i for i in idxs if i not in dropped), key=lambda idx: (source_completeness(all_records[idx]), -idx), reverse=True)
        for p_pos in range(len(alive)):
            win = alive[p_pos]
            if win in dropped:
                continue
            wr = all_records[win]
            wlat, wlon = float(wr["latitude"]), float(wr["longitude"])
            for q_pos in range(p_pos + 1, len(alive)):
                lose = alive[q_pos]
                if lose in dropped:
                    continue
                lr = all_records[lose]
                d_km = haversine_km(wlat, wlon, float(lr["latitude"]), float(lr["longitude"]))
                if d_km <= 1.0:
                    loser_snap = dict(lr)
                    merge_record_into(wr, lr)
                    dropped.add(lose)
                    merge_trail.append({
                        "reason": "intra_state_overture_same_address_dup_cross_cell",
                        "distance_km": round(d_km, 3),
                        "winner_id": wr["id"],
                        "winner_state": wr["state"],
                        "loser_id": lr["id"],
                        "loser_state": lr["state"],
                        "name": wr["name"],
                        "loser_snapshot": loser_snap,
                    })
                    corrections["merged_same_address_dup"] += 1

    # Persist reversible duplicate merge trail and release Pass 2 indices immediately.
    trail_path = AUDIT_DIR / "duplicate_merge_audit_trail.jsonl"
    atomic_write_jsonl(trail_path, merge_trail)
    merged_count = len(dropped)
    pre_dedup_count = len(all_records)
    survivors = [all_records[i] for i in range(pre_dedup_count) if i not in dropped]
    all_records.clear()
    del all_records, dropped, merge_trail, by_id, by_sid, exact_grid, cell_states, spatial_grid_all, addr_buckets, norm_names
    gc.collect()
    save_audit_checkpoint("pass2_done", {"survivors": len(survivors), "merged": merged_count})
    print(f"[MasterAudit] Dedup complete: {pre_dedup_count:,} -> {len(survivors):,} unique nationwide (merged={merged_count:,})", flush=True)

    # Pass 3: v3.0.0 enrichment (stable unique canonical_id, localized_names, legal_eligibility, field_verification)
    print("[MasterAudit] Pass 3: Enriching records to v3.0.0 schema...", flush=True)
    seen_cids: set[str] = set()
    schema_v3_errors = 0
    for r in survivors:
        cid = compute_canonical_id(r, norm_key(r.get("name") or ""))
        if cid in seen_cids:
            # Disambiguate rare collision (e.g. operator QID on two distinct bus stops) using unique `id`
            cid = f"{cid}_{hashlib.sha256(str(r['id']).encode('utf-8')).hexdigest()[:8]}"
            corrections["canonical_id_disambiguated"] += 1
        seen_cids.add(cid)
        r["canonical_id"] = cid

        # Only attach ODbL OSM cache name:<lang> tags to records that already carry OSM/ODbL provenance.
        osm_hints = None
        if r.get("primary_source") == "openstreetmap" or "openstreetmap" in (r.get("contributing_sources") or []):
            osm_hints = raw_lang_hints_all.get(str(r.get("id") or ""))
            if not osm_hints:
                osm_id = (r.get("source_identifiers") or {}).get("osm_id")
                osm_t = (r.get("source_identifiers") or {}).get("osm_type")
                if osm_id and osm_t:
                    osm_hints = raw_lang_hints_all.get(f"osm_{str(osm_t)[0]}{osm_id}")
        loc, prov = build_localized_names(r, osm_hints)
        if osm_hints:
            added_osm_langs = sum(1 for k, v in prov.items() if v.get("method") == "raw_osm_cache_name_tag")
            if added_osm_langs:
                corrections["osm_cache_lang_tags_added"] += added_osm_langs
        r["localized_names"] = loc
        r["localized_names_provenance"] = prov
        r["legal_eligibility"] = compute_legal_eligibility(r)
        fv, uflags, conf = compute_field_verification_and_uncertainty(r)
        if str(r["id"]) in _PRE2000_OR_BORDER_FLAGS:
            uflags.append(_PRE2000_OR_BORDER_FLAGS[str(r["id"])])
            corrections["flagged_border_or_historical"] += 1
        if str(r["id"]) in shared_or_mismatch_ids:
            uflags.append("shared_or_mislabeled_wikidata_qid")
            corrections["flagged_shared_or_mislabeled_qid"] += 1
        r["field_verification"] = fv
        r["field_verification_dates"] = {
            "audit_run_at": now_iso,
            "coordinates": r.get("last_verification_timestamp") or r.get("collection_timestamp"),
            "district": now_iso if r.get("district") else None,
            "category": now_iso,
        }
        r["uncertainty_flags"] = sorted(set(uflags))
        r["verification_confidence"] = conf
        r["data_quality_score"] = score_regional_quality(r)
        r["schema_version"] = "3.0.0"

        # Validate EVERY SINGLE RECORD against v3.0.0 JSON Schema!
        errs = validate_record(r, schema_v3)
        if errs:
            schema_v3_errors += 1
            if schema_v3_errors <= 10:
                print(f"  [SCHEMA_V3_ERR] {r['state']} {r['id']}: {errs[:3]}", flush=True)

    del raw_lang_hints_all, seen_cids
    gc.collect()
    print(f"[MasterAudit] v3.0.0 schema validation errors: {schema_v3_errors} ({time.monotonic() - started:.1f}s elapsed)", flush=True)
    save_audit_checkpoint("pass3_done", {"survivors": len(survivors), "schema_v3_errors": schema_v3_errors})

    # Pass 4: Nationwide entity-grouped leakage-free split (train/validation/evaluation) — streamed to disk!
    print("[MasterAudit] Pass 4: Rebuilding nationwide leakage-free splits...", flush=True)
    labels = nationwide_split_labels(survivors)
    split_counts: Counter[str] = Counter(labels)

    # Stream permissive non-ODbL verified exports in a single pass (zero extra giant lists in RAM!)
    permissive_export_dir = paths.verified / "India" / "_exports"
    permissive_export_dir.mkdir(parents=True, exist_ok=True)
    perm_final = permissive_export_dir / "permissive_non_odbl.jsonl"
    perm_tmp = perm_final.with_name(f".{perm_final.name}.tmp")

    ml_perm_root = paths.root
    ml_tmps: dict[str, tuple[Path, Path]] = {}
    for sp_name, folder in (("train", "Training"), ("validation", "Validation"), ("evaluation", "Evaluation")):
        out_dir = ml_perm_root / folder / "India" / "_ml_permissive"
        out_dir.mkdir(parents=True, exist_ok=True)
        fp = out_dir / f"{sp_name}.jsonl"
        ml_tmps[sp_name] = (fp.with_name(f".{fp.name}.tmp"), fp)

    permissive_count = 0
    with (
        perm_tmp.open("w", encoding="utf-8") as f_perm,
        ml_tmps["train"][0].open("w", encoding="utf-8") as f_tr,
        ml_tmps["validation"][0].open("w", encoding="utf-8") as f_va,
        ml_tmps["evaluation"][0].open("w", encoding="utf-8") as f_ev,
    ):
        sp_fhs = {"train": f_tr, "validation": f_va, "evaluation": f_ev}
        for r, sp in zip(survivors, labels):
            if r["legal_eligibility"]["ml_training_eligible"]:
                line = json.dumps(r, ensure_ascii=False) + "\n"
                f_perm.write(line)
                sp_fhs[sp].write(line)
                permissive_count += 1
    os.replace(perm_tmp, perm_final)
    for tmp_p, fin_p in ml_tmps.values():
        os.replace(tmp_p, fin_p)
    print(f"[MasterAudit] Pass 4 done: splits={dict(split_counts)} | permissive_ml={permissive_count:,} ({time.monotonic() - started:.1f}s elapsed)", flush=True)
    save_audit_checkpoint("pass4_done", {"splits": dict(split_counts), "permissive_ml": permissive_count})

    # Pass 5: Write all 28 state canonical datasets, CSV, by_district, verified, knowledge, splits, quarantine, manifests
    print("[MasterAudit] Pass 5: Writing 28 finalized v3.0.0 state datasets & SHA-256 manifests...", flush=True)
    by_state: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for r, sp in zip(survivors, labels):
        by_state[r["state"]].append((sp, r))
    del survivors, labels
    gc.collect()

    master_files_meta: dict[str, Any] = {}
    for st in states:
        rp = CanonicalRegionPaths.for_region(paths, "India", st)
        rp.ensure_dirs()
        cfg = json.loads((AI_ROOT / "Config" / "regions" / f"{st.lower().replace(' ', '_')}.json").read_text(encoding="utf-8"))
        official_dists = [d["name"] for d in cfg["districts"]]
        st_pairs = sorted(by_state.pop(st, []), key=lambda x: x[1]["canonical_id"])
        st_rows = [p[1] for p in st_pairs]
        st_verified = [r for _, r in st_pairs if r["verification_status"] in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")]
        st_quar = state_quarantined.pop(st, [])

        atomic_write_jsonl(rp.master_jsonl, st_rows)
        write_csv_v3(rp.master_csv, st_rows)
        atomic_write_jsonl(rp.verified_jsonl, st_verified)
        del st_verified
        atomic_write_jsonl(rp.quarantined_jsonl, st_quar)

        # Stream knowledge.jsonl & split files directly without keeping duplicate lists in RAM.
        k_tmp = rp.knowledge_jsonl.with_name(f".{rp.knowledge_jsonl.name}.tmp")
        tr_tmp = rp.train_jsonl.with_name(f".{rp.train_jsonl.name}.tmp")
        va_tmp = rp.validation_jsonl.with_name(f".{rp.validation_jsonl.name}.tmp")
        ev_tmp = rp.evaluation_jsonl.with_name(f".{rp.evaluation_jsonl.name}.tmp")
        st_sp_cnt: Counter[str] = Counter()
        with (
            k_tmp.open("w", encoding="utf-8") as fk,
            tr_tmp.open("w", encoding="utf-8") as ft,
            va_tmp.open("w", encoding="utf-8") as fv,
            ev_tmp.open("w", encoding="utf-8") as fe,
        ):
            fh_map = {"train": ft, "validation": fv, "evaluation": fe}
            for sp, r in st_pairs:
                fk.write(json.dumps(build_knowledge_record(r), ensure_ascii=False) + "\n")
                fh_map[sp].write(json.dumps(r, ensure_ascii=False) + "\n")
                st_sp_cnt[sp] += 1
        os.replace(k_tmp, rp.knowledge_jsonl)
        os.replace(tr_tmp, rp.train_jsonl)
        os.replace(va_tmp, rp.validation_jsonl)
        os.replace(ev_tmp, rp.evaluation_jsonl)

        # Clean & rebuild by_district files atomically (no stale district files!)
        if rp.by_district_dir.is_dir():
            for old_f in rp.by_district_dir.glob("*.jsonl"):
                old_f.unlink()
        dist_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in st_rows:
            d = r.get("district") or "UNMAPPED"
            dslug = re.sub(r"[^a-z0-9]+", "_", d.lower()).strip("_") or "unmapped"
            dist_groups[dslug].append(r)
        for dslug, drows in dist_groups.items():
            atomic_write_jsonl(rp.by_district_dir / f"{dslug}.jsonl", drows)

        # Build updated audit_report.json & dataset_manifest.json
        st_cats = Counter(r["category"] for r in st_rows)
        st_lics = Counter(r["data_license"] for r in st_rows)
        st_status = Counter(r["verification_status"] for r in st_rows)
        st_dists = Counter((r.get("district") or "UNMAPPED") for r in st_rows)
        missing_dists = [d for d in official_dists if st_dists.get(d, 0) == 0]
        csv_n = st_status.get("CROSS_SOURCE_VERIFIED", 0) + st_status.get("MANUALLY_VERIFIED", 0)
        prev_audit = json.loads(rp.audit_report_json.read_text(encoding="utf-8")) if rp.audit_report_json.is_file() else {}
        boundary_sources = (prev_audit.get("district_coverage") or {}).get("boundary_sources", {})

        audit = {
            "generated_at": now_iso,
            "dataset_version": "3.0.0",
            "schema_version": "3.0.0",
            "region": f"{st}, India",
            "source_raw_counts": state_raw_counts[st],
            "totals": {
                "raw_total": sum(state_raw_counts[st].values()),
                "original_before_master_audit": orig_total_by_state[st],
                "unique_travel_entities": len(st_rows),
                "geographically_validated": st_status.get("GEOGRAPHICALLY_VALIDATED", 0),
                "cross_source_verified": st_status.get("CROSS_SOURCE_VERIFIED", 0),
                "manually_verified": st_status.get("MANUALLY_VERIFIED", 0),
                "schema_validated_only": st_status.get("SCHEMA_VALIDATED", 0),
                "needs_review": st_status.get("NEEDS_REVIEW", 0),
                "quarantined_total": len(st_quar),
                "records_with_conflicts": sum(1 for r in st_rows if r.get("conflicts")),
                "verification_pct": round(100.0 * csv_n / max(1, len(st_rows)), 2),
                "orig_verification_pct": round(100.0 * orig_verified_by_state[st] / max(1, orig_total_by_state[st]), 2),
                "ml_training_eligible": sum(1 for r in st_rows if r["legal_eligibility"]["ml_training_eligible"]),
                "rag_eligible": sum(1 for r in st_rows if r["legal_eligibility"]["rag_eligible"]),
            },
            "district_coverage": {
                "total_official_districts": len(official_dists),
                "covered_count": len(official_dists) - len(missing_dists),
                "missing_districts": missing_dists,
                "unmapped_count": st_dists.get("UNMAPPED", 0),
                "boundary_sources": boundary_sources,
                "by_district": dict(sorted(st_dists.items())),
            },
            "by_category": dict(st_cats.most_common()),
            "license_distribution": dict(st_lics.most_common()),
            "splits": {"train": st_sp_cnt["train"], "validation": st_sp_cnt["validation"], "evaluation": st_sp_cnt["evaluation"]},
            "master_audit_corrections": dict(sorted(state_corrections[st].items())),
        }
        atomic_write_text(rp.audit_report_json, json.dumps(audit, indent=2, ensure_ascii=False))

        tracked = [
            *[rp.raw_file(s) for s in sorted(state_raw_counts[st])],
            rp.master_jsonl, rp.master_csv, rp.verified_jsonl, rp.knowledge_jsonl,
            rp.train_jsonl, rp.validation_jsonl, rp.evaluation_jsonl, rp.quarantined_jsonl,
            rp.audit_report_json,
        ]
        man = update_dataset_manifest(rp, "3.0.0", tracked, audit["totals"])
        master_files_meta[st] = {"version": "3.0.0", "entities": len(st_rows), "manifest_sha256": sha256_file(rp.manifest_json)}
        print(f"  Wrote {st:18s} | n={len(st_rows):6d} | csv={csv_n:5d} ({audit['totals']['verification_pct']:5.2f}%) | ml_ok={audit['totals']['ml_training_eligible']:6d}", flush=True)
        del st_pairs, st_rows, st_quar, dist_groups

    final_total = sum(m["entities"] for m in master_files_meta.values())
    summary = {
        "generated_at": now_iso,
        "duration_sec": round(time.monotonic() - started, 2),
        "dataset_version": "3.0.0",
        "schema_version": "3.0.0",
        "schema_v3_errors": schema_v3_errors,
        "original_total": sum(orig_total_by_state.values()),
        "final_canonical_total": final_total,
        "duplicates_merged": merged_count,
        "permissive_ml_eligible_total": permissive_count,
        "splits": dict(split_counts),
        "corrections": dict(sorted(corrections.items())),
        "exports": {
            "permissive_non_odbl_jsonl": str(perm_final),
            "duplicate_merge_audit_trail": str(trail_path),
            "permissive_non_odbl_sha256": sha256_file(perm_final),
            "duplicate_merge_trail_sha256": sha256_file(trail_path),
        },
        "states": master_files_meta,
    }
    atomic_write_text(AUDIT_DIR / "master_manifest.json", json.dumps(summary, indent=2, ensure_ascii=False))
    save_audit_checkpoint("complete", {"final_canonical_total": final_total, "merged": merged_count, "schema_v3_errors": schema_v3_errors})
    print(f"\n[MasterAudit] DONE in {summary['duration_sec']}s! Final canonical={final_total:,} | merged={merged_count:,} | permissive_ml={permissive_count:,} | schema_v3_errs={schema_v3_errors}")
    print(json.dumps(summary["corrections"], indent=2))
    return 0 if schema_v3_errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
