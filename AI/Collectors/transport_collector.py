"""Public-domain OurAirports collector filtered to Maharashtra (IN-MH).

Source: https://davidmegginson.github.io/ourairports-data/airports.csv
License: Public Domain (Unlicense / CC0 equivalent per OurAirports data statement).
"""

from __future__ import annotations

import csv
import io
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Collectors.base import BaseCollector, CollectorResult

OURAIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
OURAIRPORTS_LICENSE = "Public-Domain"
USER_AGENT = "SafarGoTravelCollector/1.0 (https://github.com/dinkesh1234/Mega-Project)"


class TransportAirportsCollector(BaseCollector):
    source_id = "ourairports"
    license = OURAIRPORTS_LICENSE

    def __init__(
        self,
        cache_dir: Path,
        iso_region: str | tuple[str, ...] = ("IN-MH", "IN-MM"),
        country: str = "India",
        state: str = "Maharashtra",
    ) -> None:
        self.cache_dir = cache_dir
        self.iso_regions = (iso_region,) if isinstance(iso_region, str) else iso_region
        self.country = country
        self.state = state

    def download_csv(self, force: bool = False) -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        dest = self.cache_dir / "ourairports_airports.csv"
        if dest.is_file() and dest.stat().st_size > 100_000 and not force:
            return dest
        req = urllib.request.Request(OURAIRPORTS_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp:
            dest.write_bytes(resp.read())
        return dest

    def collect(self, region: str = "Maharashtra, India", limit: int = 0) -> CollectorResult:
        collected_at = datetime.now(timezone.utc).isoformat()
        csv_path = self.download_csv()
        records: list[dict[str, Any]] = []
        with csv_path.open("r", encoding="utf-8", errors="replace") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                if row.get("iso_region") not in self.iso_regions:
                    continue
                atype = (row.get("type") or "").strip()
                if atype == "closed":
                    continue
                name = (row.get("name") or "").strip()
                try:
                    lat = round(float(row["latitude_deg"]), 6)
                    lon = round(float(row["longitude_deg"]), 6)
                except (KeyError, ValueError):
                    continue
                elev_m: float | None = None
                elev_ft = (row.get("elevation_ft") or "").strip()
                if elev_ft:
                    try:
                        elev_m = round(float(elev_ft) * 0.3048, 1)
                    except ValueError:
                        elev_m = None
                aid = (row.get("id") or row.get("ident") or "").strip()
                iata = (row.get("iata_code") or "").strip() or None
                icao = (row.get("icao_code") or row.get("ident") or "").strip() or None
                muni = (row.get("municipality") or "").strip() or None
                website = (row.get("home_link") or "").strip() or None
                if website and not website.startswith(("http://", "https://")):
                    website = None
                wiki = (row.get("wikipedia_link") or "").strip() or None
                source_urls = [OURAIRPORTS_URL]
                if wiki and wiki.startswith(("http://", "https://")):
                    source_urls.append(wiki)

                desc_parts = [f"{atype.replace('_', ' ').title()} in {muni or self.state}, {self.country}."]
                if iata:
                    desc_parts.append(f"IATA: {iata}.")
                if icao:
                    desc_parts.append(f"Code: {icao}.")

                records.append({
                    "id": f"oa_{aid}",
                    "name": name,
                    "alternative_names": [c for c in (iata, icao) if c],
                    "name_en": name,
                    "name_mr": None,
                    "name_hi": None,
                    "country": self.country,
                    "state": self.state,
                    "district": None,
                    "division": None,
                    "nearest_city": muni,
                    "category": "transportation",
                    "subcategory": atype,
                    "latitude": lat,
                    "longitude": lon,
                    "elevation_m": elev_m,
                    "description": " ".join(desc_parts),
                    "historical_significance": None,
                    "cultural_significance": None,
                    "best_visiting_season": None,
                    "accessibility_info": None,
                    "transportation_info": f"Aviation facility ({atype})",
                    "nearby_attractions": [],
                    "official_website": website,
                    "source_identifiers": {
                        "ourairports_id": aid,
                        "iata_code": iata,
                        "icao_code": icao,
                        "wikipedia_url": wiki,
                    },
                    "source_urls": source_urls,
                    "data_license": OURAIRPORTS_LICENSE,
                    "license_scope": {"structured_fields": OURAIRPORTS_LICENSE},
                    "collection_timestamp": collected_at,
                    "last_verification_timestamp": None,
                    "data_quality_score": 0,
                    "verification_status": "SOURCE_COLLECTED",
                    "verification_evidence": [],
                    "schema_version": "2.0.0",
                })
                if limit > 0 and len(records) >= limit:
                    break
        return CollectorResult(
            source_id=self.source_id,
            records=records,
            collected_at=collected_at,
            license=self.license,
        )
