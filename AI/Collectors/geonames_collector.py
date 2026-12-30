"""Streaming GeoNames bulk collector for Maharashtra (IN.zip + admin2Codes.txt).

Source: https://download.geonames.org/export/dump/
License: CC BY 4.0 (https://www.geonames.org/about.html) — attribution required.
"""

from __future__ import annotations

import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Collectors.base import BaseCollector, CollectorResult

GEONAMES_IN_ZIP_URL = "https://download.geonames.org/export/dump/IN.zip"
GEONAMES_ADMIN2_URL = "https://download.geonames.org/export/dump/admin2Codes.txt"
GEONAMES_LICENSE = "CC-BY-4.0"
USER_AGENT = "SafarGoTravelCollector/1.0 (https://github.com/dinkesh1234/Mega-Project)"

# GeoNames admin1 code for Maharashtra in India (IN) is "16"
MAHARASHTRA_ADMIN1 = "16"

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")

# Travel-relevant GeoNames feature code -> SafarGo category mapping
FEATURE_CODE_TO_CATEGORY: dict[str, str] = {
    # Forts, palaces, monuments, ruins, archaeological, heritage, museums
    "FT": "fort",
    "CSTL": "fort",
    "PAL": "monument",
    "MNMT": "monument",
    "ANS": "heritage_site",
    "RUIN": "heritage_site",
    "HSTS": "heritage_site",
    "MUS": "museum",
    "ARCH": "monument",
    "TOWR": "monument",
    "LTHSE": "monument",
    # Religious
    "TMPL": "religious",
    "SHRN": "religious",
    "CH": "religious",
    "MSQE": "religious",
    "RLG": "religious",
    "MSTY": "religious",
    "PGDA": "religious",
    "STPA": "religious",
    # Nature, adventure, water
    "MT": "mountain_trek",
    "PK": "mountain_trek",
    "HLL": "hill_station",
    "HLLS": "hill_station",
    "RDGE": "mountain_trek",
    "PASS": "mountain_trek",
    "CAVE": "cave",
    "FLLS": "waterfall",
    "BCH": "beach",
    "CAPE": "beach",
    "ISL": "beach",
    "COVE": "beach",
    "LK": "lake_river",
    "LKS": "lake_river",
    "RSV": "lake_river",
    "DAM": "lake_river",
    "STM": "lake_river",
    "SPNG": "lake_river",
    "PRK": "garden_park",
    "RESN": "wildlife_sanctuary",
    "RESV": "wildlife_sanctuary",
    "RESW": "wildlife_sanctuary",
    "FRST": "wildlife_sanctuary",
    "ZOO": "garden_park",
    "GDN": "garden_park",
    "AMUS": "tourist_attraction",
    "CMP": "accommodation",
    # Accommodation
    "HTL": "accommodation",
    "RSRT": "accommodation",
    "GH": "accommodation",
    "HSP": "accommodation",
    # Transport
    "RSTN": "transportation",
    "RSTP": "transportation",
    "BUSTN": "transportation",
    "BUSTP": "transportation",
    "AIRP": "transportation",
    "AIRF": "transportation",
    "HLP": "transportation",
    "PRT": "transportation",
    "FYT": "transportation",
    # Food / Markets / Cultural
    "REST": "food_culture",
    "MKT": "food_culture",
    "MALL": "tourist_attraction",
    "THTR": "food_culture",
    "LIBR": "museum",
    "UNIV": "tourist_attraction",
    # Populated travel hubs (cities / major towns / taluka HQs — filtered by feature code)
    "PPLA": "tourist_attraction",
    "PPLA2": "tourist_attraction",
    "PPLA3": "tourist_attraction",
    "PPLC": "tourist_attraction",
}


