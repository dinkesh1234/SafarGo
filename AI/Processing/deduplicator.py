"""Deterministic duplicate detection using ID, normalized name, and coordinate proximity."""

from __future__ import annotations

from typing import Any


def _coords_close(a: dict[str, Any], b: dict[str, Any], tol: float) -> bool:
    try:
        return (
            abs(float(a["lat"]) - float(b["lat"])) <= tol
            and abs(float(a["lon"]) - float(b["lon"])) <= tol
        )
    except (KeyError, TypeError, ValueError):
        return False


def deduplicate_records(
    records: list[dict[str, Any]],
    coordinate_tolerance_deg: float = 0.005,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split records into (unique, duplicates) using ID or (normalized name + proximity)."""
    unique: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    by_name: dict[str, list[dict[str, Any]]] = {}

    for rec in records:
        rec_id = str(rec.get("id", "")).strip().lower()
        name_key = str(rec.get("name", "")).strip().lower()
        coords = rec.get("coordinates") if isinstance(rec.get("coordinates"), dict) else {}

        is_dup = False
        if rec_id and rec_id in seen_ids:
            is_dup = True
        elif name_key and coords and name_key in by_name:
            for existing in by_name[name_key]:
                ex_coords = existing.get("coordinates") if isinstance(existing.get("coordinates"), dict) else {}
                if ex_coords and _coords_close(coords, ex_coords, coordinate_tolerance_deg):
                    is_dup = True
                    break

        if is_dup:
            duplicates.append(rec)
            continue

        if rec_id:
            seen_ids.add(rec_id)
        if name_key:
            by_name.setdefault(name_key, []).append(rec)
        unique.append(rec)

    return unique, duplicates
