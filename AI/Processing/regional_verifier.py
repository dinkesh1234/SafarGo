"""Reusable multi-source factual verification, boundary update, and enrichment engine for SafarGo.

Performs bulk cross-source verification (zero individual API calls per record) across independent,
legally authorized sources (Wikidata CC0, Wikipedia REST CC-BY-SA-4.0 evidence, GeoNames CC-BY-4.0,
OurAirports Public Domain, OpenStreetMap ODbL-1.0, and Overture Maps Places distinct upstream
providers under CDLA-Permissive-2.0 / Apache-2.0).

Never marks a record as verified without concrete supporting evidence stored in `verification_evidence`.
"""

from __future__ import annotations

import json
import math
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Processing.geo_boundaries import DistrictPolygon, RegionBoundaryIndex, _point_in_ring
from Processing.massive_pipeline import (
    _write_csv_safe,
    resolve_entities,
)
from Processing.privacy_filter import scan_and_filter_privacy
from Processing.regional_pipeline import build_district_lookup, is_within_bbox, score_regional_quality
from Processing.splitter import split_dataset
from Processing.storage import (
    CanonicalRegionPaths,
    atomic_write_jsonl,
    atomic_write_text,
    update_dataset_manifest,
)

_GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

# Generic/stop words stripped during fuzzy name comparison so unrelated temples/hotels never falsely match.
_STOP_TOKENS = frozenset({
    "the", "of", "and", "in", "at", "by", "for", "to", "a", "an",
    "shree", "shri", "sri", "sree", "smt", "dr", "new", "old", "main",
    "hotel", "resort", "lodge", "inn", "guest", "house", "motel", "hostel",
    "restaurant", "cafe", "coffee", "shop", "fast", "food", "corner", "point",
    "temple", "mandir", "masjid", "mosque", "dargah", "church", "gurudwara", "ashram", "mahadev", "mataji", "mata", "dada", "bapa",
    "park", "garden", "lake", "river", "dam", "beach", "fort", "palace", "museum", "statue",
    "station", "railway", "junction", "bus", "stop", "stand", "depot", "terminal", "airport", "helipad",
    "gujarat", "india", "road", "marg", "street", "near", "opp", "opposite", "pvt", "ltd", "llp",
    "fuel", "petrol", "pump", "hp", "bp", "ioc", "indian", "oil", "bharat", "petroleum",
})

# Very generic full names that must NEVER be used as cross-source verification matches on their own.
_GENERIC_ONLY_NAMES = frozenset({
    "temple", "mandir", "mosque", "masjid", "church", "hotel", "restaurant", "cafe",
    "fuel", "petrol pump", "hp", "bp", "bus stop", "bus stand", "station", "park", "garden",
    "beach", "lake", "dam", "river", "fort", "museum", "school", "college", "hospital",
    "clinic", "bank", "atm", "pharmacy", "market", "bazaar", "mall", "cinema", "theatre",
    "guest house", "resort", "hostel", "bakery", "dairy", "sweets", "tea", "tea stall",
    "hanuman temple", "hanuman mandir", "shiva temple", "shiv mandir", "mahadev temple",
    "mahadev mandir", "ram mandir", "krishna temple", "jain temple", "jain derasar",
    "ganesh mandir", "kali mandir", "mataji mandir", "masjid e", "jama masjid",
    "kankaria", "sabarmati", "office", "home", "residency", "apartment", "complex",
})

# Compatible SafarGo categories that can legitimately corroborate each other across sources.
_COMPATIBLE_GROUPS: dict[str, set[str]] = {
    "fort": {"fort", "monument", "heritage_site", "tourist_attraction"},
    "monument": {"monument", "fort", "heritage_site", "tourist_attraction", "museum", "religious"},
    "heritage_site": {"heritage_site", "monument", "fort", "museum", "tourist_attraction", "religious", "cave"},
    "museum": {"museum", "heritage_site", "monument", "tourist_attraction"},
    "religious": {"religious", "heritage_site", "monument", "tourist_attraction"},
    "beach": {"beach", "tourist_attraction"},
    "waterfall": {"waterfall", "tourist_attraction", "mountain_trek"},
    "cave": {"cave", "heritage_site", "religious", "tourist_attraction"},
    "mountain_trek": {"mountain_trek", "hill_station", "tourist_attraction", "religious"},
    "hill_station": {"hill_station", "mountain_trek", "tourist_attraction"},
    "lake_river": {"lake_river", "wildlife_sanctuary", "tourist_attraction", "garden_park"},
    "national_park": {"national_park", "wildlife_sanctuary", "tourist_attraction", "garden_park"},
    "wildlife_sanctuary": {"wildlife_sanctuary", "national_park", "lake_river", "tourist_attraction", "garden_park"},
    "garden_park": {"garden_park", "tourist_attraction", "wildlife_sanctuary", "lake_river"},
    "accommodation": {"accommodation", "food_culture", "tourist_attraction"},
    "food_culture": {"food_culture", "accommodation", "tourist_attraction"},
    "transportation": {"transportation", "tourist_attraction"},
    "locality": {"tourist_attraction", "hill_station", "heritage_site"},
    "tourist_attraction": {
        "tourist_attraction", "locality", "fort", "monument", "heritage_site", "museum", "religious",
        "beach", "waterfall", "cave", "mountain_trek", "hill_station", "lake_river",
        "national_park", "wildlife_sanctuary", "garden_park", "transportation", "food_culture", "accommodation",
    },
}

# Max verification match distance (km) by category
_MATCH_RADIUS_KM: dict[str, float] = {
    "national_park": 6.0,
    "wildlife_sanctuary": 5.0,
    "lake_river": 2.5,
    "mountain_trek": 2.5,
    "hill_station": 3.0,
    "beach": 2.0,
    "fort": 1.0,
    "monument": 0.5,
    "heritage_site": 0.6,
    "museum": 0.4,
    "cave": 1.0,
    "waterfall": 1.0,
    "religious": 0.35,
    "garden_park": 0.5,
    "transportation": 0.6,
    "accommodation": 0.25,
    "food_culture": 0.20,
    "tourist_attraction": 0.5,
}

# Meta/Overture `historic_site` noise indicators (residential/commercial properties mislabeled by users)
_NON_HERITAGE_TOKENS = (
    "residency", "flat", "flats", "apartment", "apartments", "appartment", "society",
    "co housing", "co-op", "chs", "complex", "tower", "towers", "heights", "enclave",
    "bungalow", "bunglow", "bungalows", "villa", "villas", "bhk", "char rasta",
    "cross road", "chokdi", "circle", "flyover", "overbridge", "underpass", "bypass",
    "industrial estate", "gidc", "sector ", "block ", "phase ", "wing ", "arcade",
    "plaza", "avenue", "vista", "exotica", "palazzo", "crest", "greens", "meadows",
    "campus", "estate", "colony", "township", "housing", "quarters", "tenement",
    "pg ", "stanza living", "builder", "developers", "infratech", "realt", "property",
    "homes", "elegance", "lifestyle", "icon", "orbit", "corp", "pvt", "ltd", "llp",
    "enterprise", "agency", "clinic", "hospital", "school", "college", "university",
    "bank", "atm", "salon", "gym", "pharmacy", "store", "shop", "mart", "supermarket",
    "office", "nagar", "fatak", "naka", "bajar", "bazaar", "highway", "chowk", "pan",
    "garage", "motors", "traders", "hardware", "textile", "ceramics", "clinic",
)
_TRUE_HERITAGE_KEEP_TOKENS = (
    "fort", "castle", "palace", "mahal", "stepwell", "vav", "kunda", "kund",
    "temple", "mandir", "mosque", "masjid", "dargah", "tomb", "roza", "maqbara",
    "mausoleum", "church", "gurudwara", "gurdwara", "synagogue", "ashram", "museum",
    "memorial", "statue", "monument", "heritage", "gate", "darwaza", "darwaja",
    "chhatri", "minar", "minara", "archaeolog", "ruin", "cave", "caves", "lighthouse",
    "observatory", "pavilion", "pillar", "stupa", "vihara", "jinalay", "derasar",
    "gandhi", "smarak", "kirti", "haveli", "wada", "kothi", "clock tower", "town hall",
    "library", "lake", "talav", "talao", "dam", "waterfall", "sunset point",
    "sunrise point", "view point", "viewpoint", "beach", "ghat", "bhavan", "dharamshala",
)

# Verified out-of-state mislocated entries (discovered in Gujarat audit)
_OUT_OF_STATE_BLACKLIST_IDS = frozenset({
    "osm_w677741385",  # Dadra & Nagar Haveli WLS (UT, not Gujarat)
    "osm_w566643547",  # Phulwari ki Nal WLS (Udaipur, Rajasthan)
})
_OUT_OF_STATE_NAME_PATTERNS: tuple[tuple[str, str], ...] = (
    ("chitor fort", "Chittorgarh Fort is in Rajasthan, mislocated in Gujarat"),
    ("chittorgarh fort", "Chittorgarh Fort is in Rajasthan, mislocated in Gujarat"),
    ("satpura national park", "Satpura National Park is in Madhya Pradesh, mislocated in Gujarat"),
    ("chinta valley, bhaderwah", "Bhaderwah is in Jammu & Kashmir, mislocated in Gujarat"),
    ("dadra & nagar haveli wls", "Located in UT Dadra & Nagar Haveli, outside Gujarat"),
    ("phulwari ki nal", "Phulwari ki Nal WLS is in Rajasthan, outside Gujarat"),
)

# Coastal/water-edge categories allowed a tiny nearest-district snap (<= 3.5 km) when simplified
# ADM2 coastlines omit narrow spits/beaches/creeks. Tagged explicitly in verification_evidence.
_COASTLINE_SNAP_CATEGORIES = frozenset({
    "beach", "lake_river", "monument", "religious", "tourist_attraction", "fort", "national_park", "wildlife_sanctuary",
})


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def normalize_alnum(text: str | None) -> str:
    if not text:
        return ""
    return _NON_ALNUM_RE.sub(" ", text.lower()).strip()


def distinctive_tokens(text: str | None) -> set[str]:
    norm = normalize_alnum(text)
    if not norm:
        return set()
    return {t for t in norm.split() if len(t) >= 2 and t not in _STOP_TOKENS}


def is_generic_name(text: str | None) -> bool:
    if not text or not text.strip():
        return True
    # Non-Latin scripts (e.g., Gujarati/Devanagari) must not be treated as empty by ASCII regex.
    if _GUJARATI_RE.search(text) or _DEVANAGARI_RE.search(text):
        non_space = re.sub(r"\s+", "", text)
        return len(non_space) < 3
    norm = normalize_alnum(text)
    if not norm or len(norm) < 3:
        return True
    if norm in _GENERIC_ONLY_NAMES:
        return True
    return len(distinctive_tokens(norm)) == 0


