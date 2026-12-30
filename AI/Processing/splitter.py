"""Deterministic hash-based train / validation / evaluation splitter (zero leakage)."""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Any

_NORM_RE = re.compile(r"[^a-z0-9]+")


def _norm_title_folded(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    cleaned = "".join(
        ch for ch in decomposed
        if not (unicodedata.combining(ch) and 0x0300 <= ord(ch) <= 0x036F)
    )
    cleaned = unicodedata.normalize("NFC", cleaned)
    return " ".join("".join(ch if (ch.isalnum() or unicodedata.category(ch).startswith("M")) else " " for ch in cleaned.lower()).split())


def _extract_coords(rec: dict[str, Any]) -> tuple[float, float] | None:
    if isinstance(rec.get("coordinates"), dict):
        lat, lon = rec["coordinates"].get("lat"), rec["coordinates"].get("lon")
    else:
        lat, lon = rec.get("latitude"), rec.get("longitude")
    if lat is None or lon is None:
        return None
    try:
        return float(lat), float(lon)
    except (TypeError, ValueError):
        return None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))


def split_dataset(
    records: list[dict[str, Any]],
    train_ratio: float = 0.70,
    validation_ratio: float = 0.15,
    group_near_duplicates: bool = False,
    near_dup_radius_km: float = 0.30,
) -> dict[str, list[dict[str, Any]]]:
    """Deterministically partition records by ID hash into train/validation/evaluation.

    When `group_near_duplicates=True`, records sharing the same normalized title + category
    within `near_dup_radius_km` are unioned into one connected group and assigned to the same
    split so near-duplicate entities never leak across train/validation/evaluation.
    """
    buckets: dict[str, list[dict[str, Any]]] = {
        "train": [],
        "validation": [],
        "evaluation": [],
    }

    val_cutoff = train_ratio + validation_ratio
    if not group_near_duplicates:
        for idx, rec in enumerate(records):
            key = str(rec.get("id") or rec.get("doc_id") or f"idx_{idx}")
            digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
            bucket_val = int(digest[:8], 16) / 0xFFFFFFFF

            if bucket_val < train_ratio:
                buckets["train"].append(rec)
            elif bucket_val < val_cutoff:
                buckets["validation"].append(rec)
            else:
                buckets["evaluation"].append(rec)
        return buckets

    n = len(records)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    cell_deg = 0.005
    grid: dict[tuple[str, str, int, int], list[tuple[int, float, float]]] = {}
    for idx, rec in enumerate(records):
        raw_title = rec.get("title") or rec.get("name_en") or rec.get("name") or ""
        norm = _norm_title_folded(str(raw_title))
        if len(norm) < 4:
            continue
        coords = _extract_coords(rec)
        if coords is None:
            continue
        lat, lon = coords
        cat = str(rec.get("category") or "")
        gx, gy = math.floor(lat / cell_deg), math.floor(lon / cell_deg)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j, olat, olon in grid.get((norm, cat, gx + dx, gy + dy), ()):
                    if _haversine_km(lat, lon, olat, olon) <= near_dup_radius_km:
                        union(idx, j)
        grid.setdefault((norm, cat, gx, gy), []).append((idx, lat, lon))

    # Assign each connected group using the lexicographically smallest member ID hash (order-independent!).
    group_min_id: dict[int, str] = {}
    for idx, rec in enumerate(records):
        root = find(idx)
        key = str(rec.get("id") or rec.get("doc_id") or f"idx_{idx}")
        if root not in group_min_id or key < group_min_id[root]:
            group_min_id[root] = key

    for idx, rec in enumerate(records):
        gkey = group_min_id[find(idx)]
        digest = hashlib.sha256(gkey.encode("utf-8")).hexdigest()
        bucket_val = int(digest[:8], 16) / 0xFFFFFFFF
        if bucket_val < train_ratio:
            buckets["train"].append(rec)
        elif bucket_val < val_cutoff:
            buckets["validation"].append(rec)
        else:
            buckets["evaluation"].append(rec)

    return buckets
