"""Pure-Python point-in-polygon (ray casting) district boundary resolver.

Uses open ADM2 administrative polygons (e.g., geoBoundaries CC BY 4.0) with bbox prefiltering
so every coordinate is validated against actual Maharashtra district polygons, not just a box.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


Ring = list[tuple[float, float]]  # (lon, lat)
Polygon = list[Ring]  # [outer, hole1, ...]


@dataclass(frozen=True)
class DistrictPolygon:
    official_name: str
    division: str
    raw_name: str
    min_lon: float
    max_lon: float
    min_lat: float
    max_lat: float
    polygons: list[Polygon]


def _point_in_ring(lon: float, lat: float, ring: Ring) -> bool:
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        intersects = ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-18) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _point_in_polygon(lon: float, lat: float, polygon: Polygon) -> bool:
    if not polygon or not _point_in_ring(lon, lat, polygon[0]):
        return False
    for hole in polygon[1:]:
        if _point_in_ring(lon, lat, hole):
            return False
    return True


def _extract_polygons(geometry: dict[str, Any]) -> list[Polygon]:
    gtype = geometry.get("type")
    coords = geometry.get("coordinates") or []
    result: list[Polygon] = []
    if gtype == "Polygon":
        result.append([[(float(p[0]), float(p[1])) for p in ring] for ring in coords])
    elif gtype == "MultiPolygon":
        for poly in coords:
            result.append([[(float(p[0]), float(p[1])) for p in ring] for ring in poly])
    return result


class MaharashtraBoundaryIndex:
    """Fast in-memory point-in-polygon index for all 36 Maharashtra districts."""

    def __init__(self, districts: list[DistrictPolygon]) -> None:
        self.districts = districts

    @classmethod
    def from_geojson(
        cls,
        geojson_path: Path,
        alias_map: dict[str, tuple[str, str]],
    ) -> "MaharashtraBoundaryIndex":
        data = json.loads(geojson_path.read_text(encoding="utf-8"))
        entries: list[DistrictPolygon] = []
        for feat in data.get("features", []):
            props = feat.get("properties") or {}
            raw_name = str(
                props.get("shapeName")
                or props.get("district")
                or props.get("NAME_2")
                or props.get("name")
                or ""
            ).strip()
            if not raw_name:
                continue
            hit = alias_map.get(raw_name.lower())
            if hit is None:
                continue
            official, division = hit
            polys = _extract_polygons(feat.get("geometry") or {})
            if not polys:
                continue
            lons = [pt[0] for poly in polys for pt in poly[0]]
            lats = [pt[1] for poly in polys for pt in poly[0]]
            entries.append(
                DistrictPolygon(
                    official_name=official,
                    division=division,
                    raw_name=raw_name,
                    min_lon=min(lons),
                    max_lon=max(lons),
                    min_lat=min(lats),
                    max_lat=max(lats),
                    polygons=polys,
                )
            )
        return cls(entries)

    def lookup(self, lat: float, lon: float) -> tuple[str, str] | None:
        """Return (official_district, division) if (lat, lon) falls inside a Maharashtra polygon."""
        for dist in self.districts:
            if not (dist.min_lat <= lat <= dist.max_lat and dist.min_lon <= lon <= dist.max_lon):
                continue
            for poly in dist.polygons:
                if _point_in_polygon(lon, lat, poly):
                    return (dist.official_name, dist.division)
        return None


# Reusable region-agnostic alias (preserves MaharashtraBoundaryIndex for backwards compatibility)
RegionBoundaryIndex = MaharashtraBoundaryIndex