class GeoNamesCollector(BaseCollector):
    source_id = "geonames"
    license = GEONAMES_LICENSE

    def __init__(
        self,
        cache_dir: Path,
        admin1_code: str = MAHARASHTRA_ADMIN1,
        country: str = "India",
        state: str = "Maharashtra",
        include_populated_places: bool = True,
        local_lang: str = "mr",
    ) -> None:
        self.cache_dir = cache_dir
        self.admin1_code = admin1_code
        self.country = country
        self.state = state
        self.include_populated_places = include_populated_places
        self.local_lang = local_lang

    def _download_if_missing(self, url: str, dest: Path, min_bytes: int = 1000) -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        if dest.is_file() and dest.stat().st_size >= min_bytes:
            return dest
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as resp:
            tmp = dest.with_suffix(dest.suffix + ".tmp")
            with tmp.open("wb") as fh:
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    fh.write(chunk)
            tmp.replace(dest)
        return dest

    def load_admin2_names(self, admin2_path: Path) -> dict[str, str]:
        mapping: dict[str, str] = {}
        prefix = f"IN.{self.admin1_code}."
        with admin2_path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 2 and parts[0].startswith(prefix):
                    code = parts[0][len(prefix):]
                    mapping[code] = parts[1].strip()
        return mapping

    def parse_zip_stream(self, zip_path: Path, admin2_names: dict[str, str], limit: int = 0) -> list[dict[str, Any]]:
        collected_at = datetime.now(timezone.utc).isoformat()
        records: list[dict[str, Any]] = []
        with zipfile.ZipFile(zip_path, "r") as zf:
            with zf.open("IN.txt", "r") as raw_fh:
                for raw_line in raw_fh:
                    parts = raw_line.decode("utf-8", errors="replace").rstrip("\n").split("\t")
                    if len(parts) < 19:
                        continue
                    if parts[10] != self.admin1_code:
                        continue
                    fclass = parts[6]
                    fcode = parts[7]
                    cat = FEATURE_CODE_TO_CATEGORY.get(fcode)
                    if cat is None:
                        # Include major populated places (pop >= 5,000) as regional destinations
                        if self.include_populated_places and fclass == "P" and fcode == "PPL":
                            try:
                                pop = int(parts[14] or "0")
                            except ValueError:
                                pop = 0
                            if pop >= 5000:
                                cat = "tourist_attraction"
                        if cat is None:
                            continue

                    gn_id = parts[0].strip()
                    name = parts[1].strip()
                    asciiname = parts[2].strip()
                    if not name:
                        continue
                    try:
                        lat = round(float(parts[4]), 6)
                        lon = round(float(parts[5]), 6)
                    except ValueError:
                        continue

                    alts = [a.strip() for a in parts[3].split(",") if a.strip()]
                    devanagari = [a for a in alts if _DEVANAGARI_RE.search(a)]
                    gujarati = [a for a in alts if _GUJARATI_RE.search(a)]
                    admin2_code = parts[11].strip()
                    district_raw = admin2_names.get(admin2_code) or None

                    name_mr_val: str | None = None
                    name_gu_val: str | None = None
                    name_hi_val: str | None = None
                    if self.local_lang == "gu":
                        name_gu_val = gujarati[0] if gujarati else None
                        name_hi_val = devanagari[0] if devanagari else None
                    elif self.local_lang in ("hi", "pa", "ml", "kn", "ta", "te", "or", "bn", "as", "kha", "grt", "mni", "lus", "nag", "trp", "sip", "lep", "twm", "kkf"):
                        name_hi_val = devanagari[0] if devanagari else None
                        name_gu_val = gujarati[0] if gujarati else None
                    else:
                        name_mr_val = devanagari[0] if devanagari else None
                        name_hi_val = devanagari[1] if len(devanagari) > 1 else None
                        name_gu_val = gujarati[0] if gujarati else None

                    elev_m: float | None = None
                    elev_str = parts[15].strip() or parts[16].strip()
                    if elev_str and elev_str != "-9999":
                        try:
                            elev_m = round(float(elev_str), 1)
                        except ValueError:
                            elev_m = None

                    pop_val = parts[14].strip()
                    desc = f"{name} ({fcode}) in {district_raw or self.state}, {self.country}."
                    if pop_val and pop_val != "0":
                        desc += f" GeoNames population: {pop_val}."

                    records.append({
                        "id": f"gn_{gn_id}",
                        "name": name,
                        "alternative_names": sorted(set(alts))[:15],
                        "name_en": asciiname or name,
                        "name_mr": name_mr_val,
                        "name_gu": name_gu_val,
                        "name_hi": name_hi_val,
                        "country": self.country,
                        "state": self.state,
                        "district": None,
                        "admin_label_raw": district_raw,
                        "division": None,
                        "nearest_city": None,
                        "category": cat,
                        "subcategory": f"{fclass}.{fcode}",
                        "latitude": lat,
                        "longitude": lon,
                        "elevation_m": elev_m,
                        "description": desc,
                        "historical_significance": None,
                        "cultural_significance": None,
                        "best_visiting_season": None,
                        "accessibility_info": None,
                        "transportation_info": None,
                        "nearby_attractions": [],
                        "official_website": None,
                        "source_identifiers": {
                            "geonames_id": gn_id,
                            "feature_class": fclass,
                            "feature_code": fcode,
                            "admin2_code": admin2_code or None,
                        },
                        "source_urls": [f"https://www.geonames.org/{gn_id}"],
                        "data_license": GEONAMES_LICENSE,
                        "license_scope": {"structured_fields": GEONAMES_LICENSE},
                        "collection_timestamp": collected_at,
                        "last_verification_timestamp": None,
                        "data_quality_score": 0,
                        "verification_status": "SOURCE_COLLECTED",
                        "verification_evidence": [],
                        "schema_version": "2.0.0",
                    })
                    if limit > 0 and len(records) >= limit:
                        break
        return records

    def collect(self, region: str = "Maharashtra, India", limit: int = 0) -> CollectorResult:
        collected_at = datetime.now(timezone.utc).isoformat()
        zip_path = self._download_if_missing(GEONAMES_IN_ZIP_URL, self.cache_dir / "geonames_IN.zip", 5_000_000)
        admin2_path = self._download_if_missing(GEONAMES_ADMIN2_URL, self.cache_dir / "geonames_admin2Codes.txt", 100_000)
        admin2_names = self.load_admin2_names(admin2_path)
        records = self.parse_zip_stream(zip_path, admin2_names, limit=limit)
        return CollectorResult(
            source_id=self.source_id,
            records=records,
            collected_at=collected_at,
            license=self.license,
        )
