# Multilingual Schema Migration Requirements (`v2.0.0` -> `v3.0.0`)

**Status:** `PROPOSED` (current datasets remain strictly on `schema_version: "2.0.0"` with zero breaking changes).

## 1. Current Limitation in `v2.0.0`

`AI Data/Schemas/regional_destination.schema.json` (`v2.0.0`) defines hardcoded per-language columns for only four languages:

- `name_en`
- `name_mr` (Marathi)
- `name_gu` (Gujarati)
- `name_hi` (Hindi)

This does not scale cleanly to India's 22 scheduled languages (Telugu `te`, Kannada `kn`, Tamil `ta`, Odia `or`, Bengali `bn`, Malayalam `ml`, etc.) or international locales.

## 2. Interim Zero-Breaking Preservation Strategy (Active)

Until `v3.0.0` is approved and rolled out across all states:

- Native-language names (`te`, `kn`, `ta`, `ml`, `or`, `bn`) collected from **Wikidata** (`rdfs:label`), **OpenStreetMap** (`name:<lang>`), **GeoNames** (`alternatenames`), and **Overture Maps** (`names.common`) are preserved inside the existing `alternative_names: string[]` array.
- `name_en`, `name_mr`, `name_gu`, and `name_hi` remain unchanged, passing strict `v2.0.0` JSON Schema validation.
- Diacritic folding in `Processing/splitter.py` and `Scripts/finalize_region.py` strips combining marks **only** in the Latin combining block (`U+0300–U+036F`), preserving Indic vowel signs and viramas (Unicode `Mn`/`Mc` categories) so Kannada, Tamil, and Telugu titles never collapse falsely during deduplication or split grouping.

## 3. Recommended `v3.0.0` Schema Design

Add an open, BCP-47-keyed map while keeping existing top-level fields for one deprecation cycle:

```json
{
  "schema_version": "3.0.0",
  "name": "Brihadisvara Temple",
  "name_en": "Brihadisvara Temple",
  "localized_names": {
    "en": "Brihadisvara Temple",
    "ta": "பெருவுடையார் கோயில்",
    "hi": "बृहदीश्वर मंदिर"
  },
  "localized_names_provenance": {
    "ta": { "source": "wikidata", "license": "CC0-1.0" },
    "hi": { "source": "openstreetmap", "license": "ODbL-1.0" }
  },
  "localized_descriptions": {
    "en": "11th-century Chola temple in Thanjavur, Tamil Nadu."
  },
  "alternative_names": ["Peruvudaiyar Kovil", "Rajarajeswaram"]
}
```

### Design Options Considered
1. **Recommended — `localized_names: Record<bcp47, string>` (+ optional `localized_names_provenance`):** Scales to any Indian or global language without schema edits, keeps ODbL vs CC0 license tracking explicit per language label, and makes RAG indexing trivial.
2. **Alternative — adding `name_te`, `name_kn`, `name_ta`, ... top-level columns:** Rejected because every new state/country would require schema bumps, sparse CSV columns (mostly `100%` null outside one state), and code churn.

## 4. Migration Requirements Checklist

1. **Schema:** Publish `regional_destination.v3.schema.json` alongside `v2.0.0` (do not overwrite `v2.0.0`).
2. **Collectors (`AI/Collectors/`):**
   - `wikidata_collector.py`: return `localized_names` dict directly from `itemLabelEn`, `itemLabelHi`, `itemLabelLocal` (`local_lang`).
   - `osm_collector.py`: extract all `name:<iso>` tags matching a configurable allow-list into `localized_names` with `ODbL-1.0` provenance.
   - `geonames_collector.py`: detect Unicode script blocks (`\u0C00-\u0C7F` Telugu, `\u0C80-\u0CFF` Kannada, `\u0B80-\u0BFF` Tamil, `\u0B00-\u0B7F` Odia, `\u0980-\u09FF` Bengali, `\u0D00-\u0D7F` Malayalam) alongside Devanagari/Gujarati.
   - `overture_collector.py`: retain `names.common` language keys verbatim (excluding non-language noise tags).
3. **Pipeline & Verifier (`AI/Processing/`):**
   - `massive_pipeline.py`: merge `localized_names` without overwriting higher-priority sources; record per-language license scope.
   - `regional_verifier.py`: generalize `extract_embedded_scripts()` and `name_gu`/`name_hi` enrichment counters to arbitrary BCP-47 keys.
   - **Unicode-safe quality scoring:** update `score_regional_quality()` so having a native `localized_names[local_lang]` scores identically for every state (currently only `name_mr` or `name_gu` receive the +10 regional-name bonus).
4. **Exports & Splits:**
   - `knowledge.jsonl`: replace hardcoded `names: {en, mr, gu, hi}` with `names: localized_names`.
   - `master_entities.csv`: add `local_lang` and `name_local` columns (avoiding 22 sparse columns).
   - `splitter.py`: keep script-safe normalization for near-duplicate grouping.
5. **Backfill & Verification:**
   - Deterministically migrate already-finalized states by reading cached raw JSONLs + `alternative_names` (do **not** guess or machine-translate missing names).
   - Re-run verification, double-run full test suite, and refresh every state's `dataset_manifest.json` SHA-256 checksums.

## 5. Additional Legally Authorized Open-Data Sources (Karnataka & Tamil Nadu Research)

| Source | Scope | License | Status in SafarGo | Notes |
|---|---|---|---|---|
| Karnataka Open Data Portal (`karnataka.data.gov.in`) | Karnataka districts, heritage/tourism stats & directories | GODL-India | `PLANNED` (requires free OGD API key / per-dataset check) | Verify AI-training compatibility per dataset before bulk ingestion. |
| Tamil Nadu Open Data Portal (`tn.data.gov.in`) | Tamil Nadu monuments, tourism directories & arrivals | GODL-India | `PLANNED` (requires free OGD API key / per-dataset check) | Verify AI-training compatibility per dataset before bulk ingestion. |
| Open Government Data Platform India (`data.gov.in`) | National ASI/heritage/transport tables | GODL-India | `PLANNED` (requires free API key) | Do not scrape HTML pages; use official CSV/JSON/API exports only. |
| Overture Maps Foundation Places | All KA & TN POIs (food, stay, religious, transport, nature) | CDLA-Permissive-2.0 / Apache-2.0 | `ACTIVE_COLLECTED` | Zero PII projection (`emails`, `phones`, `socials` excluded). |
| OpenStreetMap (Overpass API) | All KA & TN POIs + `admin_level=5` district boundaries | ODbL-1.0 | `ACTIVE_COLLECTED` | License-separated from CC0/CC-BY fields. |
| Wikidata SPARQL + Wikipedia REST | Flagship heritage, temples, parks, beaches, multilingual names | CC0-1.0 / CC-BY-SA-4.0 (evidence) | `ACTIVE_COLLECTED` | Wikipedia used strictly as verification evidence, never overwrites CC0. |
| GeoNames (`IN.zip`) | Features, peaks, lakes, rivers, rail/bus/airports, towns | CC-BY-4.0 | `ACTIVE_COLLECTED` | Filtered strictly by `admin1` (`19`=KA, `25`=TN) and travel feature codes. |
| OurAirports (`airports.csv`) | Airports, airfields, helipads | Public-Domain | `ACTIVE_COLLECTED` | Filtered strictly to `IN-KA` (33) and `IN-TN` (32). |
| Karnataka / Tamil Nadu Tourism Portals | Reference browsing only | `NOT_VERIFIED` | `BLOCKED_UNVERIFIED_LICENSE` | Never bulk scraped. |
