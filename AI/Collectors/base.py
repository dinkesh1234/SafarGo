"""Abstract interfaces for authorized, rate-limited SafarGo data collectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CollectorResult:
    source_id: str
    records: list[dict[str, Any]]
    collected_at: str
    license: str
    warnings: list[str] = field(default_factory=list)


class BaseCollector(ABC):
    """Contract for future authorized open-data collectors (OSM, Wikidata, GeoNames, etc.)."""

    source_id: str
    license: str

    @abstractmethod
    def collect(self, region: str = "Maharashtra, India", limit: int = 100) -> CollectorResult:
        """Fetch records from an authorized source without bypassing terms or rate limits."""
