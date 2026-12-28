"""Transparent data quality scoring (0-100) for travel dataset records."""

from __future__ import annotations

from typing import Any


def score_record_quality(record: dict[str, Any]) -> tuple[int, str]:
    """Return (score_0_to_100, quality_status)."""
    score = 0

    if len(str(record.get("name", "")).strip()) >= 2:
        score += 15
    desc_len = len(str(record.get("description", "")).strip())
    if desc_len >= 40:
        score += 20
    elif desc_len >= 10:
        score += 10

    geo = record.get("geography") if isinstance(record.get("geography"), dict) else {}
    if geo.get("country"):
        score += 10
    if geo.get("state"):
        score += 5
    if geo.get("city") or geo.get("district"):
        score += 5

    coords = record.get("coordinates") if isinstance(record.get("coordinates"), dict) else {}
    if isinstance(coords.get("lat"), (int, float)) and isinstance(coords.get("lon"), (int, float)):
        score += 15

    if record.get("source_name") and record.get("source_url"):
        score += 10
    if record.get("license"):
        score += 10
    if record.get("tags"):
        score += 5
    if record.get("last_verified_date"):
        score += 5

    if score >= 80:
        status = "high"
    elif score >= 60:
        status = "medium"
    else:
        status = "low"

    return score, status
