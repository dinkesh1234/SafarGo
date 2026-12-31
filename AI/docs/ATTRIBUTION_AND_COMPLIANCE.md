# SafarGo Attribution Notices & Compliance Guide

Include these notices in any SafarGo app screen, API response metadata, documentation, or derived dataset that displays, retrieves, or trains on SafarGo travel knowledge data.

## Required Attribution Statements

1. **OpenStreetMap & geoBoundaries (`ODbL-1.0`)**:
   > Map and place data © OpenStreetMap contributors, available under the Open Database License (ODbL 1.0): https://www.openstreetmap.org/copyright.
   > Administrative boundary fallback polygons from geoBoundaries (https://www.geoboundaries.org/), ODbL 1.0.
   - **Share-Alike Obligation**: Any *Derivative Database* containing OSM (`ODbL-1.0`) or `MULTI_SOURCE_SEPARATED` records must be offered under ODbL-1.0 (or keep OSM layers strictly separated in a *Collective Database* using SafarGo's raw files and `permissive_non_odbl.jsonl` export).

2. **Overture Maps Foundation Places (`CDLA-Permissive-2.0` / `Apache-2.0`)**:
   > Contains data from Overture Maps Foundation (https://overturemaps.org/), licensed under the Community Data License Agreement – Permissive, Version 2.0 (CDLA-Permissive-2.0): https://cdla.dev/permissive-2-0/.
   > Select records include Foursquare Open Source Places (Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0).

3. **GeoNames (`CC-BY-4.0`)**:
   > Geographical names and elevation data from GeoNames (https://www.geonames.org/), licensed under Creative Commons Attribution 4.0 International (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/. Modifications: filtered to India travel categories, standardized to official district names, and cross-checked with independent sources.

4. **Wikidata (`CC0-1.0`) & Wikipedia REST Verification Evidence (`CC-BY-SA-4.0`)**:
   > Structured cultural and heritage metadata includes public-domain-dedicated facts from Wikidata (https://www.wikidata.org/), CC0 1.0 Universal.
   > Cross-source verification evidence links reference Wikipedia (CC BY-SA 4.0); article prose is **not** copied into SafarGo canonical descriptions.

5. **OurAirports (`Public-Domain`)**:
   > Aviation facility metadata includes public-domain data from OurAirports (https://ourairports.com/data/).

## Operational Compliance Checklist
- [x] PII excluded at Overture column projection (`emails`, `phones`, `socials` never downloaded).
- [x] Regex PII & credential scanner runs at ingest, verification, finalization, and master audit (redacting embedded phone numbers inside evidence text and quarantining PII records).
- [x] Zero copyrighted tourism-board HTML text scraped or stored.
- [x] Permissive non-ODbL export strictly segregates `ODbL-1.0` and `MULTI_SOURCE_SEPARATED` records.
- [x] All `AllThePlaces` records flagged for optional human legal review before unrestricted commercial redistribution.
- [ ] Human legal counsel sign-off recommended on ODbL-1.0 model-weights / RAG derivative boundary prior to public commercial launch.
