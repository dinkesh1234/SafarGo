"""OpenStreetMap Overpass API collector for Maharashtra (ISO3166-2=IN-MH).

Source: https://www.openstreetmap.org/copyright (via https://overpass-api.de/api/interpreter)
License: ODbL 1.0 — attribution required, share-alike applies to derived databases.
Kept strictly license-separated from CC0 / CC-BY datasets via license_scope & raw files.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from Collectors.base import BaseCollector, CollectorResult

OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
OSM_LICENSE = "ODbL-1.0"
USER_AGENT = (
    "SafarGoTravelCollector/1.0 "
    "(open-data travel research; https://github.com/dinkesh1234/Mega-Project)"
)

# Each query batch targets a distinct travel category inside Maharashtra (IN-MH)
# and requests `out center tags;` so both nodes and ways/relations return (lat, lon).
DEFAULT_OVERPASS_BATCHES: list[tuple[str, str, str]] = [
    (
        "forts_heritage",
        "fort",
        'nwr["historic"~"fort|castle|palace|ruins|archaeological_site|heritage|monument|memorial|wayside_shrine|stepwell|tomb|city_gate"]["name"](area.region);',
    ),
    (
        "tourism_attractions",
        "tourist_attraction",
        'nwr["tourism"~"attraction|viewpoint|museum|gallery|theme_park|zoo|aquarium|information|artwork|picnic_site|caravan_site"]["name"](area.region);',
    ),
    (
        "nature_water_caves",
        "mountain_trek",
        'nwr["natural"~"peak|waterfall|beach|cave_entrance|spring|hot_spring|volcano|bay|cliff"]["name"](area.region);'
        'nwr["waterway"="waterfall"]["name"](area.region);'
        'nwr["leisure"~"nature_reserve|national_park|garden|park|marina"]["name"](area.region);'
        'nwr["boundary"="national_park"]["name"](area.region);'
        'nwr["boundary"="protected_area"]["name"](area.region);',
    ),
    (
        "water_bodies",
        "lake_river",
        'nwr["natural"="water"]["water"~"lake|reservoir|lagoon"]["name"](area.region);'
        'nwr["waterway"="dam"]["name"](area.region);',
    ),
    (
        "religious_places",
        "religious",
        'nwr["amenity"="place_of_worship"]["name"](area.region);',
    ),
    (
        "accommodation",
        "accommodation",
        'nwr["tourism"~"hotel|resort|guest_house|hostel|motel|chalet|camp_site|alpine_hut|wilderness_hut"]["name"](area.region);',
    ),
    (
        "transport_facilities",
        "transportation",
        'nwr["railway"~"station|halt"]["name"](area.region);'
        'nwr["amenity"~"bus_station|ferry_terminal"]["name"](area.region);'
        'nwr["aeroway"~"aerodrome|helipad"]["name"](area.region);',
    ),
    (
        "food_and_culture",
        "food_culture",
        'nwr["amenity"~"restaurant|cafe|food_court|marketplace|arts_centre|theatre|cinema"]["name"](area.region);',
    ),
    (
        "bus_and_transit_stops",
        "transportation",
        'nwr["highway"="bus_stop"]["name"](area.region);'
        'nwr["public_transport"="station"]["name"](area.region);',
    ),
    (
        "traveler_services_and_markets",
        "tourist_attraction",
        'nwr["shop"~"mall|department_store|handicraft|souvenir|bakery|confectionery|gift|books"]["name"](area.region);'
        'nwr["amenity"~"library|community_centre|car_rental|bicycle_rental|parking"]["name"](area.region);'
        'nwr["leisure"~"water_park|stadium|sports_centre"]["name"](area.region);',
    ),
    (
        "fuel_and_roadside_stops",
        "transportation",
        'nwr["amenity"="fuel"]["name"](area.region);',
    ),
    (
        "mountain_passes_valleys",
        "mountain_trek",
        'nwr["natural"~"valley|saddle|glacier|ridge"]["name"](area.region);'
        'nwr["mountain_pass"="yes"]["name"](area.region);',
    ),
]


def classify_osm_tags(tags: dict[str, str], fallback_category: str) -> tuple[str, str | None]:
    historic = (tags.get("historic") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    natural = (tags.get("natural") or "").lower()
    waterway = (tags.get("waterway") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    boundary = (tags.get("boundary") or "").lower()
    amenity = (tags.get("amenity") or "").lower()
    railway = (tags.get("railway") or "").lower()
    aeroway = (tags.get("aeroway") or "").lower()

    if historic in ("fort", "castle"):
        return ("fort", f"historic.{historic}")
    if historic in ("monument", "memorial", "palace", "tomb"):
        return ("monument", f"historic.{historic}")
    if historic in ("archaeological_site", "heritage", "ruins", "stepwell", "city_gate"):
        return ("heritage_site", f"historic.{historic}")
    if historic == "wayside_shrine":
        return ("religious", "historic.wayside_shrine")
    if tourism == "museum" or tourism == "gallery":
        return ("museum", f"tourism.{tourism}")
    if tourism in ("hotel", "resort", "guest_house", "hostel", "motel", "chalet", "camp_site", "alpine_hut", "wilderness_hut", "caravan_site"):
        return ("accommodation", f"tourism.{tourism}")
    if tourism == "information":
        return ("tourist_attraction", "tourism.information")
    if natural == "beach" or natural == "bay":
        return ("beach", f"natural.{natural}")
    if natural == "waterfall" or waterway == "waterfall":
        return ("waterfall", "waterfall")
    if natural == "cave_entrance":
        return ("cave", "natural.cave_entrance")
    if natural in ("peak", "cliff", "volcano", "valley", "saddle", "glacier", "ridge") or (tags.get("mountain_pass") or "").lower() == "yes":
        sub = f"natural.{natural}" if natural in ("peak", "cliff", "volcano", "valley", "saddle", "glacier", "ridge") else "mountain_pass"
        return ("mountain_trek", sub)
    if natural == "water" or waterway == "dam" or natural in ("spring", "hot_spring"):
        return ("lake_river", natural or waterway)
    if boundary == "national_park":
        return ("national_park", "boundary.national_park")
    if leisure == "nature_reserve" or boundary == "protected_area":
        return ("wildlife_sanctuary", leisure or boundary)
    if leisure in ("park", "garden"):
        return ("garden_park", f"leisure.{leisure}")
    if amenity == "place_of_worship":
        return ("religious", f"religion.{tags.get('religion', 'unspecified')}")
    if railway in ("station", "halt"):
        return ("transportation", f"railway.{railway}")
    if amenity in ("bus_station", "ferry_terminal", "fuel", "car_rental", "bicycle_rental", "parking"):
        return ("transportation", f"amenity.{amenity}")
    if tags.get("highway") == "bus_stop":
        return ("transportation", "highway.bus_stop")
    if tags.get("public_transport") == "station":
        return ("transportation", "public_transport.station")
    if aeroway in ("aerodrome", "helipad"):
        return ("transportation", f"aeroway.{aeroway}")
    if amenity in ("restaurant", "cafe", "food_court", "marketplace", "arts_centre", "theatre", "cinema"):
        return ("food_culture", f"amenity.{amenity}")
    if tags.get("shop") in ("bakery", "confectionery", "handicraft", "souvenir"):
        return ("food_culture", f"shop.{tags.get('shop')}")
    if tags.get("shop") in ("mall", "department_store", "gift", "books"):
        return ("tourist_attraction", f"shop.{tags.get('shop')}")
    if amenity in ("library", "community_centre"):
        return ("tourist_attraction", f"amenity.{amenity}")
    if leisure in ("water_park", "stadium", "sports_centre"):
        return ("tourist_attraction", f"leisure.{leisure}")
    if tourism in ("attraction", "viewpoint", "theme_park", "zoo", "aquarium", "artwork", "picnic_site"):
        return ("tourist_attraction", f"tourism.{tourism}")
    return (fallback_category, None)


def build_overpass_query(area_iso: str, union_body: str, timeout_sec: int = 120) -> str:
    return (
        f"[out:json][timeout:{int(timeout_sec)}];"
        f'area["ISO3166-2"="{area_iso}"][admin_level=4]->.region;'
        f"({union_body});"
        f"out center tags;"
    )


def default_overpass_post(url: str, data: str, headers: dict[str, str], timeout_sec: float) -> str:
    encoded = urllib.parse.urlencode({"data": data}).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        return resp.read().decode("utf-8")


@dataclass
class OsmStats:
    batches_executed: int = 0
    cache_hits: int = 0
    retries: int = 0
    raw_elements: int = 0
    errors: list[str] = field(default_factory=list)


class OSMOverpassCollector(BaseCollector):
    source_id = "openstreetmap"
    license = OSM_LICENSE

    def __init__(
        self,
        cache_dir: Path,
        checkpoint_path: Path | None = None,
        area_iso: str = "IN-MH",
        country: str = "India",
        state: str = "Maharashtra",
        min_interval_sec: float = 2.0,
        timeout_sec: float = 150.0,
        max_retries: int = 2,
        poster: Callable[[str, str, dict[str, str], float], str] = default_overpass_post,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.cache_dir = cache_dir
        self.checkpoint_path = checkpoint_path
        self.area_iso = area_iso
        self.country = country
        self.state = state
        self.min_interval_sec = min_interval_sec
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self.poster = poster
        self.sleep_fn = sleep_fn
        self._last_ts = 0.0
        self.stats = OsmStats()

    def _run_overpass(self, batch_name: str, query: str) -> list[dict[str, Any]]:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]
        cache_file = self.cache_dir / f"osm_{batch_name}_{digest}.json"
        if cache_file.is_file() and cache_file.stat().st_size > 20:
            self.stats.cache_hits += 1
            return json.loads(cache_file.read_text(encoding="utf-8")).get("elements", [])

        headers = {"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"}
        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            endpoint = OVERPASS_ENDPOINTS[attempt % len(OVERPASS_ENDPOINTS)]
            elapsed = time.monotonic() - self._last_ts
            if self._last_ts > 0 and elapsed < self.min_interval_sec:
                self.sleep_fn(self.min_interval_sec - elapsed)
            try:
                self._last_ts = time.monotonic()
                body = self.poster(endpoint, query, headers, self.timeout_sec)
                parsed = json.loads(body)
                if "elements" not in parsed:
                    raise ValueError("Missing 'elements' in Overpass response")
                cache_file.write_text(body, encoding="utf-8")
                self.stats.batches_executed += 1
                return parsed["elements"]
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError, OSError) as exc:
                last_err = exc
                if attempt >= self.max_retries:
                    break
                self.stats.retries += 1
                self.sleep_fn(3.0 * (2 ** attempt))

        msg = f"OSM batch '{batch_name}' failed: {last_err}"
        self.stats.errors.append(msg)
        return []

    def element_to_record(
        self,
        el: dict[str, Any],
        fallback_category: str,
        collected_at: str,
    ) -> dict[str, Any] | None:
        tags = el.get("tags") or {}
        name = (tags.get("name:en") or tags.get("name") or "").strip()
        if len(name) < 2:
            return None
        el_type = el.get("type", "node")
        el_id = el.get("id")
        if el_id is None:
            return None

        if "lat" in el and "lon" in el:
            lat, lon = el["lat"], el["lon"]
        elif isinstance(el.get("center"), dict) and "lat" in el["center"] and "lon" in el["center"]:
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            return None
        try:
            lat = round(float(lat), 6)
            lon = round(float(lon), 6)
        except (TypeError, ValueError):
            return None

        category, subcategory = classify_osm_tags(tags, fallback_category)
        name_en = (tags.get("name:en") or name).strip()
        name_mr = (tags.get("name:mr") or "").strip() or None
        name_gu = (tags.get("name:gu") or "").strip() or None
        name_hi = (tags.get("name:hi") or "").strip() or None
        alt_raw = tags.get("alt_name") or tags.get("old_name") or ""
        alts_set = {a.strip() for a in alt_raw.split(";") if a.strip()}
        if tags.get("name") and tags["name"].strip() != name_en:
            alts_set.add(tags["name"].strip())
        # Preserve native regional-script names without altering the v2.0.0 schema.
        for lang_code in (
            "kn", "ta", "te", "ml", "kok", "or", "bn", "pa", "as",
            "kha", "grt", "ne", "bo", "him", "mni", "lus", "brx",
            "nag", "njo", "njm", "nsm", "nbe", "trp",
            "sip", "lep", "twm", "kkf",
        ):
            lv = (tags.get(f"name:{lang_code}") or "").strip()
            if lv and lv != name_en:
                alts_set.add(lv)
        alts = sorted(alts_set)

        elev_m: float | None = None
        if tags.get("ele"):
            try:
                elev_m = round(float(str(tags["ele"]).replace("m", "").strip()), 1)
            except ValueError:
                elev_m = None

        website = (tags.get("website") or tags.get("contact:website") or "").strip() or None
        if website and not website.startswith(("http://", "https://")):
            website = None

        desc_bits: list[str] = []
        if tags.get("description"):
            desc_bits.append(tags["description"].strip()[:400])
        else:
            label = (subcategory or category).replace("_", " ").replace(".", " ")
            desc_bits.append(f"{name_en} ({label}) in {self.state}, {self.country}.")
        if tags.get("cuisine"):
            desc_bits.append(f"Cuisine: {tags['cuisine']}.")
        if tags.get("wheelchair"):
            desc_bits.append(f"Wheelchair access: {tags['wheelchair']}.")
        if tags.get("religion"):
            desc_bits.append(f"Religion: {tags['religion']}.")

        wikidata_qid = (tags.get("wikidata") or "").strip() or None
        if wikidata_qid and not wikidata_qid.startswith("Q"):
            wikidata_qid = None

        city = (tags.get("addr:city") or tags.get("addr:town") or "").strip() or None
        district_hint = (tags.get("addr:district") or "").strip() or None

        return {
            "id": f"osm_{el_type[0]}{el_id}",
            "name": name_en,
            "alternative_names": alts[:15],
            "name_en": name_en,
            "name_mr": name_mr,
            "name_gu": name_gu,
            "name_hi": name_hi,
            "country": self.country,
            "state": self.state,
            "district": None,
            "admin_label_raw": district_hint,
            "division": None,
            "nearest_city": city,
            "category": category,
            "subcategory": subcategory,
            "latitude": lat,
            "longitude": lon,
            "elevation_m": elev_m,
            "description": " ".join(desc_bits)[:1000],
            "historical_significance": tags.get("heritage") or None,
            "cultural_significance": tags.get("cuisine") or tags.get("religion") or None,
            "best_visiting_season": None,
            "accessibility_info": tags.get("wheelchair") or None,
            "transportation_info": (
                f"OSM transport ({subcategory})" if category == "transportation" else None
            ),
            "nearby_attractions": [],
            "official_website": website,
            "source_identifiers": {
                "osm_type": el_type,
                "osm_id": str(el_id),
                "wikidata_qid": wikidata_qid,
            },
            "source_urls": [f"https://www.openstreetmap.org/{el_type}/{el_id}"],
            "data_license": OSM_LICENSE,
            "license_scope": {"structured_fields": OSM_LICENSE},
            "collection_timestamp": collected_at,
            "last_verification_timestamp": None,
            "data_quality_score": 0,
            "verification_status": "SOURCE_COLLECTED",
            "verification_evidence": [],
            "schema_version": "2.0.0",
        }

    def collect(
        self,
        region: str = "Maharashtra, India",
        limit: int = 0,
        batches: list[tuple[str, str, str]] | None = None,
    ) -> CollectorResult:
        collected_at = datetime.now(timezone.utc).isoformat()
        selected = batches or DEFAULT_OVERPASS_BATCHES
        dedup: dict[str, dict[str, Any]] = {}
        warnings: list[str] = []

        for batch_name, fallback_cat, union_body in selected:
            query = build_overpass_query(self.area_iso, union_body, timeout_sec=120)
            elements = self._run_overpass(batch_name, query)
            self.stats.raw_elements += len(elements)
            for el in elements:
                rec = self.element_to_record(el, fallback_cat, collected_at)
                if rec and rec["id"] not in dedup:
                    dedup[rec["id"]] = rec
                    if limit > 0 and len(dedup) >= limit:
                        break
            if limit > 0 and len(dedup) >= limit:
                break

        warnings.extend(self.stats.errors)
        return CollectorResult(
            source_id=self.source_id,
            records=list(dedup.values()),
            collected_at=collected_at,
            license=self.license,
            warnings=warnings,
        )
