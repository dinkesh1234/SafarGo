# SafarGo Dataset Freeze Specification — `v3.0.0`

**Freeze Date:** December 31, 2026  
**Baseline Git Commit:** `d1b2794178d237dd7556cca59e1bde67fec59e28`  
**Readiness Classification:** **`READY WITH DOCUMENTED LIMITATIONS`** (approved for controlled college-project development)  
**External Service Cost:** `$0.00` (free / open-licensed tools and datasets only)

## 1. Frozen Dataset Baseline (`v3.0.0`)

- **Geographic Scope:** All **28 Indian states** (**740 / 740** configured official districts; Arunachal Pradesh includes 27 LGD districts + Itanagar Capital Complex). **8 Union Territories** are intentionally excluded from this freeze.
- **Canonical Entities (`v3.0.0` schema):** `1,064,483`
- **Immutable Raw Records (`AI Data/Raw/`):** `1,125,766` across `140` SHA-256-locked files (`0` modifications)
- **Duplicates Merged (reversible `loser_snapshot` trail):** `7,662` (`5,973` spatial, `1,462` same-address, `203` exact ID, `24` duplicate source ID)
- **Quarantined Records (all stages):** `12,947` (`1,076,879 − 4,734 − 7,662 = 1,064,483`)
- **Independently Cross-Source Verified:** `92,276` (`8.67%`; `611` non-independent records downgraded, `3,052` newly corroborated)
- **RAG-Eligible Records:** `1,064,483` (enforced per record via `legal_eligibility` and attribution rules)
- **Candidate Permissive ML-Training Records:** `802,750` (`Verified/India/_exports/permissive_non_odbl.jsonl` and `Training|Validation|Evaluation/India/_ml_permissive/`)
- **Leakage-Free Nationwide Splits:** `745,291` train / `159,230` validation / `159,962` evaluation (`0` canonical ID or `≤300 m` cross-split leaks)
- **Retained Coordinate Conflicts:** `0`
- **Unmapped Records:** `246` (border, ridge, coastal, or marine locations preserved honestly without forced assignment)

## 2. Verification & Integrity Summary

- **Double Independent Quality Audit:** Pass 1 (`553.23s`) and Pass 2 (`539.02s`) produced identical outputs with **`32/32` hard checks = `0`**.
- **Manifests & Backups:** All `28/28` state `dataset_manifest.json` SHA-256 checksums intact (`0` errors); `140/140` `Raw/` files intact (`0` errors); `4,879` backed-up files (`5.84 GB`) verified in `AI Data/Metadata/_master_audit_backup_20261230/backup_sha256_manifest.json`.
- **AI Unit Tests:** `93/93` passed twice (`run1=0`, `run2=0`).
- **Local Storage Preservation:** Live `AI Data/` = `16.64 GB` (state dirs: `12,721.1 MB`); backup = `5.84 GB`; total local = `22.48 GB`. All bulk datasets, caches, reports, and backups remain **strictly local** and excluded from Git via `AI Data/.gitignore`. Only lightweight schemas, source manifests, audit scripts, tests, and documentation are tracked in Git.

## 3. Known Limitations

1. **Cross-Source Corroboration Coverage:** Only `92,276 / 1,064,483` (`8.67%`) records have independent cross-source corroboration. Remaining records are honestly labeled single-source (`GEOGRAPHICALLY_VALIDATED` or `SCHEMA_VALIDATED`). Six states lack cached `osm_*_places_bulk.json` dumps (`Goa`, `Haryana`, `Himachal Pradesh`, `Kerala`, `Punjab`, `Uttarakhand`).
2. **Unmapped Border/Coastal Locations:** `246` records remain unmapped where simplified boundary polygons are ambiguous or span interstate borders.
3. **Sparse Optional Fields:** `elevation_m` is missing in `95.1%` of records and `official_website` in `75.7%` of records. Values are never fabricated.
4. **Live Status Not Probed:** Real-time operating status, ticket prices, timings, and seasonal closures are not verified in this static knowledge freeze.
5. **Regional Coverage Gap:** The `8` Indian Union Territories have not yet been collected.
6. **Legal Review Boundaries:** Qualified legal counsel sign-off is recommended before public commercial redistribution or public model-weight release regarding ODbL-1.0 derivative-database/model-weights boundaries and upstream `AllThePlaces` / `PinMeTo` contributor terms.

## 4. Usage Restrictions & Governance

- **Controlled Academic / Project Use Only** pending legal review for any commercial launch or public redistribution.
- **License Segregation:**
  - Use `permissive_non_odbl.jsonl` / `_ml_permissive/` for non-share-alike ML training experiments (strictly excludes `ODbL-1.0`, `MULTI_SOURCE_SEPARATED`, `AllThePlaces`, `PinMeTo`, `UNKNOWN`, `CC-BY-SA`, and low-trust statuses).
  - Preserve mandatory attribution notices listed in [ATTRIBUTION_AND_COMPLIANCE.md](ATTRIBUTION_AND_COMPLIANCE.md), [SOURCE_LICENSE_REGISTER.md](SOURCE_LICENSE_REGISTER.md), and [USAGE_PERMISSION_MATRIX.md](USAGE_PERMISSION_MATRIX.md).
- **No Unapproved Data Operations:** Do not bulk-scrape tourism portals, upload private user data or full datasets to external AI APIs, commit bulk data files to Git, or overwrite immutable `Raw/` source snapshots.
- **No Model Training / Deployment in Freeze:** This freeze marks the dataset ready for controlled downstream engineering only; model training, embedding generation, and deployment are separate tracked phases.
