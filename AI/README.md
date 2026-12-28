# SafarGo AI & Independent Travel Intelligence (`AI/`)

This directory contains SafarGo's **source code, data processing pipeline, provider interfaces, evaluation plans, and documentation** for the independent travel intelligence system.

All datasets live separately inside `../AI Data/`. Existing briefing-derived module docs (`AI_*.md`) are preserved unchanged.

## Target Architecture (Planned)
- **50%** SafarGo-owned travel intelligence & ML (target)
- **25%** External AI Provider 1 (target)
- **25%** External AI Provider 2 (target)
- Central AI Manager for orchestration, verification, and fallback.

> **Current Status:** Infrastructure and pure-Python data processing foundation only. **No ML model is trained and no external AI provider is live yet.**

## Directory Structure
- `Collectors/` — Abstract data collector interfaces
- `Processing/` — Schema validation, normalization, deduplication, privacy filtering, quality scoring, splitting, and pipeline orchestration
- `Knowledge/` — Future RAG / travel knowledge base
- `Models/` — Future open-weight model & fine-tuning assets (weights gitignored)
- `Agents/` — Future travel agent orchestration
- `Services/` — Future backend AI service boundary
- `Providers/` — Abstract external AI provider adapters & orchestrator contract
- `Evaluation/` — Future accuracy & hallucination evaluation harness
- `Config/` — Configurable dataset paths (`SAFARGO_AI_DATA_DIR`) & pipeline settings
- `Scripts/` — CLI entrypoints (`run_pipeline.py`)
- `Tests/` — `unittest` suite & clearly labeled **synthetic** fixtures
- `docs/` — Phase 4+ architecture plan & verified data source licensing matrix

## Running Tests
```powershell
python -m unittest discover -s "AI/Tests" -v
```
