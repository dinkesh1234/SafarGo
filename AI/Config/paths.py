"""Configurable dataset paths for SafarGo AI (no hardcoded machine paths)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = AI_ROOT.parent


def resolve_ai_data_root(override: str | Path | None = None) -> Path:
    """Resolve the independent AI Data directory using override, env var, or repo default."""
    if override is not None:
        return Path(override).expanduser().resolve()
    env_path = os.environ.get("SAFARGO_AI_DATA_DIR", "").strip()
    if env_path:
        return Path(env_path).expanduser().resolve()
    return (REPO_ROOT / "AI Data").resolve()


@dataclass(frozen=True)
class AIDataPaths:
    root: Path
    raw: Path
    cleaned: Path
    verified: Path
    training: Path
    validation: Path
    evaluation: Path
    knowledge: Path
    metadata: Path
    sources: Path
    schemas: Path
    quarantine: Path

    @classmethod
    def from_root(cls, override: str | Path | None = None) -> "AIDataPaths":
        root = resolve_ai_data_root(override)
        return cls(
            root=root,
            raw=root / "Raw",
            cleaned=root / "Cleaned",
            verified=root / "Verified",
            training=root / "Training",
            validation=root / "Validation",
            evaluation=root / "Evaluation",
            knowledge=root / "Knowledge",
            metadata=root / "Metadata",
            sources=root / "Sources",
            schemas=root / "Schemas",
            quarantine=root / "Quarantine",
        )

    def ensure_dirs(self) -> None:
        for field_name in (
            "raw",
            "cleaned",
            "verified",
            "training",
            "validation",
            "evaluation",
            "knowledge",
            "metadata",
            "sources",
            "schemas",
            "quarantine",
        ):
            getattr(self, field_name).mkdir(parents=True, exist_ok=True)

    def regional_paths(self, country: str = "India", state: str = "Maharashtra") -> dict[str, Path]:
        """Return region-scoped subdirectories inside AI Data/ for scalable global expansion."""
        rel = Path(country) / state
        return {
            "raw": self.raw / rel,
            "cleaned": self.cleaned / rel,
            "verified": self.verified / rel,
            "knowledge": self.knowledge / rel,
            "metadata": self.metadata / rel,
            "quarantine": self.quarantine / rel,
            "cache": self.metadata / rel / "cache",
        }

    def ensure_regional_dirs(self, country: str = "India", state: str = "Maharashtra") -> dict[str, Path]:
        self.ensure_dirs()
        dirs = self.regional_paths(country=country, state=state)
        for path in dirs.values():
            path.mkdir(parents=True, exist_ok=True)
        return dirs
