"""Reusable Overture Maps Foundation Places collector using PyArrow HTTP Range reads.

Discovers the latest (or pinned) Overture Maps Places release via the official STAC catalog,
selects only intersecting GeoParquet shards & row groups via bbox statistics, excludes PII columns
(`emails`, `phones`, `socials`) at projection time, filters strictly to operating travel-relevant
places inside the region polygon/bounding box, and records exact per-record source licenses.

Source: https://docs.overturemaps.org/guides/places/
License: CDLA-Permissive-2.0 / Apache-2.0 (per source entry; no ODbL share-alike on Places).
"""

from __future__ import annotations

import concurrent.futures
import io
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Collectors.base import BaseCollector, CollectorResult
from Processing.geo_boundaries import RegionBoundaryIndex

OVERTURE_STAC_CATALOG = "https://stac.overturemaps.org/catalog.json"
OVERTURE_LICENSE = "CDLA-Permissive-2.0"
USER_AGENT = (
    "SafarGoTravelCollector/1.0 "
    "(open-data travel research; https://github.com/dinkesh1234/Mega-Project)"
)

# Column projection intentionally EXCLUDES emails, phones, and socials so PII never enters raw storage.
OVERTURE_COLUMNS = [
    "id",
    "names",
    "basic_category",
    "taxonomy",
    "confidence",
    "operating_status",
    "bbox",
    "websites",
    "addresses",
    "sources",
    "brand",
]

# Top-level (L0) / hierarchy terms that identify genuine travel, tourism, culture, food, stay & transport POIs.
# Non-travel businesses (dentists, accountants, law firms, repair shops, real estate, etc.) are excluded.
_EXACT_TAXONOMY_TO_CATEGORY: dict[str, str] = {
    # Heritage, monuments, forts, museums
    "fort": "fort",
    "castle": "fort",
    "palace": "monument",
    "monument": "monument",
    "memorial": "monument",
    "statue": "monument",
    "landmark_and_historical_building": "heritage_site",
    "historical_landmark": "heritage_site",
    "historic_site": "heritage_site",
    "archaeological_site": "heritage_site",
    "ruins": "heritage_site",
    "heritage_site": "heritage_site",
    "museum": "museum",
    "history_museum": "museum",
    "art_museum": "museum",
    "science_museum": "museum",
    "heritage_museum": "museum",
    "cultural_center": "museum",
    "art_gallery": "museum",
    "library": "museum",
    # Religious
    "place_of_worship": "religious",
    "hindu_temple": "religious",
    "jain_temple": "religious",
    "buddhist_temple": "religious",
    "sikh_temple": "religious",
    "mosque": "religious",
    "church": "religious",
    "synagogue": "religious",
    "temple": "religious",
    "shrine": "religious",
    "religious_organization": "religious",
    "ashram": "religious",
    # Nature, beaches, mountains, parks, wildlife
    "beach": "beach",
    "waterfall": "waterfall",
    "cave": "cave",
    "mountain": "mountain_trek",
    "mountain_peak": "mountain_trek",
    "hiking_trail": "mountain_trek",
    "valley": "mountain_trek",
    "glacier": "mountain_trek",
    "mountain_pass": "mountain_trek",
    "campground": "accommodation",
    "lake": "lake_river",
    "river": "lake_river",
    "dam": "lake_river",
    "reservoir": "lake_river",
    "hot_spring": "lake_river",
    "national_park": "national_park",
    "state_park": "wildlife_sanctuary",
    "nature_reserve": "wildlife_sanctuary",
    "wildlife_sanctuary": "wildlife_sanctuary",
    "botanical_garden": "garden_park",
    "garden": "garden_park",
    "park": "garden_park",
    "city_park": "garden_park",
    "playground": "garden_park",
    "zoo": "tourist_attraction",
    "aquarium": "tourist_attraction",
    "amusement_park": "tourist_attraction",
    "water_park": "tourist_attraction",
    "theme_park": "tourist_attraction",
    # Accommodation
    "lodging": "accommodation",
    "hotel": "accommodation",
    "resort": "accommodation",
    "motel": "accommodation",
    "hostel": "accommodation",
    "guest_house": "accommodation",
    "bed_and_breakfast": "accommodation",
    "inn": "accommodation",
    "lodge": "accommodation",
    "vacation_rental": "accommodation",
    "homestay": "accommodation",
    "dharamshala": "accommodation",
    "cottage": "accommodation",
    "cabin": "accommodation",
    "camping": "accommodation",
    # Food, drink, markets, culture
    "restaurant": "food_culture",
    "cafe": "food_culture",
    "coffee_shop": "food_culture",
    "tea_room": "food_culture",
    "bakery": "food_culture",
    "dessert_shop": "food_culture",
    "ice_cream_shop": "food_culture",
    "sweet_shop": "food_culture",
    "fast_food_restaurant": "food_culture",
    "food_court": "food_culture",
    "food_stand": "food_culture",
    "street_food": "food_culture",
    "diner": "food_culture",
    "bistro": "food_culture",
    "juice_bar": "food_culture",
    "farmers_market": "food_culture",
    "public_market": "food_culture",
    "flea_market": "food_culture",
    "bazaar": "food_culture",
    "night_market": "food_culture",
    "cinema": "food_culture",
    "movie_theater": "food_culture",
    "theater": "food_culture",
    "performing_arts_theater": "food_culture",
    "arts_and_entertainment": "food_culture",
    "cultural_heritage": "heritage_site",
    # Transport
    "airport": "transportation",
    "airfield": "transportation",
    "heliport": "transportation",
    "train_station": "transportation",
    "railway_station": "transportation",
    "metro_station": "transportation",
    "subway_station": "transportation",
    "bus_station": "transportation",
    "bus_stop": "transportation",
    "ferry_terminal": "transportation",
    "port": "transportation",
    "marina": "transportation",
    "taxi_stand": "transportation",
    "car_rental": "transportation",
    "parking": "transportation",
    "gas_station": "transportation",
    "ev_charging_station": "transportation",
    "travel_agency": "tourist_attraction",
    "tour_operator": "tourist_attraction",
    "tourist_information_center": "tourist_attraction",
    "visitor_center": "tourist_attraction",
    # Tourist attractions & shopping landmarks
    "tourist_attraction": "tourist_attraction",
    "attraction": "tourist_attraction",
    "sightseeing": "tourist_attraction",
    "scenic_spot": "tourist_attraction",
    "viewpoint": "tourist_attraction",
    "lookout": "tourist_attraction",
    "shopping_mall": "tourist_attraction",
    "souvenir_shop": "food_culture",
    "gift_shop": "food_culture",
    "craft_shop": "food_culture",
    "stadium": "tourist_attraction",
    "arena": "tourist_attraction",
}

