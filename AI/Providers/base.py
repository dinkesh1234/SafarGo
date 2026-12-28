"""Abstract external AI provider adapter & Central AI Manager interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AIRequest:
    prompt: str
    destination_hint: str | None = None
    budget_tier: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AIResponse:
    provider_id: str
    text: str
    verified: bool = False
    is_fallback: bool = False
    warnings: list[str] = field(default_factory=list)


class ExternalAIProvider(ABC):
    """Contract for External AI Provider 1 & 2 (no live API calls implemented yet)."""

    provider_id: str

    @abstractmethod
    def generate(self, request: AIRequest) -> AIResponse:
        """Generate a travel-domain response for the given request."""
