# SafarGo Independent Travel Datasets (`AI Data/`)

This directory stores **datasets, schemas, source manifests, and pipeline metadata** completely independent of operational Firebase/Firestore records.

All AI source code and processing scripts live in `../AI/`.

## Directory Responsibilities
| Directory | Purpose | Version Controlled? |
|---|---|---|
| `Raw/` | Unmodified snapshots from authorized free/open sources | No (gitignored) |
| `Cleaned/` | Normalized, deduplicated, PII-filtered records | No (gitignored) |
| `Verified/` | Human- or rule-verified permanent travel knowledge | No (gitignored) |
| `Training/` | Deterministic ML/LLM training splits | No (gitignored) |
| `Validation/` | Hyperparameter tuning & validation splits | No (gitignored) |
| `Evaluation/` | Held-out evaluation benchmark splits | No (gitignored) |
| `Knowledge/` | RAG chunk/index artifacts | No (gitignored) |
| `Metadata/` | Pipeline run stats, manifests, lineage logs | No (gitignored) |
| `Sources/` | Authorized source registry (`source_manifest.json`) | **Yes** |
| `Schemas/` | Versioned JSON Schemas for permanent & dynamic records | **Yes** |
| `Quarantine/` | Invalid, duplicate, or privacy-flagged records awaiting review | No (gitignored) |

## Privacy Rules
Never store passwords, API keys, auth tokens, personal contacts, private bookings, payment details, private user locations, or any PII in `AI Data/`.