_HIERARCHY_FALLBACK_TO_CATEGORY: dict[str, str] = {
    "eat_and_drink": "food_culture",
    "food_and_drink": "food_culture",
    "restaurant": "food_culture",
    "cafe": "food_culture",
    "accommodation": "accommodation",
    "lodging": "accommodation",
    "attractions_and_activities": "tourist_attraction",
    "arts_and_entertainment": "food_culture",
    "religious_organization": "religious",
    "place_of_worship": "religious",
    "travel_and_transportation": "transportation",
    "transportation": "transportation",
    "active_life": "tourist_attraction",
    "natural_feature": "tourist_attraction",
}

_EXCLUDED_TOKENS = (
    "clinic",
    "hospital",
    "doctor",
    "dentist",
    "pharmacy",
    "lawyer",
    "attorney",
    "accountant",
    "insurance",
    "real_estate",
    "bank",
    "atm",
    "repair",
    "plumb",
    "electrician",
    "contractor",
    "manufacturer",
    "wholesale",
    "distributor",
    "factory",
    "warehouse",
    "school",
    "elementary",
    "preschool",
    "tutor",
    "salon",
    "barber",
    "laundry",
    "dry_clean",
    "gym",
    "fitness",
    "veterinar",
    "car_dealer",
    "auto_parts",
    "hardware_store",
    "mobile_phone",
    "computer_store",
    "funeral",
    "cemetery",
    "beach_equipment_rental",
)

