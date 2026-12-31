# SafarGo Free & Legal Travel Data Sources

Priority regions: **All 28 Indian States (`v3.0.0`)** (8 Union Territories not yet collected; internationally expandable). Machine-readable mirror: `AI Data/Sources/source_manifest.json`. Full audit docs: [SOURCE_LICENSE_REGISTER.md](SOURCE_LICENSE_REGISTER.md), [USAGE_PERMISSION_MATRIX.md](USAGE_PERMISSION_MATRIX.md), and [ATTRIBUTION_AND_COMPLIANCE.md](ATTRIBUTION_AND_COMPLIANCE.md).

> **Important:** Public accessibility does **not** automatically grant AI training permission. Always verify dataset-level license terms before bulk ingestion.

| Source | Official URL | Formats | License | Commercial Use | AI Training | Attribution | Cost | Reliability | Update Cadence |
|---|---|---|---|---|---|---|---|---|---|
| OpenStreetMap | https://www.openstreetmap.org/copyright | PBF, XML, Overpass JSON | ODbL 1.0 | Permitted (w/ attribution & share-alike) | Training DB = Derivative DB (ODbL SA if public); model weights = Produced Work (attribution if public) | Required | Free | High | Continuous |
| Overture Maps Places | https://docs.overturemaps.org/guides/places/ | GeoParquet (HTTP Range) | CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0 | Permitted (no ODbL share-alike on Places) | Permitted excluding flagged upstream review (`AllThePlaces`, `PinMeTo`) | Required | Free | High | Monthly |
| Wikidata | https://www.wikidata.org/wiki/Wikidata:Licensing | JSON, RDF, SPARQL | CC0 1.0 | Permitted | Permitted | Not required | Free | High | Continuous |
| Wikimedia / Wikipedia Dumps | https://dumps.wikimedia.org/ | XML, JSON, Text | CC BY-SA 4.0 | Permitted (w/ share-alike) | Legal review recommended | Required | Free | Medium-High | Monthly |
| data.gov.in | https://data.gov.in/government-open-data-license-india | CSV, JSON, XML, API | GODL - India | Permitted (w/ attribution) | Verify per dataset | Required | Free | High | Varies |
| Ministry of Tourism (India) | https://tourism.gov.in/ | HTML, PDF | NOT VERIFIED | NOT VERIFIED | Do not bulk scrape | Required | Free to view | High | Periodic |
| Maharashtra Tourism (MTDC) | https://www.maharashtratourism.gov.in/ | HTML, PDF | NOT VERIFIED | NOT VERIFIED | Do not bulk scrape | Required | Free to view | High | Periodic |
| GeoNames | https://www.geonames.org/export/ | TSV, TXT, REST API | CC BY 4.0 | Permitted (w/ attribution) | Permitted (w/ attribution) | Required | Free tier | High | Daily |
| Open-Meteo | https://open-meteo.com/en/terms | JSON API | CC BY 4.0 (data); free tier non-commercial | Paid tier required | Dynamic runtime only | Required | Free (non-commercial) | High | Hourly |
