# SafarGo Source-License Register (28 Indian States — v3.0.0)

> Audit date: December 31, 2026. Every active source in SafarGo was inspected from actual raw files and upstream licensing declarations. **No paid sources, no unverified HTML scraping, no unauthorized APIs.**

## Active Data Sources

| Source ID | Provider / Dataset | Official License URL | License Identifier | Use in SafarGo | Attribution Required | Share-Alike | Cost |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| `wikidata` | Wikidata (Wikimedia Foundation) | https://www.wikidata.org/wiki/Wikidata:Licensing | `CC0-1.0` | Primary heritage, parks, religious, flagship Q-IDs, multilingual labels | No (credited as best practice) | No | Free |
| `geonames` | GeoNames (`IN.zip`, `admin2Codes.txt`) | https://www.geonames.org/export/dump/ | `CC-BY-4.0` | Features, peaks, lakes, rivers, rail/bus/airports, towns, alt names | **Yes** | No | Free |
| `ourairports` | OurAirports (`airports.csv`) | https://davidmegginson.github.io/ourairports-data/airports.csv | `Public-Domain` | Airports, airfields, helipads (active) | No (credited as best practice) | No | Free |
| `openstreetmap` | OpenStreetMap (Overpass API) | https://www.openstreetmap.org/copyright | `ODbL-1.0` | Travel POIs, `admin_level=5`/`6` district boundaries, bulk place verification | **Yes** | **Yes** (Derivative DB) | Free |
| `geoboundaries_ind_adm2` | geoBoundaries Open (`IND ADM2`) | https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/ | `ODbL-1.0` | Fallback ADM2 polygon validation only | **Yes** | **Yes** (boundary layer) | Free |
| `overturemaps` | Overture Maps Foundation Places (`2026-12-16.0` & earlier state releases) | https://docs.overturemaps.org/guides/places/ | `CDLA-Permissive-2.0` / `Apache-2.0` / `CC0-1.0` (per upstream contributor) | Travel POIs (accommodation, food, transport, religious, nature, attractions); **PII columns excluded at projection** | **Yes** | No | Free |
| `wikipedia_wikimedia` | Wikipedia REST Summary API | https://en.wikipedia.org/wiki/Wikipedia:Text_of_the_Creative_Commons_Attribution-ShareAlike_4.0_International_License | `CC-BY-SA-4.0` | **Verification evidence only** (`wikibase_item_match`, coordinate cross-check URL); prose never copied | **Yes** (on evidence citation) | **Yes** (if text copied — NOT copied) | Free |

## Overture Maps Upstream Contributor Breakdown (Audited from `overturemaps_raw.jsonl`)
- **`meta` + `Overture`**: `CDLA-Permissive-2.0` (no share-alike; attribution required).
- **`Microsoft` + `Overture`**: `CDLA-Permissive-2.0` (no share-alike; attribution required).
- **`Foursquare` + `Overture`**: `Apache-2.0 + CDLA-Permissive-2.0` (attribution + Apache NOTICE required).
- **`AllThePlaces` + `Overture`** (26,788 raw / 26,365 canonical rows): `CC0-1.0 + CDLA-Permissive-2.0` (`LEGAL_REVIEW_REQUIRED` note: AllThePlaces collects first-party store-locator pages under CC0-1.0; excluded from strict permissive-only commercial ML training export pending EU database-right/trademark review).
- **`PinMeTo` + `Overture`** (1,969 raw / 1,964 canonical rows): `CDLA-Permissive-2.0` (`LEGAL_REVIEW_REQUIRED` note: excluded from strict permissive-only commercial ML training export until per-release Overture source attribution manifest is verified).
- **`Uberall` (450 raw / 443 canonical), `DAC` (68), `OpenTravel` (39 raw / 20 canonical), `Overture-signals` (3), `Birdeye` (2)**: Minority upstream Overture Places contributors (`CDLA-Permissive-2.0` under Overture release terms; verify release attribution manifest prior to public redistribution).

## Blocked / Planned Sources (0 Records Ingested)
- **Open Government Data Platform India (`data.gov.in` / state portals)**: `GODL-India` — `PLANNED` (requires free API key & per-dataset AI-training review).
- **NeSDR / NESAC (`nesdr.gov.in`) & state GIS portals**: `PLANNED` (registration required; verify reuse terms per layer).
- **Ministry of Tourism (`tourism.gov.in`) & State Tourism Board HTML portals**: `BLOCKED_UNVERIFIED_LICENSE` — never bulk scraped.
- **Open-Meteo**: `CC-BY-4.0` (free tier non-commercial; dynamic runtime weather only — not in static travel dataset).