# Noise guards learned from Gujarat verification so future states exclude residential/commercial noise at ingestion.
_NON_HERITAGE_NOISE_TOKENS = (
    "residency", "flat", "flats", "apartment", "apartments", "appartment", "society",
    "co housing", "co-op", "chs", "complex", "tower", "towers", "heights", "enclave",
    "bungalow", "bunglow", "bungalows", "villa", "villas", "bhk", "char rasta",
    "cross road", "chokdi", "flyover", "overbridge", "underpass", "bypass",
    "industrial estate", "riico", "gidc", "sector ", "block ", "phase ", "wing ",
    "arcade", "plaza", "avenue", "vista", "exotica", "palazzo", "crest", "meadows",
    "colony", "township", "housing", "quarters", "tenement", "pg ", "stanza living",
    "builder", "developers", "infratech", "realt", "property", "homes", "elegance",
    "lifestyle", "corp", "pvt", "ltd", "llp", "enterprise", "agency", "clinic",
    "hospital", "school", "college", "university", "bank", "atm", "salon", "gym",
    "pharmacy", "store", "shop", "mart", "supermarket", "office", "nagar", "fatak",
    "garage", "motors", "traders", "hardware", "textile", "ceramics",
    "choraha", "chauraha", "tiraha", "crossing", " circle", "circle ", " chowk", "chowk ",
)
_TRUE_HERITAGE_KEEP_TOKENS = (
    "fort", "qila", "garh", "castle", "palace", "mahal", "stepwell", "vav", "baori",
    "bawdi", "jhalra", "kund", "kunda", "temple", "mandir", "mosque", "masjid",
    "dargah", "tomb", "roza", "maqbara", "mausoleum", "church", "gurudwara",
    "gurdwara", "synagogue", "ashram", "museum", "memorial", "statue", "monument",
    "heritage", "gate", "darwaza", "darwaja", "pol", "chhatri", "minar", "minara",
    "archaeolog", "ruin", "cave", "caves", "lighthouse", "observatory", "pavilion",
    "pillar", "stupa", "vihara", "jinalay", "derasar", "gandhi", "smarak", "kirti",
    "haveli", "wada", "kothi", "clock tower", "town hall", "library", "lake",
    "sagar", "talav", "talao", "dam", "waterfall", "sunset point", "sunrise point",
    "view point", "viewpoint", "beach", "ghat", "bhavan", "dharamshala", "desert",
    "dune", "dunes",
)
_LODGING_NOISE_BAD = (
    "co housing", "co-op", "chs", " society", "housing society",
    "apartment", "apartments", "flats", "flat ", "tenement", "gate no",
    "girls pg", "boys pg", "pg hostel", "boys hostel", "girls hostel",
    "pg college", "government pg",
)
_LODGING_KEEP = (
    "hotel", "resort", "lodge", "inn", "motel", "hostel", "guest house",
    "guesthouse", "homestay", "home stay", "dharamshala", "dharamsala",
    "b&b", "bed and breakfast", "palace", "heritage", "villa", "cottage", "camp",
    "haveli", "retreat",
)


def classify_overture_place(
    basic_category: str | None,
    taxonomy: dict[str, Any] | None,
) -> tuple[str | None, str | None]:
    """Map Overture Maps v2.0+ taxonomy/basic_category into a SafarGo travel category.

    Returns (None, None) for non-travel businesses so the dataset remains strictly travel-focused.
    """
    primary = ((taxonomy or {}).get("primary") or "").strip().lower()
    hierarchy = [str(x).strip().lower() for x in ((taxonomy or {}).get("hierarchy") or []) if x]
    basic = (basic_category or "").strip().lower()

    candidates = [c for c in [primary, basic, *reversed(hierarchy)] if c]
    if not candidates:
        return None, None

    # Exclude clearly non-travel categories when primary/basic explicitly indicates them.
    check_text = f"{primary} {basic}"
    if any(tok in check_text for tok in _EXCLUDED_TOKENS):
        # Allow genuine travel exceptions like "airport_parking" or "beach_club"
        if not any(ok in check_text for ok in ("hotel", "resort", "temple", "museum", "park", "airport", "station", "heritage", "tourist")):
            return None, None

    for cand in candidates:
        mapped = _EXACT_TAXONOMY_TO_CATEGORY.get(cand)
        if mapped:
            return mapped, primary or basic or cand

    # Partial keyword fallback on primary/basic for specific Indian travel subtypes
    for kw, cat in (
        ("temple", "religious"),
        ("mandir", "religious"),
        ("mosque", "religious"),
        ("dargah", "religious"),
        ("church", "religious"),
        ("gurudwara", "religious"),
        ("stepwell", "heritage_site"),
        ("baori", "heritage_site"),
        ("bawdi", "heritage_site"),
        ("haveli", "heritage_site"),
        ("chhatri", "monument"),
        ("palace", "monument"),
        ("mahal", "monument"),
        ("fort", "fort"),
        ("qila", "fort"),
        ("sand_dune", "tourist_attraction"),
        ("desert", "tourist_attraction"),
        ("museum", "museum"),
        ("beach", "beach"),
        ("waterfall", "waterfall"),
        ("sanctuary", "wildlife_sanctuary"),
        ("national_park", "national_park"),
        ("houseboat", "accommodation"),
        ("boathouse", "accommodation"),
        ("backwater", "lake_river"),
        ("homestay", "accommodation"),
        ("hotel", "accommodation"),
        ("resort", "accommodation"),
        ("hostel", "accommodation"),
        ("guest_house", "accommodation"),
        ("restaurant", "food_culture"),
        ("cafe", "food_culture"),
        ("bakery", "food_culture"),
        ("sweet", "food_culture"),
        ("railway", "transportation"),
        ("bus_station", "transportation"),
        ("bus_stop", "transportation"),
        ("airport", "transportation"),
        ("heliport", "transportation"),
        ("ferry", "transportation"),
    ):
        if kw in check_text:
            return cat, primary or basic

    # Only fall back on top-level hierarchy for explicitly travel/food/stay/religious branches
    for h in hierarchy:
        if h in _HIERARCHY_FALLBACK_TO_CATEGORY:
            return _HIERARCHY_FALLBACK_TO_CATEGORY[h], primary or basic or h

    return None, None