def name_similarity(a: str | None, b: str | None) -> float:
    """Return conservative [0..1] similarity score combining normalized exact & distinctive token Jaccard."""
    na, nb = normalize_alnum(a), normalize_alnum(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ta, tb = distinctive_tokens(na), distinctive_tokens(nb)
    if not ta or not tb:
        return 0.0
    inter = ta & tb
    if not inter:
        return 0.0
    jaccard = len(inter) / len(ta | tb)
    # Require strong overlap: substring of full normalized strings helps handle "Sasan Gir" vs "Sasan Gir National Park"
    min_cov = len(inter) / min(len(ta), len(tb))
    if len(inter) >= 2 and min_cov >= 1.0:
        return max(jaccard, 0.88)
    if len(inter) == 1 and min(len(ta), len(tb)) == 1 and len(next(iter(inter))) >= 5:
        if na in nb or nb in na:
            return max(jaccard, 0.85)
    return jaccard


def categories_compatible(c1: str | None, c2: str | None) -> bool:
    a = c1 or "tourist_attraction"
    b = c2 or "tourist_attraction"
    if a == b:
        return True
    # Strict guard: settlement/locality references may ONLY corroborate settlement-compatible categories,
    # never specific POIs (temples, hotels, restaurants, forts, museums, parks, stations, etc.).
    if b == "locality":
        return a in {"tourist_attraction", "hill_station", "heritage_site"}
    if a == "locality":
        return b in {"tourist_attraction", "hill_station", "heritage_site"}
    return b in _COMPATIBLE_GROUPS.get(a, set()) or a in _COMPATIBLE_GROUPS.get(b, set())


def stitch_osm_relation_rings(relation: dict[str, Any]) -> list[list[list[tuple[float, float]]]]:
    """Stitch OSM `out geom;` relation outer way members into closed polygon rings."""
    segments: list[list[tuple[float, float]]] = []
    for m in relation.get("members") or []:
        if m.get("type") != "way":
            continue
        if (m.get("role") or "outer") not in ("outer", ""):
            continue
        geom = m.get("geometry") or []
        if len(geom) < 2:
            continue
        pts = [(float(p["lon"]), float(p["lat"])) for p in geom]
        segments.append(pts)

    rings: list[list[tuple[float, float]]] = []
    unused = list(segments)
    while unused:
        ring = list(unused.pop(0))
        changed = True
        while changed and ring[0] != ring[-1]:
            changed = False
            tail = ring[-1]
            for i, seg in enumerate(unused):
                if abs(seg[0][0] - tail[0]) < 1e-6 and abs(seg[0][1] - tail[1]) < 1e-6:
                    ring.extend(seg[1:])
                    unused.pop(i)
                    changed = True
                    break
                if abs(seg[-1][0] - tail[0]) < 1e-6 and abs(seg[-1][1] - tail[1]) < 1e-6:
                    ring.extend(reversed(seg[:-1]))
                    unused.pop(i)
                    changed = True
                    break
        if len(ring) >= 4:
            if ring[0] != ring[-1]:
                ring.append(ring[0])
            rings.append(ring)
    return [[r] for r in rings]


def build_updated_gujarat_boundary_index(
    geoboundaries_path: Path,
    osm_split_path: Path | None,
    alias_map: dict[str, tuple[str, str]],
) -> tuple[RegionBoundaryIndex, dict[str, str]]:
    """Build 34-district Gujarat boundary index overlaying exact OSM Banaskantha & Vav-Tharad polygons."""
    base_idx = RegionBoundaryIndex.from_geojson(geoboundaries_path, alias_map)
    boundary_sources: dict[str, str] = {d.official_name: "geoboundaries_adm2_2021" for d in base_idx.districts}

    if not osm_split_path or not osm_split_path.is_file():
        return base_idx, boundary_sources

    osm_data = json.loads(osm_split_path.read_text(encoding="utf-8"))
    replacements: dict[str, DistrictPolygon] = {}
    for rel in osm_data.get("elements") or []:
        if rel.get("type") != "relation":
            continue
        raw_name = ((rel.get("tags") or {}).get("name") or "").strip()
        hit = alias_map.get(raw_name.lower())
        if not hit:
            continue
        official, division = hit
        polys = stitch_osm_relation_rings(rel)
        if not polys:
            continue
        lons = [pt[0] for poly in polys for pt in poly[0]]
        lats = [pt[1] for poly in polys for pt in poly[0]]
        replacements[official] = DistrictPolygon(
            official_name=official,
            division=division,
            raw_name=raw_name,
            min_lon=min(lons),
            max_lon=max(lons),
            min_lat=min(lats),
            max_lat=max(lats),
            polygons=polys,
        )
        boundary_sources[official] = f"osm_admin_level_5_relation_{rel['id']}"

    merged = [d for d in base_idx.districts if d.official_name not in replacements]
    merged.extend(replacements.values())

    # Optional overlay for newly notified districts whose sub-division polygons sit at admin_level=6
    # (e.g. Haryana's 23rd district Hansi = Hansi + Narnaund sub-divisions, notified Dec 2025).
    hansi_path = osm_split_path.parent.parent / "verification_sources" / "osm_hansi_tehsils.json"
    if hansi_path.is_file() and "hansi" in alias_map:
        official, division = alias_map["hansi"]
        hdata = json.loads(hansi_path.read_text(encoding="utf-8"))
        h_polys: list[list[list[tuple[float, float]]]] = []
        rel_ids: list[str] = []
        for rel in hdata.get("elements") or []:
            if rel.get("type") != "relation":
                continue
            ps = stitch_osm_relation_rings(rel)
            if ps:
                h_polys.extend(ps)
                rel_ids.append(str(rel["id"]))
        if h_polys:
            hlons = [pt[0] for poly in h_polys for pt in poly[0]]
            hlats = [pt[1] for poly in h_polys for pt in poly[0]]
            hansi_dp = DistrictPolygon(
                official_name=official,
                division=division,
                raw_name="Hansi+Narnaund",
                min_lon=min(hlons),
                max_lon=max(hlons),
                min_lat=min(hlats),
                max_lat=max(hlats),
                polygons=h_polys,
            )
            # Prepend so Hansi/Narnaund sub-divisions match before parent Hisar district polygon.
            merged = [hansi_dp] + [d for d in merged if d.official_name != official]
            boundary_sources[official] = f"osm_admin_level_6_relations_{'_'.join(rel_ids)}"

    return RegionBoundaryIndex(merged), boundary_sources


def nearest_district_within_km(
    boundary_index: RegionBoundaryIndex,
    lat: float,
    lon: float,
    max_km: float = 3.5,
) -> tuple[str, str, float] | None:
    """Find nearest district polygon vertex within max_km (only for coastal/edge snapping)."""
    best: tuple[str, str, float] | None = None
    deg_pad = max_km / 95.0
    for dist in boundary_index.districts:
        if not (
            dist.min_lat - deg_pad <= lat <= dist.max_lat + deg_pad
            and dist.min_lon - deg_pad <= lon <= dist.max_lon + deg_pad
        ):
            continue
        for poly in dist.polygons:
            ring = poly[0]
            step = 1 if len(ring) <= 300 else max(1, len(ring) // 300)
            for vlon, vlat in ring[::step]:
                d = haversine_km(lat, lon, vlat, vlon)
                if d <= max_km and (best is None or d < best[2]):
                    best = (dist.official_name, dist.division, round(d, 2))
    return best


@dataclass(frozen=True)
class RefPoint:
    source_id: str
    license: str
    ref_id: str
    name: str
    alt_names: tuple[str, ...]
    name_gu: str | None
    name_hi: str | None
    category: str | None
    lat: float
    lon: float
    url: str
    provider: str


def _grid_cell(lat: float, lon: float, cell_deg: float = 0.05) -> tuple[int, int]:
    return (math.floor(lat / cell_deg), math.floor(lon / cell_deg))


def load_verification_refs(
    verif_dir: Path,
    shared_cache: Path,
    region_paths: CanonicalRegionPaths,
    admin1_code: str = "09",
    state_slug: str | None = None,
) -> tuple[list[RefPoint], list[RefPoint]]:
    """Load independent bulk verification references & closed/disused OSM reference points."""
    refs: list[RefPoint] = []
    closed_refs: list[RefPoint] = []
    slug = state_slug or region_paths.state.lower().replace(" ", "_")

    # 1. Expanded Wikidata bulk P625 (CC0-1.0)
    wd_bulk = verif_dir / f"wikidata_{slug}_bulk_p625.jsonl"
    if not wd_bulk.is_file() and slug == "gujarat":
        wd_bulk = verif_dir / "wikidata_gujarat_bulk_p625.jsonl"
    if wd_bulk.is_file():
        with wd_bulk.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                c = r.get("coord") or ""
                if not c.upper().startswith("POINT(") or not c.endswith(")"):
                    continue
                parts = c[6:-1].split()
                if len(parts) != 2:
                    continue
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                except ValueError:
                    continue
                name = (r.get("name_en") or r.get("name_gu") or r.get("name_hi") or "").strip()
                if not name:
                    continue
                tlabel = (r.get("type_label") or "").lower()
                cat = None
                if any(k in tlabel for k in ("temple", "mosque", "church", "shrine", "worship")):
                    cat = "religious"
                elif any(k in tlabel for k in ("fort", "castle")):
                    cat = "fort"
                elif any(k in tlabel for k in ("station", "airport", "port")):
                    cat = "transportation"
                elif any(k in tlabel for k in ("lake", "river", "dam", "reservoir")):
                    cat = "lake_river"
                elif any(k in tlabel for k in ("park", "sanctuary", "reserve")):
                    cat = "wildlife_sanctuary"
                elif any(k in tlabel for k in ("museum",)):
                    cat = "museum"
                elif any(k in tlabel for k in ("beach",)):
                    cat = "beach"
                refs.append(RefPoint(
                    source_id="wikidata_bulk",
                    license="CC0-1.0",
                    ref_id=r["qid"],
                    name=name,
                    alt_names=tuple(x for x in (r.get("name_en"), r.get("name_gu"), r.get("name_hi")) if x),
                    name_gu=r.get("name_gu"),
                    name_hi=r.get("name_hi"),
                    category=cat,
                    lat=lat,
                    lon=lon,
                    url=f"https://www.wikidata.org/wiki/{r['qid']}",
                    provider="wikidata",
                ))

    # 2. Full GeoNames IN.zip Gujarat dump (all 6,080 rows, CC-BY-4.0)
    gn_zip = shared_cache / "geonames_IN.zip"
    if gn_zip.is_file():
        with zipfile.ZipFile(gn_zip, "r") as zf:
            with zf.open("IN.txt", "r") as raw_fh:
                for raw_line in raw_fh:
                    p = raw_line.decode("utf-8", errors="replace").rstrip("\n").split("\t")
                    if len(p) < 19 or p[10] != admin1_code:
                        continue
                    gn_id, name, asciiname = p[0].strip(), p[1].strip(), p[2].strip()
                    if not name:
                        continue
                    try:
                        lat, lon = float(p[4]), float(p[5])
                    except ValueError:
                        continue
                    alts = tuple(a.strip() for a in p[3].split(",") if a.strip())
                    gu = next((a for a in alts if _GUJARATI_RE.search(a)), None)
                    hi = next((a for a in alts if _DEVANAGARI_RE.search(a)), None)
                    fcode = p[7].strip()
                    fclass = p[6].strip()
                    cat: str | None = None
                    if fcode in ("RSTN", "RSTP", "BUSTN", "AIRP", "AIRF", "HLP", "PRT"):
                        cat = "transportation"
                    elif fcode in ("HTL", "RSRT", "GH"):
                        cat = "accommodation"
                    elif fcode in ("TMPL", "SHRN", "CH", "MSQE"):
                        cat = "religious"
                    elif fcode in ("LK", "RSV", "DAM", "STM"):
                        cat = "lake_river"
                    elif fcode in ("FT", "CSTL"):
                        cat = "fort"
                    elif fcode in ("REST", "MKT"):
                        cat = "food_culture"
                    elif fclass == "P":
                        cat = "locality"
                    refs.append(RefPoint(
                        source_id="geonames_full",
                        license="CC-BY-4.0",
                        ref_id=gn_id,
                        name=asciiname or name,
                        alt_names=alts[:12],
                        name_gu=gu,
                        name_hi=hi,
                        category=cat,
                        lat=lat,
                        lon=lon,
                        url=f"https://www.geonames.org/{gn_id}",
                        provider="geonames",
                    ))

    # 3. OSM named places bulk dump (ODbL-1.0)
    osm_places = verif_dir / f"osm_{slug}_places_bulk.json"
    if not osm_places.is_file() and slug == "gujarat":
        osm_places = verif_dir / "osm_gujarat_places_bulk.json"
    if osm_places.is_file():
        data = json.loads(osm_places.read_text(encoding="utf-8"))
        for el in data.get("elements") or []:
            tags = el.get("tags") or {}
            name = (tags.get("name:en") or tags.get("name") or "").strip()
            if len(name) < 2:
                continue
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lon = el.get("lon") or (el.get("center") or {}).get("lon")
            if lat is None or lon is None:
                continue
            et = el.get("type", "node")
            eid = str(el.get("id"))
            alts = tuple(x for x in (tags.get("name"), tags.get("name:en"), tags.get("name:gu"), tags.get("name:hi"), tags.get("alt_name")) if x)
            refs.append(RefPoint(
                source_id="osm_places",
                license="ODbL-1.0",
                ref_id=f"{et[0]}{eid}",
                name=name,
                alt_names=alts,
                name_gu=tags.get("name:gu"),
                name_hi=tags.get("name:hi"),
                category="locality",
                lat=float(lat),
                lon=float(lon),
                url=f"https://www.openstreetmap.org/{et}/{eid}",
                provider="openstreetmap",
            ))

    # 4. OSM disused / abandoned / closed POIs (ODbL-1.0)
    osm_closed = verif_dir / f"osm_{slug}_closed_disused.json"
    if not osm_closed.is_file() and slug == "gujarat":
        osm_closed = verif_dir / "osm_gujarat_closed_disused.json"
    if osm_closed.is_file():
        data = json.loads(osm_closed.read_text(encoding="utf-8"))
        for el in data.get("elements") or []:
            tags = el.get("tags") or {}
            name = (tags.get("name:en") or tags.get("name") or "").strip()
            if len(name) < 2:
                continue
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lon = el.get("lon") or (el.get("center") or {}).get("lon")
            if lat is None or lon is None:
                continue
            et = el.get("type", "node")
            eid = str(el.get("id"))
            closed_refs.append(RefPoint(
                source_id="osm_closed",
                license="ODbL-1.0",
                ref_id=f"{et[0]}{eid}",
                name=name,
                alt_names=tuple(x for x in (tags.get("name"), tags.get("name:en")) if x),
                name_gu=tags.get("name:gu"),
                name_hi=tags.get("name:hi"),
                category="locality",
                lat=float(lat),
                lon=float(lon),
                url=f"https://www.openstreetmap.org/{et}/{eid}",
                provider="openstreetmap",
            ))

    # 5. Also index raw canonical records from all 5 raw sources for fuzzy cross-source matching
    for src in ("wikidata", "geonames", "ourairports", "openstreetmap", "overturemaps"):
        fpath = region_paths.raw_file(src)
        if not fpath.is_file():
            continue
        with fpath.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                lat, lon = r.get("latitude"), r.get("longitude")
                if lat is None or lon is None:
                    continue
                name = (r.get("name_en") or r.get("name") or "").strip()
                if not name:
                    continue
                provider = src
                if src == "overturemaps":
                    ds = sorted(set((r.get("source_identifiers") or {}).get("overture_datasets") or []) - {"Overture"})
                    provider = f"overture:{ds[0]}" if ds else "overture:unknown"
                refs.append(RefPoint(
                    source_id=src,
                    license=str(r.get("data_license") or "unknown"),
                    ref_id=str(r.get("id")),
                    name=name,
                    alt_names=tuple(r.get("alternative_names") or ()),
                    name_gu=r.get("name_gu"),
                    name_hi=r.get("name_hi"),
                    category=r.get("category"),
                    lat=float(lat),
                    lon=float(lon),
                    url=(r.get("source_urls") or [""])[0],
                    provider=provider,
                ))

    return refs, closed_refs


def is_false_overture_heritage(rec: dict[str, Any], extra_noise_tokens: tuple[str, ...] = ()) -> bool:
    if not str(rec.get("id") or "").startswith("ov_"):
        return False
    if rec.get("category") != "heritage_site":
        return False
    nl = f" {(rec.get('name') or '').lower()} "
    if any(k in nl for k in _TRUE_HERITAGE_KEEP_TOKENS):
        return False
    if any(t in nl for t in _NON_HERITAGE_TOKENS) or any(t in nl for t in extra_noise_tokens):
        return True
    return False


def check_category_reclassification(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (new_category, reason) for confirmed miscategorized records."""
    nl = (rec.get("name") or "").lower()
    cat = rec.get("category")
    sub = (rec.get("subcategory") or "").lower()

    if cat == "national_park":
        if "bird sanctuary" in nl or "nal sarovar" in nl or "thol lake" in nl:
            return "wildlife_sanctuary", "bird_sanctuary_or_wetland_not_national_park"
        if "garden" in nl and "national park" not in nl:
            return "garden_park", "garden_mislabeled_as_national_park"
        if "museum" in nl:
            return "museum", "museum_mislabeled_as_national_park"
        if "safari park" in nl:
            return "wildlife_sanctuary", "safari_park_reclassified_to_wildlife_sanctuary"
    if cat == "fort" and "palace" in nl and "fort" not in nl:
        return "monument", "palace_reclassified_to_monument"
    if cat == "lake_river" and "bird sanctuary" in nl:
        return "wildlife_sanctuary", "bird_sanctuary_reclassified_from_lake"
    if cat == "beach" and sub == "beach_equipment_rental":
        return None, None  # Quarantined separately as non-travel industrial service
    return None, None


def extract_embedded_scripts(rec: dict[str, Any]) -> tuple[bool, bool]:
    """Fill missing name_gu / name_hi strictly from genuine script already present in name/alts."""
    got_gu = False
    got_hi = False
    candidates = [rec.get("name") or ""] + list(rec.get("alternative_names") or [])
    if not rec.get("name_gu"):
        for c in candidates:
            if _GUJARATI_RE.search(c):
                # Strip trailing Latin label if mixed like "Blackbuck National Park કાળીયાર..."
                gu_tokens = [tok for tok in c.split() if _GUJARATI_RE.search(tok)]
                if gu_tokens:
                    rec["name_gu"] = " ".join(gu_tokens).strip()
                    got_gu = True
                    break
    if not rec.get("name_hi"):
        for c in candidates:
            if _DEVANAGARI_RE.search(c):
                hi_tokens = [tok for tok in c.split() if _DEVANAGARI_RE.search(tok)]
                if hi_tokens:
                    rec["name_hi"] = " ".join(hi_tokens).strip()
                    got_hi = True
                    break
    return got_gu, got_hi


def _provider_of_entity(ent: dict[str, Any]) -> str:
    rid = str(ent.get("id") or "")
    if rid.startswith("ov_"):
        ds = sorted(set((ent.get("source_identifiers") or {}).get("overture_datasets") or []) - {"Overture"})
        return f"overture:{ds[0]}" if ds else "overture:unknown"
    return str(ent.get("primary_source") or "unknown")


def run_gujarat_verification(
    region_config: dict[str, Any],
    region_paths: CanonicalRegionPaths,
    shared_cache: Path,
    dataset_version: str = "2.2.0",
) -> dict[str, Any]:
    """Execute full factual verification across Gujarat travel entities and write report + canonical outputs."""
    verif_dir = region_paths.metadata_dir / "verification_sources"
    alias_map, _ = build_district_lookup(region_config)
    bbox = region_config["bounding_box"]

    # Snapshot BEFORE metrics directly from existing master_entities.jsonl
    before_path = region_paths.master_jsonl
    before_rows: list[dict[str, Any]] = []
    with before_path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                before_rows.append(json.loads(line))

    before_status = Counter(r.get("verification_status") for r in before_rows)
    before_cats = Counter(r.get("category") for r in before_rows)
    before_dists = Counter(r.get("district") or "UNMAPPED" for r in before_rows)
    before_snapshot = {
        "total_entities": len(before_rows),
        "by_status": dict(before_status),
        "cross_source_verified": before_status.get("CROSS_SOURCE_VERIFIED", 0),
        "geographically_validated": before_status.get("GEOGRAPHICALLY_VALIDATED", 0),
        "needs_review": before_status.get("NEEDS_REVIEW", 0),
        "unmapped_count": before_dists.get("UNMAPPED", 0),
        "districts_covered": sum(1 for k, v in before_dists.items() if k != "UNMAPPED" and v > 0),
        "records_with_conflicts": sum(1 for r in before_rows if r.get("conflicts")),
        "missing_name_gu": sum(1 for r in before_rows if not r.get("name_gu")),
        "missing_name_hi": sum(1 for r in before_rows if not r.get("name_hi")),
        "missing_name_en": sum(1 for r in before_rows if not r.get("name_en")),
        "verification_pct": round(100.0 * before_status.get("CROSS_SOURCE_VERIFIED", 0) / max(1, len(before_rows)), 2),
        "top_categories": dict(before_cats.most_common()),
    }

    # Build updated district boundary index (prefers full state OSM polygons if cached, else geoBoundaries + split overlay)
    geoboundaries_path = shared_cache / "geoBoundaries-IND-ADM2_simplified.geojson"
    raw_state_low = region_config["state"].lower()
    state_slug = raw_state_low.replace(" ", "_")
    raw_osm_path = region_paths.cache_dir / f"osm_{raw_state_low}_districts.json"
    slug_osm_path = region_paths.cache_dir / f"osm_{state_slug}_districts.json"
    if raw_osm_path.is_file() and (not slug_osm_path.is_file() or raw_osm_path.stat().st_size >= slug_osm_path.stat().st_size):
        full_osm_path = raw_osm_path
    else:
        full_osm_path = slug_osm_path
    osm_split_path = full_osm_path if full_osm_path.is_file() else (verif_dir / "osm_banaskantha_vav_tharad_polygons.json")
    boundary_index, boundary_sources = build_updated_gujarat_boundary_index(
        geoboundaries_path=geoboundaries_path,
        osm_split_path=osm_split_path if (full_osm_path.is_file() or state_slug == "gujarat") else None,
        alias_map=alias_map,
    )

    is_rj = state_slug == "rajasthan"
    is_mp = state_slug == "madhya_pradesh"
    is_up = state_slug == "uttar_pradesh"
    is_br = state_slug == "bihar"
    is_jh = state_slug == "jharkhand"
    is_cg = state_slug == "chhattisgarh"
    is_od = state_slug == "odisha"
    is_wb = state_slug == "west_bengal"
    is_tg = state_slug == "telangana"
    is_ap = state_slug == "andhra_pradesh"
    is_ka = state_slug == "karnataka"
    is_tn = state_slug == "tamil_nadu"
    is_kl = state_slug == "kerala"
    is_ga = state_slug == "goa"
    is_pb = state_slug == "punjab"
    is_hr = state_slug == "haryana"
    is_hp = state_slug == "himachal_pradesh"
    is_uk = state_slug == "uttarakhand"
    is_as = state_slug == "assam"
    is_ml = state_slug == "meghalaya"
    is_mn = state_slug == "manipur"
    is_mz = state_slug == "mizoram"
    is_nl = state_slug == "nagaland"
    is_tr = state_slug == "tripura"
    is_ar = state_slug == "arunachal_pradesh"
    is_sk = state_slug == "sikkim"
    itanagar_cc_boundary_index: RegionBoundaryIndex | None = None
    if is_ar:
        icc_osm_path = region_paths.cache_dir / "osm_itanagar_capital_complex_eac.json"
        if icc_osm_path.is_file():
            idata = json.loads(icc_osm_path.read_text(encoding="utf-8"))
            ipolys: list[DistrictPolygon] = []
            for rel in idata.get("elements") or []:
                if rel.get("type") != "relation":
                    continue
                st = stitch_osm_relation_rings(rel)
                if not st:
                    continue
                ilons = [pt[0] for p in st for pt in p[0]]
                ilats = [pt[1] for p in st for pt in p[0]]
                ipolys.append(DistrictPolygon(
                    official_name="Itanagar Capital Complex",
                    division="Western Arunachal",
                    raw_name=(rel.get("tags") or {}).get("name") or "Itanagar Capital Complex",
                    min_lon=min(ilons),
                    max_lon=max(ilons),
                    min_lat=min(ilats),
                    max_lat=max(ilats),
                    polygons=st,
                ))
            if ipolys:
                itanagar_cc_boundary_index = RegionBoundaryIndex(ipolys)
    ap_tg_boundary_index: RegionBoundaryIndex | None = None
    ap_yanam_boundary_index: RegionBoundaryIndex | None = None
    tn_puducherry_boundary_index: RegionBoundaryIndex | None = None
    kl_mahe_boundary_index: RegionBoundaryIndex | None = None
    chandigarh_ut_boundary_index: RegionBoundaryIndex | None = None
    if is_kl:
        mahe_osm_path = verif_dir / "osm_mahe_enclave.json"
        if mahe_osm_path.is_file():
            mdata = json.loads(mahe_osm_path.read_text(encoding="utf-8"))
            m_polys = []
            for rel in mdata.get("elements") or []:
                if rel.get("type") != "relation":
                    continue
                if (rel.get("tags") or {}).get("admin_level") != "6":
                    continue
                polys = stitch_osm_relation_rings(rel)
                if not polys:
                    continue
                mlons = [pt[0] for p in polys for pt in p[0]]
                mlats = [pt[1] for p in polys for pt in p[0]]
                mnm = (rel.get("tags") or {}).get("name") or "Mahe"
                m_polys.append(DistrictPolygon(
                    official_name=mnm, division="Puducherry UT", raw_name=mnm,
                    min_lon=min(mlons), max_lon=max(mlons), min_lat=min(mlats), max_lat=max(mlats),
                    polygons=polys,
                ))
            if m_polys:
                kl_mahe_boundary_index = RegionBoundaryIndex(m_polys)
    if is_pb or is_hr:
        ch_osm_path = shared_cache / "osm_chandigarh_ut.json"
        if ch_osm_path.is_file():
            cdata = json.loads(ch_osm_path.read_text(encoding="utf-8"))
            ch_polys = []
            for rel in cdata.get("elements") or []:
                if rel.get("type") != "relation":
                    continue
                polys = stitch_osm_relation_rings(rel)
                if not polys:
                    continue
                clons = [pt[0] for p in polys for pt in p[0]]
                clats = [pt[1] for p in polys for pt in p[0]]
                ch_polys.append(DistrictPolygon(
                    official_name="Chandigarh", division="Chandigarh UT", raw_name="Chandigarh",
                    min_lon=min(clons), max_lon=max(clons), min_lat=min(clats), max_lat=max(clats),
                    polygons=polys,
                ))
            if ch_polys:
                chandigarh_ut_boundary_index = RegionBoundaryIndex(ch_polys)
    if is_tn:
        py_osm_path = verif_dir / "osm_puducherry_enclaves.json"
        if py_osm_path.is_file():
            pdata = json.loads(py_osm_path.read_text(encoding="utf-8"))
            py_polys = []
            for rel in pdata.get("elements") or []:
                if rel.get("type") != "relation":
                    continue
                polys = stitch_osm_relation_rings(rel)
                if not polys:
                    continue
                plons = [pt[0] for p in polys for pt in p[0]]
                plats = [pt[1] for p in polys for pt in p[0]]
                pnm = (rel.get("tags") or {}).get("name") or str(rel["id"])
                py_polys.append(DistrictPolygon(
                    official_name=pnm, division="Puducherry UT", raw_name=pnm,
                    min_lon=min(plons), max_lon=max(plons), min_lat=min(plats), max_lat=max(plats),
                    polygons=polys,
                ))
            if py_polys:
                tn_puducherry_boundary_index = RegionBoundaryIndex(py_polys)
    if is_ap:
        # Build exact Telangana 33-district OSM index to catch pre-2014 undivided-AP leakage.
        tg_cfg_path = Path(__file__).resolve().parent.parent / "Config" / "regions" / "telangana.json"
        tg_osm_path = region_paths.metadata_dir.parent / "Telangana" / "cache" / "osm_telangana_districts.json"
        if tg_cfg_path.is_file() and tg_osm_path.is_file():
            tg_cfg = json.loads(tg_cfg_path.read_text(encoding="utf-8"))
            tg_alias, _ = build_district_lookup(tg_cfg)
            ap_tg_boundary_index, _ = build_updated_gujarat_boundary_index(
                geoboundaries_path=geoboundaries_path,
                osm_split_path=tg_osm_path,
                alias_map=tg_alias,
            )
        yanam_osm_path = verif_dir / "osm_yanam_boundary.json"
        if yanam_osm_path.is_file():
            ydata = json.loads(yanam_osm_path.read_text(encoding="utf-8"))
            yrels = [e for e in (ydata.get("elements") or []) if e.get("type") == "relation"]
            if yrels:
                ypolys = stitch_osm_relation_rings(yrels[0])
                if ypolys:
                    ylons = [pt[0] for p in ypolys for pt in p[0]]
                    ylats = [pt[1] for p in ypolys for pt in p[0]]
                    ap_yanam_boundary_index = RegionBoundaryIndex([
                        DistrictPolygon(
                            official_name="Yanam",
                            division="Puducherry UT",
                            raw_name="Yanam",
                            min_lon=min(ylons), max_lon=max(ylons),
                            min_lat=min(ylats), max_lat=max(ylats),
                            polygons=ypolys,
                        )
                    ])
    if is_rj:
        from Processing.region_rules import (
            RAJASTHAN_BEACH_QUARANTINE_IDS,
            RAJASTHAN_BORDER_STREAMS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            RAJASTHAN_NEEDS_REVIEW,
            RAJASTHAN_NP_QUARANTINE_IDS,
            RAJASTHAN_OUT_OF_STATE_IDS,
            rajasthan_category_override,
        )
        extra_heritage_tokens: tuple[str, ...] = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_mp:
        from Processing.region_rules import (
            MADHYA_PRADESH_BEACH_QUARANTINE_IDS,
            MADHYA_PRADESH_NEEDS_REVIEW,
            MADHYA_PRADESH_NP_QUARANTINE_IDS,
            MADHYA_PRADESH_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            madhya_pradesh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_up:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            UTTAR_PRADESH_BEACH_QUARANTINE_IDS,
            UTTAR_PRADESH_NEEDS_REVIEW,
            UTTAR_PRADESH_NP_QUARANTINE_IDS,
            UTTAR_PRADESH_OUT_OF_STATE_IDS,
            uttar_pradesh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_br:
        from Processing.region_rules import (
            BIHAR_BEACH_QUARANTINE_IDS,
            BIHAR_NEEDS_REVIEW,
            BIHAR_NP_QUARANTINE_IDS,
            BIHAR_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            bihar_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_jh:
        from Processing.region_rules import (
            JHARKHAND_BEACH_QUARANTINE_IDS,
            JHARKHAND_NP_QUARANTINE_IDS,
            JHARKHAND_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            jharkhand_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_cg:
        from Processing.region_rules import (
            CHHATTISGARH_BEACH_QUARANTINE_IDS,
            CHHATTISGARH_NEEDS_REVIEW,
            CHHATTISGARH_NP_QUARANTINE_IDS,
            CHHATTISGARH_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            chhattisgarh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_od:
        from Processing.region_rules import (
            ODISHA_BEACH_QUARANTINE_IDS,
            ODISHA_NEEDS_REVIEW,
            ODISHA_NP_QUARANTINE_IDS,
            ODISHA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            odisha_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_wb:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            WEST_BENGAL_BEACH_QUARANTINE_IDS,
            WEST_BENGAL_NEEDS_REVIEW,
            WEST_BENGAL_NP_QUARANTINE_IDS,
            WEST_BENGAL_OUT_OF_STATE_IDS,
            west_bengal_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_tg:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            TELANGANA_BEACH_QUARANTINE_IDS,
            TELANGANA_BORDER_DAMS,
            TELANGANA_NEEDS_REVIEW,
            TELANGANA_NP_QUARANTINE_IDS,
            TELANGANA_OUT_OF_STATE_IDS,
            telangana_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_ap:
        from Processing.region_rules import (
            ANDHRA_PRADESH_BEACH_QUARANTINE_IDS,
            ANDHRA_PRADESH_CONFLICT_CONSENSUS_IDS,
            ANDHRA_PRADESH_INTERSTATE_KEEP_IDS,
            ANDHRA_PRADESH_NEEDS_REVIEW,
            ANDHRA_PRADESH_NP_QUARANTINE_IDS,
            ANDHRA_PRADESH_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            andhra_pradesh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_ka:
        from Processing.region_rules import (
            KARNATAKA_BEACH_QUARANTINE_IDS,
            KARNATAKA_CONFLICT_FIXES,
            KARNATAKA_NEEDS_REVIEW,
            KARNATAKA_NP_QUARANTINE_IDS,
            KARNATAKA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            karnataka_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_tn:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            TAMIL_NADU_BEACH_QUARANTINE_IDS,
            TAMIL_NADU_CONFLICT_FIXES,
            TAMIL_NADU_NEEDS_REVIEW,
            TAMIL_NADU_NP_QUARANTINE_IDS,
            TAMIL_NADU_OUT_OF_STATE_IDS,
            tamil_nadu_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_kl:
        from Processing.region_rules import (
            KERALA_BEACH_QUARANTINE_IDS,
            KERALA_NEEDS_REVIEW,
            KERALA_NP_QUARANTINE_IDS,
            KERALA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            kerala_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_ga:
        from Processing.region_rules import (
            GOA_BEACH_QUARANTINE_IDS,
            GOA_CONFLICT_FIXES,
            GOA_NEEDS_REVIEW,
            GOA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            goa_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_pb:
        from Processing.region_rules import (
            PUNJAB_BEACH_QUARANTINE_IDS,
            PUNJAB_NEEDS_REVIEW,
            PUNJAB_NP_QUARANTINE_IDS,
            PUNJAB_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            punjab_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_hr:
        from Processing.region_rules import (
            HARYANA_BEACH_QUARANTINE_IDS,
            HARYANA_CONFLICT_FIXES,
            HARYANA_NEEDS_REVIEW,
            HARYANA_NP_QUARANTINE_IDS,
            HARYANA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            haryana_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_hp:
        from Processing.region_rules import (
            HIMACHAL_PRADESH_BEACH_QUARANTINE_IDS,
            HIMACHAL_PRADESH_ELEVATION_FIXES,
            HIMACHAL_PRADESH_NEEDS_REVIEW,
            HIMACHAL_PRADESH_NP_QUARANTINE_IDS,
            HIMACHAL_PRADESH_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            himachal_pradesh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_uk:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            UTTARAKHAND_BEACH_QUARANTINE_IDS,
            UTTARAKHAND_ELEVATION_FIXES,
            UTTARAKHAND_NEEDS_REVIEW,
            UTTARAKHAND_NP_QUARANTINE_IDS,
            UTTARAKHAND_OUT_OF_STATE_IDS,
            uttarakhand_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_as:
        from Processing.region_rules import (
            ASSAM_BEACH_QUARANTINE_IDS,
            ASSAM_BORDER_DAMS,
            ASSAM_MULTILINGUAL_FIXES,
            ASSAM_NEEDS_REVIEW,
            ASSAM_NP_QUARANTINE_IDS,
            ASSAM_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            assam_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_ml:
        from Processing.region_rules import (
            MEGHALAYA_COORD_FIXES,
            MEGHALAYA_NP_QUARANTINE_IDS,
            MEGHALAYA_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            meghalaya_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_mn:
        from Processing.region_rules import (
            MANIPUR_COORD_FIXES,
            MANIPUR_NEEDS_REVIEW,
            MANIPUR_NP_QUARANTINE_IDS,
            MANIPUR_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            manipur_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_mz:
        from Processing.region_rules import (
            MIZORAM_COORD_FIXES,
            MIZORAM_NP_QUARANTINE_IDS,
            MIZORAM_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            mizoram_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_nl:
        from Processing.region_rules import (
            NAGALAND_BORDER_OVERRIDES,
            NAGALAND_COORD_FIXES,
            NAGALAND_NEEDS_REVIEW,
            NAGALAND_NP_QUARANTINE_IDS,
            NAGALAND_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            nagaland_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_tr:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            TRIPURA_BORDER_OVERRIDES,
            TRIPURA_COORD_FIXES,
            TRIPURA_MULTILINGUAL_FIXES,
            TRIPURA_NEEDS_REVIEW,
            TRIPURA_NP_QUARANTINE_IDS,
            TRIPURA_OUT_OF_STATE_IDS,
            tripura_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_ar:
        from Processing.region_rules import (
            ARUNACHAL_PRADESH_COORD_FIXES,
            ARUNACHAL_PRADESH_NEEDS_REVIEW,
            ARUNACHAL_PRADESH_NP_QUARANTINE_IDS,
            ARUNACHAL_PRADESH_OUT_OF_STATE_IDS,
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            arunachal_pradesh_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    elif is_sk:
        from Processing.region_rules import (
            RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS,
            SIKKIM_BORDER_OVERRIDES,
            SIKKIM_COORD_FIXES,
            SIKKIM_NEEDS_REVIEW,
            SIKKIM_NP_QUARANTINE_IDS,
            SIKKIM_OUT_OF_STATE_IDS,
            sikkim_category_override,
        )
        extra_heritage_tokens = RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS
    else:
        extra_heritage_tokens = ()

    # Load all independent bulk verification references
    refs, closed_refs = load_verification_refs(
        verif_dir=verif_dir,
        shared_cache=shared_cache,
        region_paths=region_paths,
        admin1_code=region_config.get("geonames_admin1", "09"),
        state_slug=state_slug,
    )

    ref_grid: dict[tuple[int, int], list[RefPoint]] = {}
    for rp in refs:
        ref_grid.setdefault(_grid_cell(rp.lat, rp.lon), []).append(rp)
    closed_grid: dict[tuple[int, int], list[RefPoint]] = {}
    for cr in closed_refs:
        closed_grid.setdefault(_grid_cell(cr.lat, cr.lon), []).append(cr)

    now_iso = datetime.now(timezone.utc).isoformat()
    quarantined: list[dict[str, Any]] = []
    # Preserve existing quarantined entries from raw filtering
    if region_paths.quarantined_jsonl.is_file():
        for line in region_paths.quarantined_jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                quarantined.append(json.loads(line))

    verified_entities: list[dict[str, Any]] = []
    corrections = Counter()
    conflict_resolutions: list[dict[str, Any]] = []
    needs_review_resolutions: list[dict[str, Any]] = []
    unmapped_resolutions: list[dict[str, Any]] = []
    newly_verified_by_pair = Counter()
    downgraded_false_matches: list[dict[str, Any]] = []
    gu_enriched_by_source = Counter()
    hi_enriched_by_source = Counter()

    for orig in before_rows:
        rec = dict(orig)
        rid = str(rec.get("id") or "")
        name = (rec.get("name") or "").strip()
        nl = name.lower()
        lat = float(rec["latitude"])
        lon = float(rec["longitude"])

        # A. Privacy double-check
        ok_priv, findings = scan_and_filter_privacy(rec)
        if not ok_priv:
            quarantined.append({"reason": "privacy_violation_recheck", "id": rid, "details": findings})
            corrections["quarantined_privacy"] += 1
            continue

        # B. Verified out-of-state / clearly wrong-state pins
        if is_rj:
            active_oos_ids = RAJASTHAN_OUT_OF_STATE_IDS
        elif is_mp:
            active_oos_ids = MADHYA_PRADESH_OUT_OF_STATE_IDS
        elif is_up:
            active_oos_ids = UTTAR_PRADESH_OUT_OF_STATE_IDS
        elif is_br:
            active_oos_ids = BIHAR_OUT_OF_STATE_IDS
        elif is_jh:
            active_oos_ids = JHARKHAND_OUT_OF_STATE_IDS
        elif is_cg:
            active_oos_ids = CHHATTISGARH_OUT_OF_STATE_IDS
        elif is_od:
            active_oos_ids = ODISHA_OUT_OF_STATE_IDS
        elif is_wb:
            active_oos_ids = WEST_BENGAL_OUT_OF_STATE_IDS
        elif is_tg:
            active_oos_ids = TELANGANA_OUT_OF_STATE_IDS
        elif is_ap:
            active_oos_ids = ANDHRA_PRADESH_OUT_OF_STATE_IDS
        elif is_ka:
            active_oos_ids = KARNATAKA_OUT_OF_STATE_IDS
        elif is_tn:
            active_oos_ids = TAMIL_NADU_OUT_OF_STATE_IDS
        elif is_kl:
            active_oos_ids = KERALA_OUT_OF_STATE_IDS
        elif is_ga:
            active_oos_ids = GOA_OUT_OF_STATE_IDS
        elif is_pb:
            active_oos_ids = PUNJAB_OUT_OF_STATE_IDS
        elif is_hr:
            active_oos_ids = HARYANA_OUT_OF_STATE_IDS
        elif is_hp:
            active_oos_ids = HIMACHAL_PRADESH_OUT_OF_STATE_IDS
        elif is_uk:
            active_oos_ids = UTTARAKHAND_OUT_OF_STATE_IDS
        elif is_as:
            active_oos_ids = ASSAM_OUT_OF_STATE_IDS
        elif is_ml:
            active_oos_ids = MEGHALAYA_OUT_OF_STATE_IDS
        elif is_mn:
            active_oos_ids = MANIPUR_OUT_OF_STATE_IDS
        elif is_mz:
            active_oos_ids = MIZORAM_OUT_OF_STATE_IDS
        elif is_nl:
            active_oos_ids = NAGALAND_OUT_OF_STATE_IDS
        elif is_tr:
            active_oos_ids = TRIPURA_OUT_OF_STATE_IDS
        elif is_ar:
            active_oos_ids = ARUNACHAL_PRADESH_OUT_OF_STATE_IDS
        elif is_sk:
            active_oos_ids = SIKKIM_OUT_OF_STATE_IDS
        else:
            active_oos_ids = _OUT_OF_STATE_BLACKLIST_IDS
        if rid in active_oos_ids:
            quarantined.append({"reason": "out_of_state_verified", "id": rid, "name": name})
            corrections["quarantined_out_of_state"] += 1
            continue
        if is_kl and kl_mahe_boundary_index:
            mh_hit = kl_mahe_boundary_index.lookup(lat, lon)
            if mh_hit:
                quarantined.append({
                    "reason": "out_of_state_ut_puducherry_mahe_enclave",
                    "id": rid,
                    "name": name,
                    "enclave": mh_hit[0],
                })
                corrections["quarantined_out_of_state_mahe"] += 1
                continue
        if (is_pb or is_hr) and chandigarh_ut_boundary_index:
            ch_hit = chandigarh_ut_boundary_index.lookup(lat, lon)
            if ch_hit:
                quarantined.append({
                    "reason": "out_of_state_ut_chandigarh",
                    "id": rid,
                    "name": name,
                    "enclave": "Chandigarh UT",
                })
                corrections["quarantined_out_of_state_chandigarh"] += 1
                continue
        if is_tn and tn_puducherry_boundary_index:
            py_hit = tn_puducherry_boundary_index.lookup(lat, lon)
            if py_hit:
                quarantined.append({
                    "reason": "out_of_state_ut_puducherry_enclave",
                    "id": rid,
                    "name": name,
                    "enclave": py_hit[0],
                })
                corrections["quarantined_out_of_state_puducherry"] += 1
                continue
        if is_ap and rid not in ANDHRA_PRADESH_INTERSTATE_KEEP_IDS:
            if ap_yanam_boundary_index and ap_yanam_boundary_index.lookup(lat, lon):
                quarantined.append({"reason": "out_of_state_ut_puducherry_yanam_enclave", "id": rid, "name": name})
                corrections["quarantined_out_of_state_yanam"] += 1
                continue
            if ap_tg_boundary_index:
                tg_hit = ap_tg_boundary_index.lookup(lat, lon)
                if tg_hit:
                    quarantined.append({
                        "reason": "pre_2014_undivided_ap_point_in_telangana",
                        "id": rid,
                        "name": name,
                        "telangana_district": tg_hit[0],
                    })
                    corrections["quarantined_pre_2014_telangana_leak"] += 1
                    continue
        if is_rj:
            if rid in RAJASTHAN_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_rajasthan", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in RAJASTHAN_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_mp:
            if rid in MADHYA_PRADESH_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_mp", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in MADHYA_PRADESH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_up:
            if rid in UTTAR_PRADESH_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_up", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in UTTAR_PRADESH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_br:
            if rid in BIHAR_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_bihar", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in BIHAR_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_jh:
            if rid in JHARKHAND_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_jharkhand", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in JHARKHAND_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_cg:
            if rid in CHHATTISGARH_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_chhattisgarh", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in CHHATTISGARH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_od:
            if rid in ODISHA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_beach_odisha", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in ODISHA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_wb:
            if rid in WEST_BENGAL_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_beach_west_bengal", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in WEST_BENGAL_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_tg:
            if rid in TELANGANA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_telangana", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in TELANGANA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_ap:
            if rid in ANDHRA_PRADESH_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_andhra_pradesh", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in ANDHRA_PRADESH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_ka:
            if rid in KARNATAKA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_karnataka", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in KARNATAKA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_tn:
            if rid in TAMIL_NADU_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_tamil_nadu", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in TAMIL_NADU_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_mislocated_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_kl:
            if rid in KERALA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_kerala", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in KERALA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_noise_national_park_fort_or_wls", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_ga:
            if rid in GOA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_wrong_district_or_noise_beach_in_goa", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
        elif is_pb:
            if rid in PUNJAB_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_punjab", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in PUNJAB_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_national_park_or_fort_noise", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_hr:
            if rid in HARYANA_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_haryana", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in HARYANA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_or_out_of_state_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_hp:
            if rid in HIMACHAL_PRADESH_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_hp", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in HIMACHAL_PRADESH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_duplicate_or_noise_national_park", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_uk:
            if rid in UTTARAKHAND_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_uk", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in UTTARAKHAND_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_or_foreign_dup_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_as:
            if rid in ASSAM_BEACH_QUARANTINE_IDS:
                quarantined.append({"reason": "fake_or_out_of_state_beach_in_landlocked_assam", "id": rid, "name": name})
                corrections["quarantined_invalid_beach"] += 1
                continue
            if rid in ASSAM_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_foreign_dup_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_ml:
            if rid in MEGHALAYA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_foreign_dup_office_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_mn:
            if rid in MANIPUR_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_dup_typo_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_mz:
            if rid in MIZORAM_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_foreign_dup_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_nl:
            if rid in NAGALAND_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_tr:
            if rid in TRIPURA_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_dup_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_ar:
            if rid in ARUNACHAL_PRADESH_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_dup_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        elif is_sk:
            if rid in SIKKIM_NP_QUARANTINE_IDS:
                quarantined.append({"reason": "invalid_mislocated_dup_or_noise_record", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue
        else:
            oot_hit = next((msg for pat, msg in _OUT_OF_STATE_NAME_PATTERNS if pat in nl), None)
            if oot_hit:
                quarantined.append({"reason": "out_of_state_mislocated", "id": rid, "name": name, "details": oot_hit})
                corrections["quarantined_out_of_state"] += 1
                continue

        # C. Erroneous Overture beach_equipment_rental industrial services (crane/forklift/tractor rentals)
        if rid.startswith("ov_") and rec.get("subcategory") == "beach_equipment_rental":
            quarantined.append({"reason": "non_travel_industrial_miscategorized_as_beach", "id": rid, "name": name})
            corrections["quarantined_non_travel_beach_rental"] += 1
            continue

        # D. Overture Meta false `historic_site` residential/commercial/traffic-circle noise
        if is_false_overture_heritage(rec, extra_noise_tokens=extra_heritage_tokens):
            quarantined.append({"reason": "non_heritage_residential_or_commercial_noise", "id": rid, "name": name})
            corrections["quarantined_false_heritage_site"] += 1
            continue

        # E. Specific confirmed bad Overture duplicate coordinates (from Wikipedia Thol Lake bug, Gir in city centers, Russian dup)
        if rid.startswith("ov_"):
            if nl == "thol lake" and abs(lat - 23.375) < 0.01 and abs(lon - 72.625) < 0.01:
                quarantined.append({"reason": "wrong_coord_wikipedia_bug_duplicate", "id": rid, "name": name, "coords": [lat, lon]})
                corrections["quarantined_bad_coord_duplicate"] += 1
                continue
            if ("gir national park" in nl or nl == "sasan gir") and rec.get("district") in ("Ahmedabad", "Vadodara"):
                quarantined.append({"reason": "mislocated_city_pin_for_national_park", "id": rid, "name": name, "district": rec.get("district")})
                corrections["quarantined_bad_coord_duplicate"] += 1
                continue
            if "vansda national park" in nl and rec.get("district") == "Surat" and lon < 73.0:
                quarantined.append({"reason": "mislocated_city_pin_for_national_park", "id": rid, "name": name, "district": rec.get("district")})
                corrections["quarantined_bad_coord_duplicate"] += 1
                continue
            if nl == "гирский лес":
                quarantined.append({"reason": "non_english_duplicate_of_gir_national_park", "id": rid, "name": name})
                corrections["quarantined_non_english_dup"] += 1
                continue
            if rec.get("category") == "national_park" and nl in ("national park", "the blue coral", "maldhari", "banеj forest check post", "banєj forest check post", "banej forest check post"):
                quarantined.append({"reason": "invalid_national_park_entry", "id": rid, "name": name})
                corrections["quarantined_invalid_national_park"] += 1
                continue

        # F. Check OSM disused / abandoned / closed POIs (strict match within 100m + strong name match)
        gx, gy = _grid_cell(lat, lon)
        closed_match: RefPoint | None = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for cr in closed_grid.get((gx + dx, gy + dy), []):
                    if haversine_km(lat, lon, cr.lat, cr.lon) <= 0.12 and name_similarity(name, cr.name) >= 0.85:
                        closed_match = cr
                        break
                if closed_match:
                    break
            if closed_match:
                break
        if closed_match is not None:
            quarantined.append({
                "reason": "osm_disused_or_closed",
                "id": rid,
                "name": name,
                "evidence_url": closed_match.url,
            })
            corrections["quarantined_closed_disused"] += 1
            continue

        # G. Category reclassification for verified miscategorizations
        if is_rj:
            new_cat, cat_reason = rajasthan_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_mp:
            new_cat, cat_reason = madhya_pradesh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_up:
            new_cat, cat_reason = uttar_pradesh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_br:
            new_cat, cat_reason = bihar_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_jh:
            new_cat, cat_reason = jharkhand_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_cg:
            new_cat, cat_reason = chhattisgarh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_od:
            new_cat, cat_reason = odisha_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_wb:
            new_cat, cat_reason = west_bengal_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_tg:
            new_cat, cat_reason = telangana_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_ap:
            new_cat, cat_reason = andhra_pradesh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_ka:
            new_cat, cat_reason = karnataka_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_tn:
            new_cat, cat_reason = tamil_nadu_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_kl:
            new_cat, cat_reason = kerala_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_ga:
            new_cat, cat_reason = goa_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_pb:
            new_cat, cat_reason = punjab_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_hr:
            new_cat, cat_reason = haryana_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_hp:
            new_cat, cat_reason = himachal_pradesh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_uk:
            new_cat, cat_reason = uttarakhand_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_as:
            new_cat, cat_reason = assam_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_ml:
            new_cat, cat_reason = meghalaya_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_mn:
            new_cat, cat_reason = manipur_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_mz:
            new_cat, cat_reason = mizoram_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_nl:
            new_cat, cat_reason = nagaland_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_tr:
            new_cat, cat_reason = tripura_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_ar:
            new_cat, cat_reason = arunachal_pradesh_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        elif is_sk:
            new_cat, cat_reason = sikkim_category_override(rec)
            if not new_cat:
                new_cat, cat_reason = check_category_reclassification(rec)
        else:
            new_cat, cat_reason = check_category_reclassification(rec)
        if new_cat:
            rec["category"] = new_cat
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "category_correction",
                "from": orig.get("category"),
                "to": new_cat,
                "reason": cat_reason,
                "checked_at": now_iso,
            }]
            corrections["reclassified_category"] += 1

        # Apply verified multi-source coordinate corrections before district lookup (e.g. CG/OD temple fixes)
        if is_cg and rid in CHHATTISGARH_NEEDS_REVIEW and CHHATTISGARH_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = CHHATTISGARH_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_od and rid in ODISHA_NEEDS_REVIEW and ODISHA_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = ODISHA_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_tg and rid in TELANGANA_NEEDS_REVIEW and TELANGANA_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = TELANGANA_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_ka and rid in KARNATAKA_CONFLICT_FIXES and KARNATAKA_CONFLICT_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = KARNATAKA_CONFLICT_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_tn and rid in TAMIL_NADU_NEEDS_REVIEW and TAMIL_NADU_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = TAMIL_NADU_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_tn and rid in TAMIL_NADU_CONFLICT_FIXES and TAMIL_NADU_CONFLICT_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = TAMIL_NADU_CONFLICT_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_kl and rid in KERALA_NEEDS_REVIEW and KERALA_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = KERALA_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_ga and rid in GOA_NEEDS_REVIEW and GOA_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = GOA_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_pb and rid in PUNJAB_NEEDS_REVIEW and PUNJAB_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = PUNJAB_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_hr and rid in HARYANA_NEEDS_REVIEW and HARYANA_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = HARYANA_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_hp and rid in HIMACHAL_PRADESH_NEEDS_REVIEW and HIMACHAL_PRADESH_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = HIMACHAL_PRADESH_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_uk and rid in UTTARAKHAND_NEEDS_REVIEW and UTTARAKHAND_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = UTTARAKHAND_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_as and rid in ASSAM_NEEDS_REVIEW and ASSAM_NEEDS_REVIEW[rid].get("fix_coords"):
            new_lat, new_lon = ASSAM_NEEDS_REVIEW[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_ml and rid in MEGHALAYA_COORD_FIXES and MEGHALAYA_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = MEGHALAYA_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": MEGHALAYA_COORD_FIXES[rid]["reason"],
                "details": MEGHALAYA_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_mn and rid in MANIPUR_COORD_FIXES and MANIPUR_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = MANIPUR_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": MANIPUR_COORD_FIXES[rid]["reason"],
                "details": MANIPUR_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_mz and rid in MIZORAM_COORD_FIXES and MIZORAM_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = MIZORAM_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": MIZORAM_COORD_FIXES[rid]["reason"],
                "details": MIZORAM_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_nl and rid in NAGALAND_COORD_FIXES and NAGALAND_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = NAGALAND_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": NAGALAND_COORD_FIXES[rid]["reason"],
                "details": NAGALAND_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_tr and rid in TRIPURA_COORD_FIXES and TRIPURA_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = TRIPURA_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": TRIPURA_COORD_FIXES[rid]["reason"],
                "details": TRIPURA_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_ar and rid in ARUNACHAL_PRADESH_COORD_FIXES and ARUNACHAL_PRADESH_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = ARUNACHAL_PRADESH_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": ARUNACHAL_PRADESH_COORD_FIXES[rid]["reason"],
                "details": ARUNACHAL_PRADESH_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1
        elif is_sk and rid in SIKKIM_COORD_FIXES and SIKKIM_COORD_FIXES[rid].get("fix_coords"):
            new_lat, new_lon = SIKKIM_COORD_FIXES[rid]["fix_coords"]
            lat, lon = float(new_lat), float(new_lon)
            rec["latitude"], rec["longitude"] = lat, lon
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "coordinate_correction",
                "reason": SIKKIM_COORD_FIXES[rid]["reason"],
                "details": SIKKIM_COORD_FIXES[rid]["details"],
                "checked_at": now_iso,
            }]
            corrections["coordinates_corrected_multi_source"] += 1

        if is_tr and rid in TRIPURA_MULTILINGUAL_FIXES:
            ml_fix = TRIPURA_MULTILINGUAL_FIXES[rid]
            for fld, val in ml_fix.items():
                old_v = rec.get(fld)
                rec[fld] = val
                rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                    "type": "multilingual_label_correction",
                    "field": fld,
                    "from": old_v,
                    "to": val,
                    "checked_at": now_iso,
                }]
                corrections["multilingual_labels_corrected"] += 1

        # Verified multilingual label corrections (e.g. removing Sanskrit/Hindi mislabeled as Marathi)
        if is_as and rid in ASSAM_MULTILINGUAL_FIXES:
            ml_fix = ASSAM_MULTILINGUAL_FIXES[rid]
            for fld, val in ml_fix.items():
                old_v = rec.get(fld)
                rec[fld] = val
                rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                    "type": "multilingual_label_correction",
                    "field": fld,
                    "from": old_v,
                    "to": val,
                    "checked_at": now_iso,
                }]
                corrections["multilingual_labels_corrected"] += 1

        # Verified elevation unit/accuracy corrections (e.g., Kedarkantha 12500 ft -> 3800 m)
        elev_map = HIMACHAL_PRADESH_ELEVATION_FIXES if is_hp else (UTTARAKHAND_ELEVATION_FIXES if is_uk else None)
        if elev_map and rid in elev_map:
            einfo = elev_map[rid]
            old_elev = rec.get("elevation_m")
            rec["elevation_m"] = einfo["elevation_m"]
            rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                "type": "elevation_correction",
                "from_m": old_elev,
                "to_m": einfo["elevation_m"],
                "reason": einfo["reason"],
                "details": einfo["details"],
                "checked_at": now_iso,
            }]
            corrections["elevation_corrected"] += 1

        # H. Update district/division against 34-district geometry (Banaskantha + Vav-Tharad exact OSM polygons!)
        old_dist = rec.get("district")
        pip = boundary_index.lookup(lat, lon)
        if is_tr and rid in TRIPURA_BORDER_OVERRIDES:
            bd, bdiv = TRIPURA_BORDER_OVERRIDES[rid]
            if old_dist != bd:
                corrections["district_updated_border_override"] += 1
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = "official_unakoti_district_override"
        elif is_ar and itanagar_cc_boundary_index and itanagar_cc_boundary_index.lookup(lat, lon):
            if old_dist != "Itanagar Capital Complex":
                corrections["district_updated_itanagar_capital_complex_eac"] += 1
            rec["district"], rec["division"] = "Itanagar Capital Complex", "Western Arunachal"
            rec["district_boundary_source"] = "osm_admin_level_6_itanagar_cc_overlay"
        elif pip:
            new_dist, new_div = pip
            if old_dist != new_dist:
                if old_dist is None:
                    unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": new_dist, "method": "updated_34_district_polygon"})
                else:
                    corrections["district_updated_to_vav_tharad_or_osm"] += 1
                rec["district"], rec["division"] = new_dist, new_div
            rec["district_boundary_source"] = boundary_sources.get(new_dist, "geoboundaries_adm2_2021")
        elif is_rj and rid in RAJASTHAN_BORDER_STREAMS:
            bd, bdiv = RAJASTHAN_BORDER_STREAMS[rid]
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = "geoboundaries_ind_adm2_border_stream"
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": bd, "method": "geoboundaries_border_stream"})
            corrections["unmapped_border_stream_resolved"] += 1
        elif is_tg and rid in TELANGANA_BORDER_DAMS:
            bd, bdiv, btag = TELANGANA_BORDER_DAMS[rid]
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = btag
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": bd, "method": btag})
            corrections["unmapped_border_dam_resolved"] += 1
        elif is_as and rid in ASSAM_BORDER_DAMS:
            bd, bdiv, btag = ASSAM_BORDER_DAMS[rid]
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = btag
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": bd, "method": btag})
            corrections["unmapped_border_dam_resolved"] += 1
        elif is_nl and rid in NAGALAND_BORDER_OVERRIDES:
            bd, bdiv = NAGALAND_BORDER_OVERRIDES[rid]
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = "official_india_myanmar_border_peak"
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": bd, "method": "official_india_myanmar_border_peak"})
            corrections["unmapped_border_peak_resolved"] += 1
        elif is_sk and rid in SIKKIM_BORDER_OVERRIDES:
            bd, bdiv = SIKKIM_BORDER_OVERRIDES[rid]
            rec["district"], rec["division"] = bd, bdiv
            rec["district_boundary_source"] = "official_sikkim_international_border_peak_pass"
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": bd, "method": "official_sikkim_international_border_peak_pass"})
            corrections["unmapped_border_peak_resolved"] += 1
        elif old_dist is None and rec.get("category") in _COASTLINE_SNAP_CATEGORIES:
            snap = nearest_district_within_km(boundary_index, lat, lon, max_km=3.5)
            if snap:
                sd, sdiv, dist_km = snap
                rec["district"], rec["division"] = sd, sdiv
                rec["district_boundary_source"] = f"coastline_nearest_within_{dist_km}km"
                unmapped_resolutions.append({
                    "id": rid, "name": name, "resolved_district": sd,
                    "method": "coastline_nearest_polygon_snap", "distance_km": dist_km,
                })
                corrections["unmapped_coastline_snapped"] += 1
            else:
                unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": None, "method": "remained_unmapped_outside_3.5km"})
        elif old_dist is None:
            unmapped_resolutions.append({"id": rid, "name": name, "resolved_district": None, "method": "remained_unmapped"})

        # I. Fix generic/empty descriptions factually without inventing information
        desc = (rec.get("description") or "").strip()
        if len(desc) < 10:
            loc = rec.get("district") or rec.get("state") or "Gujarat"
            cat_lbl = (rec.get("category") or "place").replace("_", " ")
            rec["description"] = f"{name} ({cat_lbl}) in {loc}, {rec.get('state', 'Gujarat')}, {rec.get('country', 'India')}."
            corrections["descriptions_completed"] += 1

        # J. Extract genuine embedded Gujarati / Devanagari script from existing name/alts
        got_gu, got_hi = extract_embedded_scripts(rec)
        if got_gu:
            gu_enriched_by_source["embedded_self_script"] += 1
        if got_hi:
            hi_enriched_by_source["embedded_self_script"] += 1

        # K. Resolve confirmed NEEDS_REVIEW records factually
        if is_rj and rid in RAJASTHAN_NEEDS_REVIEW:
            info = RAJASTHAN_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_mp and rid in MADHYA_PRADESH_NEEDS_REVIEW:
            info = MADHYA_PRADESH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_up and rid in UTTAR_PRADESH_NEEDS_REVIEW:
            info = UTTAR_PRADESH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_br and rid in BIHAR_NEEDS_REVIEW:
            info = BIHAR_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_cg and rid in CHHATTISGARH_NEEDS_REVIEW:
            info = CHHATTISGARH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_od and rid in ODISHA_NEEDS_REVIEW:
            info = ODISHA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_wb and rid in WEST_BENGAL_NEEDS_REVIEW:
            info = WEST_BENGAL_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_tg and rid in TELANGANA_NEEDS_REVIEW:
            info = TELANGANA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_ap and rid in ANDHRA_PRADESH_NEEDS_REVIEW:
            info = ANDHRA_PRADESH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_ka and rid in KARNATAKA_NEEDS_REVIEW:
            info = KARNATAKA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_tn and rid in TAMIL_NADU_NEEDS_REVIEW:
            info = TAMIL_NADU_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_kl and rid in KERALA_NEEDS_REVIEW:
            info = KERALA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_ga and rid in GOA_NEEDS_REVIEW:
            info = GOA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_pb and rid in PUNJAB_NEEDS_REVIEW:
            info = PUNJAB_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_hr and rid in HARYANA_NEEDS_REVIEW:
            info = HARYANA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_hp and rid in HIMACHAL_PRADESH_NEEDS_REVIEW:
            info = HIMACHAL_PRADESH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_uk and rid in UTTARAKHAND_NEEDS_REVIEW:
            info = UTTARAKHAND_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_as and rid in ASSAM_NEEDS_REVIEW:
            info = ASSAM_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_mn and rid in MANIPUR_NEEDS_REVIEW:
            info = MANIPUR_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_nl and rid in NAGALAND_NEEDS_REVIEW:
            info = NAGALAND_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_tr and rid in TRIPURA_NEEDS_REVIEW:
            info = TRIPURA_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_ar and rid in ARUNACHAL_PRADESH_NEEDS_REVIEW:
            info = ARUNACHAL_PRADESH_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif is_sk and rid in SIKKIM_NEEDS_REVIEW:
            info = SIKKIM_NEEDS_REVIEW[rid]
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": info["resolution"],
                "details": info["details"],
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = info["new_status"]
            if info["new_status"] == "CROSS_SOURCE_VERIFIED":
                rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": info["new_status"], "reason": info["resolution"]})
            corrections["needs_review_resolved"] += 1
        elif rid == "wd_Q24943196":
            # Wikipedia page redirected to Bhat village (Q2766993), NOT the temple
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": "wikipedia_article_subject_mismatch",
                "details": "enwiki Lakkadiya_Hanuman_Temple redirects to Bhat village (Q2766993); retained Wikidata temple item honestly as GEOGRAPHICALLY_VALIDATED without invalid Wikipedia verification claim.",
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED" if rec.get("district") else "SCHEMA_VALIDATED"
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": rec["verification_status"], "reason": "wikipedia_subject_mismatch_bhat_village"})
            corrections["needs_review_resolved"] += 1
        elif rid == "wd_Q7786671":
            # Thol Lake: Wikidata + OSM + Overture agree on ~23.14, 72.39 (Mehsana); Wikipedia coord 23.375, 72.625 is erroneous
            ev = list(rec.get("verification_evidence") or [])
            ev.append({
                "type": "needs_review_resolution",
                "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
                "details": "Wikidata (23.140, 72.393) matches Overture Thol Bird Sanctuary (23.134, 72.399, Mehsana); English Wikipedia (23.375, 72.625, Gandhinagar) is ~35km off.",
                "checked_at": now_iso,
            })
            rec["verification_evidence"] = ev
            rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
            rec["last_verification_timestamp"] = now_iso
            needs_review_resolutions.append({"id": rid, "name": name, "old": "NEEDS_REVIEW", "new": "CROSS_SOURCE_VERIFIED", "reason": "multi_source_consensus_mehsana"})
            corrections["needs_review_resolved"] += 1

        # L. Resolve & clean coordinate conflicts (remove false self-merges; classify large-area centroid variance)
        if rec.get("conflicts"):
            new_conflicts = []
            for cf in rec["conflicts"]:
                kept_src = cf["kept"][2]
                alt_src = cf["alternate"][2]
                d_km = haversine_km(cf["kept"][0], cf["kept"][1], cf["alternate"][0], cf["alternate"][1])
                if kept_src == alt_src:
                    # False same-source self-merge conflict
                    conflict_resolutions.append({"id": rid, "name": name, "action": "cleared_same_source_self_merge", "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_cleared_self_merge"] += 1
                elif is_ap and rid in ANDHRA_PRADESH_CONFLICT_CONSENSUS_IDS:
                    cinfo = ANDHRA_PRADESH_CONFLICT_CONSENSUS_IDS[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": kept_src,
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif is_ka and rid in KARNATAKA_CONFLICT_FIXES:
                    cinfo = KARNATAKA_CONFLICT_FIXES[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": "openstreetmap",
                        "alternate_source": "wikidata",
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif is_tn and rid in TAMIL_NADU_CONFLICT_FIXES:
                    cinfo = TAMIL_NADU_CONFLICT_FIXES[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": kept_src,
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif is_ga and rid in GOA_CONFLICT_FIXES:
                    cinfo = GOA_CONFLICT_FIXES[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": "wikipedia_en_rest_summary",
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif is_hr and rid in HARYANA_CONFLICT_FIXES:
                    cinfo = HARYANA_CONFLICT_FIXES[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": kept_src,
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif is_ml and rid in MEGHALAYA_COORD_FIXES:
                    cinfo = MEGHALAYA_COORD_FIXES[rid]
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": cinfo["reason"],
                        "kept_source": "openstreetmap",
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "details": cinfo["details"],
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": cinfo["reason"], "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_multi_source_consensus"] += 1
                elif rec.get("category") in ("national_park", "wildlife_sanctuary", "lake_river", "mountain_trek", "beach", "museum", "heritage_site") and d_km <= 65.0:
                    rec["verification_evidence"] = list(rec.get("verification_evidence") or []) + [{
                        "type": "conflict_resolved",
                        "reason": "expected_large_area_centroid_variance",
                        "kept_source": kept_src,
                        "alternate_source": alt_src,
                        "distance_km": round(d_km, 2),
                        "checked_at": now_iso,
                    }]
                    conflict_resolutions.append({"id": rid, "name": name, "action": "resolved_area_centroid_variance", "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
                    corrections["conflicts_resolved_area_centroid"] += 1
                else:
                    new_conflicts.append(cf)
                    conflict_resolutions.append({"id": rid, "name": name, "action": "retained_unresolved", "sources": [kept_src, alt_src], "distance_km": round(d_km, 2)})
            rec["conflicts"] = new_conflicts

        # M. Bulk independent cross-source matching + Gujarati/Hindi enrichment
        #    NEVER match a record to itself or same provider!
        self_provider = _provider_of_entity(rec)
        existing_srcs = set(rec.get("contributing_sources") or [])
        radius_km = _MATCH_RADIUS_KM.get(str(rec.get("category") or "tourist_attraction"), 0.5)
        match_candidates: list[tuple[float, float, RefPoint]] = []

        if not is_generic_name(name):
            cell_span = 1 if radius_km <= 4.0 else 2
            for dx in range(-cell_span, cell_span + 1):
                for dy in range(-cell_span, cell_span + 1):
                    for rp in ref_grid.get((gx + dx, gy + dy), []):
                        # Skip same entity ID or same upstream provider
                        if rp.ref_id == rid:
                            continue
                        if rp.provider == self_provider:
                            continue
                        if rp.source_id in existing_srcs:
                            # Already linked in earlier exact merge, still harvest gu/hi labels below!
                            if (rp.name_gu and not rec.get("name_gu")) or (rp.name_hi and not rec.get("name_hi")):
                                d_km = haversine_km(lat, lon, rp.lat, rp.lon)
                                if d_km <= radius_km and name_similarity(name, rp.name) >= 0.78:
                                    if rp.name_gu and not rec.get("name_gu"):
                                        rec["name_gu"] = rp.name_gu
                                        gu_enriched_by_source[rp.source_id] += 1
                                    if rp.name_hi and not rec.get("name_hi"):
                                        rec["name_hi"] = rp.name_hi
                                        hi_enriched_by_source[rp.source_id] += 1
                            continue
                        d_km = haversine_km(lat, lon, rp.lat, rp.lon)
                        if d_km > radius_km:
                            continue
                        if rp.category and not categories_compatible(rec.get("category"), rp.category):
                            continue
                        sim = max(
                            name_similarity(name, rp.name),
                            max((name_similarity(name, a) for a in rp.alt_names[:5]), default=0.0),
                        )
                        if sim >= 0.85:
                            match_candidates.append((sim, -d_km, rp))

        if match_candidates:
            # Pick best independent match(es) — deduplicated per upstream provider
            match_candidates.sort(key=lambda x: (-x[0], -x[1]))
            seen_prov = {self_provider}
            ev_list = list(rec.get("verification_evidence") or [])
            lscope = dict(rec.get("license_scope") or {})
            added_any = False

            for sim, neg_d, rp in match_candidates:
                if rp.provider in seen_prov:
                    continue
                seen_prov.add(rp.provider)
                d_m = round(-neg_d * 1000.0, 1)
                ev_list.append({
                    "type": "bulk_cross_source_match",
                    "source": rp.source_id,
                    "provider": rp.provider,
                    "ref_id": rp.ref_id,
                    "url": rp.url,
                    "license": rp.license,
                    "name_matched": rp.name,
                    "name_similarity": round(sim, 3),
                    "distance_m": d_m,
                    "checked_at": now_iso,
                })
                lscope[rp.source_id] = rp.license
                if rp.name_gu and not rec.get("name_gu"):
                    rec["name_gu"] = rp.name_gu
                    gu_enriched_by_source[rp.source_id] += 1
                if rp.name_hi and not rec.get("name_hi"):
                    rec["name_hi"] = rp.name_hi
                    hi_enriched_by_source[rp.source_id] += 1
                if rp.url and rp.url not in (rec.get("source_urls") or []):
                    rec["source_urls"] = list(rec.get("source_urls") or []) + [rp.url]
                if not added_any:
                    pair = tuple(sorted([self_provider.split(":")[0], rp.provider.split(":")[0]]))
                    newly_verified_by_pair[pair] += 1
                added_any = True
                if len(seen_prov) >= 4:
                    break

            if added_any:
                rec["verification_evidence"] = ev_list
                rec["license_scope"] = lscope
                if rec.get("verification_status") not in ("NEEDS_REVIEW", "MANUALLY_VERIFIED", "CROSS_SOURCE_VERIFIED"):
                    rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
                    rec["last_verification_timestamp"] = now_iso
                    corrections["newly_cross_source_verified"] += 1

        # N. Also credit genuinely multi-provider Overture records (e.g., meta + PinMeTo / Uberall / OpenTravel)
        if rid.startswith("ov_") and rec.get("verification_status") not in ("CROSS_SOURCE_VERIFIED", "NEEDS_REVIEW", "MANUALLY_VERIFIED"):
            ds_non_ov = sorted(set((rec.get("source_identifiers") or {}).get("overture_datasets") or []) - {"Overture"})
            if len(ds_non_ov) >= 2:
                ev_list = list(rec.get("verification_evidence") or [])
                ev_list.append({
                    "type": "overture_multi_provider_corroboration",
                    "providers": ds_non_ov,
                    "release": (rec.get("source_identifiers") or {}).get("overture_release"),
                    "license": rec.get("data_license"),
                    "checked_at": now_iso,
                })
                rec["verification_evidence"] = ev_list
                rec["verification_status"] = "CROSS_SOURCE_VERIFIED"
                rec["last_verification_timestamp"] = now_iso
                newly_verified_by_pair[("overture_multi_provider", "+".join(ds_non_ov))] += 1
                corrections["newly_verified_overture_multi_provider"] += 1

        # O. Audit previously CROSS_SOURCE_VERIFIED records for missing evidence or generic false matches
        if rec.get("verification_status") == "CROSS_SOURCE_VERIFIED":
            srcs_now = set(rec.get("contributing_sources") or [])
            has_ev = bool(rec.get("verification_evidence"))
            if len(srcs_now) < 2 and not has_ev:
                rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED" if rec.get("district") else "SCHEMA_VALIDATED"
                downgraded_false_matches.append({"id": rid, "name": name, "reason": "single_source_no_evidence"})
                corrections["downgraded_unsupported_verified"] += 1
            elif is_generic_name(name) and len(srcs_now) >= 2 and not has_ev:
                rec["verification_status"] = "GEOGRAPHICALLY_VALIDATED" if rec.get("district") else "SCHEMA_VALIDATED"
                downgraded_false_matches.append({"id": rid, "name": name, "reason": "generic_name_possible_false_merge"})
                corrections["downgraded_generic_false_match"] += 1

        # P. Recompute transparent quality score
        rec["data_quality_score"] = score_regional_quality(rec)
        verified_entities.append(rec)

    # Write canonical outputs
    region_paths.ensure_dirs()
    storage_bytes: dict[str, int] = {}
    storage_bytes[region_paths.master_jsonl.name] = atomic_write_jsonl(region_paths.master_jsonl, verified_entities)
    csv_written, csv_size = _write_csv_safe(region_paths.master_csv, verified_entities)
    storage_bytes[csv_written.name] = csv_size

    verified_only = [e for e in verified_entities if e.get("verification_status") in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")]
    storage_bytes[region_paths.verified_jsonl.name] = atomic_write_jsonl(region_paths.verified_jsonl, verified_only)
    storage_bytes[region_paths.quarantined_jsonl.name] = atomic_write_jsonl(region_paths.quarantined_jsonl, quarantined)

    # Rebuild district shards for all 34 districts (+ unmapped if any)
    for old_shard in region_paths.by_district_dir.glob("*.jsonl"):
        old_shard.unlink()
    grouped: dict[str, list[dict[str, Any]]] = {}
    for ent in verified_entities:
        dkey = (ent.get("district") or "unmapped").lower().replace(" ", "_").replace("-", "_")
        grouped.setdefault(dkey, []).append(ent)
    for dkey, dlist in grouped.items():
        atomic_write_jsonl(region_paths.by_district_dir / f"{dkey}.jsonl", dlist)

    # RAG knowledge export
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
        for e in verified_entities
    ]
    storage_bytes[region_paths.knowledge_jsonl.name] = atomic_write_jsonl(region_paths.knowledge_jsonl, rag_entries)

    splits = split_dataset(rag_entries, group_near_duplicates=True, near_dup_radius_km=0.30)
    atomic_write_jsonl(region_paths.train_jsonl, splits["train"])
    atomic_write_jsonl(region_paths.validation_jsonl, splits["validation"])
    atomic_write_jsonl(region_paths.evaluation_jsonl, splits["evaluation"])

    # AFTER snapshot + audit_report.json
    after_status = Counter(r.get("verification_status") for r in verified_entities)
    after_cats = Counter(r.get("category") for r in verified_entities)
    after_dists = Counter(r.get("district") or "UNMAPPED" for r in verified_entities)
    lic_counts = Counter(r.get("data_license") or "unknown" for r in verified_entities)
    official_districts = [d["name"] for d in region_config.get("districts", [])]
    missing_districts = [d for d in official_districts if after_dists.get(d, 0) == 0]
    total_after = len(verified_entities)

    def missing_pct(field: str) -> float:
        return round(100.0 * sum(1 for e in verified_entities if e.get(field) in (None, "", [])) / max(1, total_after), 1)

    source_raw_counts = {}
    for src in ("wikidata", "geonames", "ourairports", "openstreetmap", "overturemaps"):
        fp = region_paths.raw_file(src)
        if fp.is_file():
            with fp.open("r", encoding="utf-8") as fh:
                source_raw_counts[src] = sum(1 for line in fh if line.strip())

    audit = {
        "generated_at": now_iso,
        "dataset_version": dataset_version,
        "region": f"{region_config['state']}, {region_config['country']}",
        "source_raw_counts": source_raw_counts,
        "totals": {
            "raw_total": sum(source_raw_counts.values()),
            "unique_travel_entities": total_after,
            "geographically_validated": after_status.get("GEOGRAPHICALLY_VALIDATED", 0),
            "cross_source_verified": after_status.get("CROSS_SOURCE_VERIFIED", 0),
            "manually_verified": after_status.get("MANUALLY_VERIFIED", 0),
            "schema_validated_only": after_status.get("SCHEMA_VALIDATED", 0),
            "needs_review": after_status.get("NEEDS_REVIEW", 0),
            "quarantined_total": len(quarantined),
            "records_with_conflicts": sum(1 for r in verified_entities if r.get("conflicts")),
        },
        "target_progress": {
            "min_target_20k_pct": round(100.0 * total_after / 20_000, 2),
            "preferred_50k_pct": round(100.0 * total_after / 50_000, 2),
            "stretch_100k_pct": round(100.0 * total_after / 100_000, 2),
        },
        "district_coverage": {
            "total_official_districts": len(official_districts),
            "covered_count": len(official_districts) - len(missing_districts),
            "missing_districts": missing_districts,
            "unmapped_count": after_dists.get("UNMAPPED", 0),
            "boundary_sources": boundary_sources,
            "by_district": dict(sorted(after_dists.items())),
        },
        "by_category": dict(sorted(after_cats.items(), key=lambda kv: (-kv[1], kv[0]))),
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
        "storage_bytes": storage_bytes,
    }
    atomic_write_text(region_paths.audit_report_json, json.dumps(audit, indent=2, ensure_ascii=False))

    after_snapshot = {
        "total_entities": total_after,
        "by_status": dict(after_status),
        "cross_source_verified": after_status.get("CROSS_SOURCE_VERIFIED", 0),
        "geographically_validated": after_status.get("GEOGRAPHICALLY_VALIDATED", 0),
        "needs_review": after_status.get("NEEDS_REVIEW", 0),
        "unmapped_count": after_dists.get("UNMAPPED", 0),
        "districts_covered": len(official_districts) - len(missing_districts),
        "total_official_districts": len(official_districts),
        "records_with_conflicts": sum(1 for r in verified_entities if r.get("conflicts")),
        "missing_name_gu": sum(1 for r in verified_entities if not r.get("name_gu")),
        "missing_name_hi": sum(1 for r in verified_entities if not r.get("name_hi")),
        "missing_name_en": sum(1 for r in verified_entities if not r.get("name_en")),
        "verification_pct": round(100.0 * after_status.get("CROSS_SOURCE_VERIFIED", 0) / max(1, total_after), 2),
        "top_categories": dict(after_cats.most_common()),
    }

    report = {
        "generated_at": now_iso,
        "dataset_version": dataset_version,
        "region": f"{region_config['state']}, {region_config['country']}",
        "before": before_snapshot,
        "after": after_snapshot,
        "corrections": dict(sorted(corrections.items())),
        "newly_verified_by_provider_pair": {str(k): v for k, v in newly_verified_by_pair.most_common()},
        "multilingual_enrichment": {
            "name_gu_added_by_source": dict(gu_enriched_by_source),
            "name_hi_added_by_source": dict(hi_enriched_by_source),
        },
        "needs_review_resolutions": needs_review_resolutions,
        "conflict_resolutions": conflict_resolutions,
        "unmapped_resolutions": unmapped_resolutions,
        "downgraded_false_matches_count": len(downgraded_false_matches),
        "downgraded_false_matches_sample": downgraded_false_matches[:25],
        "reference_counts": {
            "bulk_verification_refs": len(refs),
            "osm_closed_disused_refs": len(closed_refs),
        },
        "license_distribution": dict(lic_counts.most_common()),
        "cost_usd": 0.0,
    }
    report_path = region_paths.metadata_dir / "verification_report.json"
    atomic_write_text(report_path, json.dumps(report, indent=2, ensure_ascii=False))

    tracked = [
        *[region_paths.raw_file(s) for s in source_raw_counts],
        region_paths.master_jsonl,
        csv_written,
        region_paths.verified_jsonl,
        region_paths.knowledge_jsonl,
        region_paths.train_jsonl,
        region_paths.validation_jsonl,
        region_paths.evaluation_jsonl,
        region_paths.quarantined_jsonl,
        region_paths.audit_report_json,
        report_path,
    ]
    update_dataset_manifest(
        region_paths=region_paths,
        dataset_version=dataset_version,
        tracked_files=tracked,
        summary=audit["totals"],
    )
    return report
