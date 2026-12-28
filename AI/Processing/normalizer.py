"""Data normalization and missing-value handling for SafarGo travel records."""

from __future__ import annotations

import copy
import re
from typing import Any

_WHITESPACE_RE = re.compile(r"\s+")


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return _WHITESPACE_RE.sub(" ", value).strip()


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    """Normalize whitespace, casing, coordinates, tags, and safe missing defaults."""
    out = copy.deepcopy(record)

    for text_field in ("id", "name", "description", "source_name", "source_url", "license"):
        if text_field in out and isinstance(out[text_field], str):
            out[text_field] = _clean_text(out[text_field])

    if "category" in out and isinstance(out["category"], str):
        out["category"] = _clean_text(out["category"]).lower().replace(" ", "_")

    geo = out.get("geography")
    if isinstance(geo, dict):
        for gkey in ("country", "state", "district", "city"):
            if gkey in geo and geo[gkey] is not None:
                cleaned = _clean_text(geo[gkey])
                if cleaned:
                    geo[gkey] = cleaned
                else:
                    geo.pop(gkey, None)

    coords = out.get("coordinates")
    if isinstance(coords, dict):
        for ckey in ("lat", "lon"):
            if ckey in coords and isinstance(coords[ckey], (int, float)) and not isinstance(coords[ckey], bool):
                coords[ckey] = round(float(coords[ckey]), 6)

    if "tags" in out and isinstance(out["tags"], list):
        seen: set[str] = set()
        normalized_tags: list[str] = []
        for tag in out["tags"]:
            t = _clean_text(tag).lower()
            if t and t not in seen:
                seen.add(t)
                normalized_tags.append(t)
        out["tags"] = normalized_tags
    else:
        out.setdefault("tags", [])

    out.setdefault("last_verified_date", None)
    return out