class HttpRangeReader(io.RawIOBase):
    """Seekable HTTP Range reader for selective GeoParquet footer & row-group fetching."""

    def __init__(self, url: str, timeout: float = 45.0, max_retries: int = 2) -> None:
        self.url = url
        self.timeout = timeout
        self.max_retries = max_retries
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            self.size = int(resp.headers["Content-Length"])
        self.pos = 0
        self.bytes_fetched = 0
        self.requests = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        else:
            raise ValueError(f"Unsupported whence: {whence}")
        return self.pos

    def readinto(self, b: Any) -> int:
        if self.pos >= self.size:
            return 0
        end = min(self.size - 1, self.pos + len(b) - 1)
        last_err: Exception | None = None
        for _ in range(self.max_retries + 1):
            try:
                req = urllib.request.Request(
                    self.url,
                    headers={"Range": f"bytes={self.pos}-{end}", "User-Agent": USER_AGENT},
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = resp.read()
                n = len(data)
                b[:n] = data
                self.pos += n
                self.bytes_fetched += n
                self.requests += 1
                return n
            except Exception as exc:
                last_err = exc
        raise OSError(f"HTTP Range read failed ({self.pos}-{end}): {last_err}")


def discover_overture_shards(
    bbox: dict[str, float],
    release: str | None = None,
) -> tuple[str, list[str]]:
    """Query Overture STAC catalog and return (release_version, intersecting_parquet_urls)."""
    if not release:
        req = urllib.request.Request(OVERTURE_STAC_CATALOG, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as resp:
            release = str(json.loads(resp.read().decode("utf-8"))["latest"])

    coll_url = f"https://stac.overturemaps.org/{release}/places/place/collection.json"
    req = urllib.request.Request(coll_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        links = [
            lnk["href"]
            for lnk in json.loads(resp.read().decode("utf-8")).get("links", [])
            if lnk.get("rel") == "item"
        ]

    def _fetch_item(u: str) -> dict[str, Any]:
        r = urllib.request.Request(u, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(r, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        items = list(ex.map(_fetch_item, links))

    urls: list[str] = []
    for it in items:
        b = it.get("bbox")
        if not b or len(b) < 4:
            continue
        if not (
            b[2] < bbox["min_lon"]
            or b[0] > bbox["max_lon"]
            or b[3] < bbox["min_lat"]
            or b[1] > bbox["max_lat"]
        ):
            aws_href = ((it.get("assets") or {}).get("aws") or {}).get("href")
            if aws_href:
                urls.append(aws_href)
    return release, urls


def _extract_primary_license(sources: list[dict[str, Any]] | None) -> tuple[str, list[str]]:
    datasets: list[str] = []
    licenses: set[str] = set()
    for src in sources or []:
        if not isinstance(src, dict):
            continue
        ds = str(src.get("dataset") or "").strip()
        if ds and ds not in datasets:
            datasets.append(ds)
        lic = str(src.get("license") or "").strip()
        if lic:
            licenses.add(lic)
    if not licenses:
        return OVERTURE_LICENSE, datasets
    if len(licenses) == 1:
        return next(iter(licenses)), datasets
    # Keep deterministic license label when multiple permissive Overture sources contribute
    return "+".join(sorted(licenses)), datasets


class OverturePlacesCollector(BaseCollector):
    """Reusable collector for Overture Maps Foundation Places via selective HTTP Range reads."""

    source_id = "overturemaps"
    license = OVERTURE_LICENSE

    def __init__(
        self,
        region_config: dict[str, Any],
        cache_dir: Path,
        boundary_index: RegionBoundaryIndex | None = None,
        release: str | None = None,
        min_confidence: float = 0.40,
        max_records: int = 0,
    ) -> None:
        self.region_config = region_config
        self.cache_dir = cache_dir
        self.boundary_index = boundary_index
        self.release = release
        self.min_confidence = min_confidence
        self.max_records = max_records
        self.country = region_config.get("country", "India")
        self.state = region_config.get("state", "Gujarat")
        self.bbox = region_config["bounding_box"]

    def row_to_record(
        self,
        row: dict[str, Any],
        release: str,
        collected_at: str,
    ) -> dict[str, Any] | None:
        status = (row.get("operating_status") or "open").strip().lower()
        if status in ("permanently_closed", "closed"):
            return None

        conf = row.get("confidence")
        if conf is None or float(conf) < self.min_confidence:
            return None

        names = row.get("names") or {}
        name_primary = (names.get("primary") or "").strip()
        if len(name_primary) < 2:
            return None

        bbox_obj = row.get("bbox") or {}
        try:
            lat = round((float(bbox_obj["ymin"]) + float(bbox_obj["ymax"])) / 2.0, 6)
            lon = round((float(bbox_obj["xmin"]) + float(bbox_obj["xmax"])) / 2.0, 6)
        except (KeyError, TypeError, ValueError):
            return None

        if not (
            self.bbox["min_lat"] <= lat <= self.bbox["max_lat"]
            and self.bbox["min_lon"] <= lon <= self.bbox["max_lon"]
        ):
            return None

        # Exact ADM2 polygon check prevents neighboring-state spillover inside bbox corners.
        district: str | None = None
        division: str | None = None
        if self.boundary_index is not None:
            pip = self.boundary_index.lookup(lat, lon)
            if pip is None:
                return None
            district, division = pip

        category, subcategory = classify_overture_place(row.get("basic_category"), row.get("taxonomy"))
        if category is None:
            return None

        # Reject confirmed residential/commercial/industrial noise at ingestion time
        nl_check = f" {name_primary.lower()} "
        if subcategory == "beach_equipment_rental":
            return None
        if category == "heritage_site" and not any(k in nl_check for k in _TRUE_HERITAGE_KEEP_TOKENS):
            if any(b in nl_check for b in _NON_HERITAGE_NOISE_TOKENS):
                return None
        if category == "accommodation" and (subcategory or "").lower() == "lodging":
            if not any(k in nl_check for k in _LODGING_KEEP) and any(b in nl_check for b in _LODGING_NOISE_BAD):
                return None

        common_raw = names.get("common") or {}
        common_map = dict(common_raw) if isinstance(common_raw, (list, dict)) else {}
        name_en = (common_map.get("en") or name_primary).strip()
        name_gu = (common_map.get("gu") or "").strip() or None
        name_mr = (common_map.get("mr") or "").strip() or None
        name_hi = (common_map.get("hi") or "").strip() or None
        alts = sorted(
            {str(v).strip() for v in common_map.values() if isinstance(v, str) and v.strip() and v.strip() != name_en}
        )[:15]

        addresses = row.get("addresses") or []
        city: str | None = None
        freeform: str | None = None
        if addresses and isinstance(addresses[0], dict):
            city = (addresses[0].get("locality") or "").strip() or None
            freeform = (addresses[0].get("freeform") or "").strip() or None

        websites = [w.strip() for w in (row.get("websites") or []) if isinstance(w, str) and w.strip().startswith(("http://", "https://"))]
        website = websites[0] if websites else None

        lic, upstream_datasets = _extract_primary_license(row.get("sources"))
        brand_obj = row.get("brand") or {}
        brand_qid = (brand_obj.get("wikidata") or "").strip() or None
        if brand_qid and not brand_qid.startswith("Q"):
            brand_qid = None

        ov_id = str(row.get("id") or "").strip()
        if not ov_id:
            return None

        sub_label = (subcategory or category).replace("_", " ")
        loc_label = district or city or self.state
        desc = f"{name_en} ({sub_label}) in {loc_label}, {self.state}, {self.country}."
        if freeform and "@" not in freeform:
            desc += f" Address: {freeform[:140]}."

        return {
            "id": f"ov_{ov_id}",
            "name": name_en,
            "alternative_names": alts,
            "name_en": name_en,
            "name_mr": name_mr,
            "name_gu": name_gu,
            "name_hi": name_hi,
            "country": self.country,
            "state": self.state,
            "district": district,
            "division": division,
            "nearest_city": city,
            "category": category,
            "subcategory": subcategory,
            "latitude": lat,
            "longitude": lon,
            "elevation_m": None,
            "description": desc[:1000],
            "historical_significance": None,
            "cultural_significance": None,
            "best_visiting_season": None,
            "accessibility_info": None,
            "transportation_info": f"Overture transport ({subcategory})" if category == "transportation" else None,
            "nearby_attractions": [],
            "official_website": website,
            "source_identifiers": {
                "overture_id": ov_id,
                "overture_release": release,
                "overture_datasets": upstream_datasets,
                "overture_confidence": round(float(conf), 3),
                "brand_wikidata_qid": brand_qid,
            },
            "source_urls": [f"https://docs.overturemaps.org/guides/places/"],
            "data_license": lic,
            "license_scope": {"structured_fields": lic, "overture_release": release},
            "collection_timestamp": collected_at,
            "last_verification_timestamp": None,
            "data_quality_score": 0,
            "verification_status": "GEOGRAPHICALLY_VALIDATED" if district else "SOURCE_COLLECTED",
            "verification_evidence": [],
            "schema_version": "2.0.0",
        }

    def collect(self, region: str = "Gujarat, India", limit: int = 0) -> CollectorResult:
        import pyarrow.parquet as pq

        collected_at = datetime.now(timezone.utc).isoformat()
        effective_limit = limit or self.max_records
        release, shard_urls = discover_overture_shards(self.bbox, release=self.release)
        print(f"[Overture] Release={release} intersecting_shards={len(shard_urls)}", flush=True)

        records: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        total_rows_scanned = 0
        total_rg_matched = 0
        total_bytes = 0

        for url in shard_urls:
            reader = HttpRangeReader(url)
            pf = pq.ParquetFile(io.BufferedReader(reader, buffer_size=524_288))
            col_names = [
                pf.metadata.row_group(0).column(i).path_in_schema
                for i in range(pf.metadata.row_group(0).num_columns)
            ]
            c_xmin = col_names.index("bbox.xmin")
            c_xmax = col_names.index("bbox.xmax")
            c_ymin = col_names.index("bbox.ymin")
            c_ymax = col_names.index("bbox.ymax")

            matching_rgs: list[int] = []
            for rg in range(pf.num_row_groups):
                m = pf.metadata.row_group(rg)
                xmin = m.column(c_xmin).statistics.min
                xmax = m.column(c_xmax).statistics.max
                ymin = m.column(c_ymin).statistics.min
                ymax = m.column(c_ymax).statistics.max
                if not (
                    xmax < self.bbox["min_lon"]
                    or xmin > self.bbox["max_lon"]
                    or ymax < self.bbox["min_lat"]
                    or ymin > self.bbox["max_lat"]
                ):
                    matching_rgs.append(rg)

            total_rg_matched += len(matching_rgs)
            print(f"[Overture] Scanning {len(matching_rgs)}/{pf.num_row_groups} row groups...", flush=True)

            available_cols = [c for c in OVERTURE_COLUMNS if c in pf.schema_arrow.names]
            for idx_num, rg in enumerate(matching_rgs, start=1):
                tbl = pf.read_row_group(rg, columns=available_cols)
                total_rows_scanned += tbl.num_rows
                for row in tbl.to_pylist():
                    rec = self.row_to_record(row, release=release, collected_at=collected_at)
                    if rec and rec["id"] not in seen_ids:
                        seen_ids.add(rec["id"])
                        records.append(rec)
                        if effective_limit > 0 and len(records) >= effective_limit:
                            break
                if idx_num % 10 == 0 or idx_num == len(matching_rgs):
                    print(
                        f"  [Overture] rg {idx_num}/{len(matching_rgs)} | scanned={total_rows_scanned:,} | kept={len(records):,} | MB={reader.bytes_fetched/1024/1024:.1f}",
                        flush=True,
                    )
                if effective_limit > 0 and len(records) >= effective_limit:
                    break
            total_bytes += reader.bytes_fetched

        print(
            f"[Overture] DONE release={release} rgs={total_rg_matched} scanned={total_rows_scanned:,} kept={len(records):,} fetched_MB={total_bytes/1024/1024:.1f}",
            flush=True,
        )
        return CollectorResult(
            source_id=self.source_id,
            records=records,
            collected_at=collected_at,
            license=self.license,
        )
