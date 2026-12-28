"""Canonical regional storage paths, atomic file replacement, SHA-256 checksums & manifest history.

Standardizes filenames inside geographical folders (<Stage>/<Country>/<State>/) so future
states and countries never accumulate `_latest`, `_final`, `_new`, or versioned duplicate files.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Config.paths import AIDataPaths


@dataclass(frozen=True)
class CanonicalRegionPaths:
    country: str
    state: str
    raw_dir: Path
    cleaned_dir: Path
    by_district_dir: Path
    verified_dir: Path
    knowledge_dir: Path
    training_dir: Path
    validation_dir: Path
    evaluation_dir: Path
    quarantine_dir: Path
    metadata_dir: Path
    cache_dir: Path

    @property
    def master_jsonl(self) -> Path:
        return self.cleaned_dir / "master_entities.jsonl"

    @property
    def master_csv(self) -> Path:
        return self.cleaned_dir / "master_entities.csv"

    @property
    def verified_jsonl(self) -> Path:
        return self.verified_dir / "verified_entities.jsonl"

    @property
    def knowledge_jsonl(self) -> Path:
        return self.knowledge_dir / "knowledge.jsonl"

    @property
    def train_jsonl(self) -> Path:
        return self.training_dir / "train.jsonl"

    @property
    def validation_jsonl(self) -> Path:
        return self.validation_dir / "validation.jsonl"

    @property
    def evaluation_jsonl(self) -> Path:
        return self.evaluation_dir / "evaluation.jsonl"

    @property
    def quarantined_jsonl(self) -> Path:
        return self.quarantine_dir / "quarantined.jsonl"

    @property
    def audit_report_json(self) -> Path:
        return self.metadata_dir / "audit_report.json"

    @property
    def manifest_json(self) -> Path:
        return self.metadata_dir / "dataset_manifest.json"

    @property
    def checkpoint_json(self) -> Path:
        return self.metadata_dir / "checkpoint.json"

    def raw_file(self, source_name: str) -> Path:
        return self.raw_dir / f"{source_name}_raw.jsonl"

    @classmethod
    def for_region(cls, data_paths: AIDataPaths, country: str, state: str) -> "CanonicalRegionPaths":
        rel = Path(country) / state
        return cls(
            country=country,
            state=state,
            raw_dir=data_paths.raw / rel,
            cleaned_dir=data_paths.cleaned / rel,
            by_district_dir=data_paths.cleaned / rel / "by_district",
            verified_dir=data_paths.verified / rel,
            knowledge_dir=data_paths.knowledge / rel,
            training_dir=data_paths.training / rel,
            validation_dir=data_paths.validation / rel,
            evaluation_dir=data_paths.evaluation / rel,
            quarantine_dir=data_paths.quarantine / rel,
            metadata_dir=data_paths.metadata / rel,
            cache_dir=data_paths.metadata / rel / "cache",
        )

    def ensure_dirs(self) -> None:
        for d in (
            self.raw_dir,
            self.cleaned_dir,
            self.by_district_dir,
            self.verified_dir,
            self.knowledge_dir,
            self.training_dir,
            self.validation_dir,
            self.evaluation_dir,
            self.quarantine_dir,
            self.metadata_dir,
            self.cache_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(256 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def atomic_write_text(path: Path, content: str, encoding: str = "utf-8") -> int:
    """Atomically write text file using temp file + os.replace (no partial writes)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(content, encoding=encoding)
    os.replace(tmp, path)
    return path.stat().st_size


def atomic_write_jsonl(path: Path, records: list[dict[str, Any]]) -> int:
    """Atomically write JSONL file using temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    os.replace(tmp, path)
    return path.stat().st_size


def update_dataset_manifest(
    region_paths: CanonicalRegionPaths,
    dataset_version: str,
    tracked_files: list[Path],
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Record SHA-256 checksums, sizes, and version history in dataset_manifest.json."""
    existing_history: list[dict[str, Any]] = []
    if region_paths.manifest_json.is_file():
        try:
            prev = json.loads(region_paths.manifest_json.read_text(encoding="utf-8"))
            existing_history = list(prev.get("version_history") or [])
        except json.JSONDecodeError:
            existing_history = []

    files_meta: dict[str, dict[str, Any]] = {}
    for fpath in tracked_files:
        if fpath.is_file():
            files_meta[fpath.name] = {
                "size_bytes": fpath.stat().st_size,
                "sha256": sha256_file(fpath),
            }

    now_iso = datetime.now(timezone.utc).isoformat()
    entry = {
        "version": dataset_version,
        "updated_at": now_iso,
        "summary": summary,
    }
    existing_history.append(entry)
    # Keep bounded history (last 20 runs)
    existing_history = existing_history[-20:]

    manifest = {
        "region": f"{region_paths.state}, {region_paths.country}",
        "current_version": dataset_version,
        "updated_at": now_iso,
        "files": files_meta,
        "version_history": existing_history,
    }
    atomic_write_text(region_paths.manifest_json, json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest
