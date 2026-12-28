"""Independent Wikimedia/Wikipedia REST summary cross-source verifier.

License note: Wikipedia summaries are CC BY-SA 4.0. We NEVER overwrite CC0-1.0 Wikidata
descriptions with Wikipedia text; we record cross-source verification evidence separately
so licensing obligations stay strictly separated and auditable.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from Collectors.wikidata_collector import DEFAULT_USER_AGENT, default_http_fetch

WIKIPEDIA_SUMMARY_BASE = "https://en.wikipedia.org/api/rest_v1/page/summary/"
WIKIPEDIA_LICENSE = "CC-BY-SA-4.0"


def _title_from_enwiki_url(url: str | None) -> str | None:
    if not url or "/wiki/" not in url:
        return None
    title = url.split("/wiki/", 1)[1].split("#", 1)[0].strip()
    return urllib.parse.unquote(title) if title else None


class WikimediaCrossVerifier:
    """Cross-checks Wikidata records against independent Wikipedia REST summary metadata."""

    def __init__(
        self,
        cache_dir: Path | None = None,
        min_interval_sec: float = 0.25,
        timeout_sec: float = 15.0,
        coord_tolerance_deg: float = 0.15,
        fetcher: Callable[[str, dict[str, str], float], str] = default_http_fetch,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.cache_dir = cache_dir
        self.min_interval_sec = min_interval_sec
        self.timeout_sec = timeout_sec
        self.coord_tolerance_deg = coord_tolerance_deg
        self.fetcher = fetcher
        self.sleep_fn = sleep_fn
        self._last_ts = 0.0

    def _fetch_summary(self, title: str) -> dict[str, Any] | None:
        cache_path: Path | None = None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256(title.encode("utf-8")).hexdigest()[:24]
            cache_path = self.cache_dir / f"wp_{digest}.json"
            if cache_path.is_file():
                return json.loads(cache_path.read_text(encoding="utf-8"))

        elapsed = time.monotonic() - self._last_ts
        if self._last_ts > 0 and elapsed < self.min_interval_sec:
            self.sleep_fn(self.min_interval_sec - elapsed)

        encoded = urllib.parse.quote(title, safe="")
        url = f"{WIKIPEDIA_SUMMARY_BASE}{encoded}"
        headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
        try:
            self._last_ts = time.monotonic()
            body = self.fetcher(url, headers, self.timeout_sec)
            data = json.loads(body)
            if cache_path:
                cache_path.write_text(body, encoding="utf-8")
            return data
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            return None

    def verify_record(self, record: dict[str, Any]) -> dict[str, Any]:
        """Return updated copy of record with cross-source verification evidence if verified."""
        out = dict(record)
        sids = out.get("source_identifiers") or {}
        qid = sids.get("wikidata_qid")
        title = _title_from_enwiki_url(sids.get("enwiki_url"))
        if not qid or not title:
            return out

        summary = self._fetch_summary(title)
        if not summary:
            return out

        wp_qid = summary.get("wikibase_item")
        qid_matches = wp_qid == qid

        wp_coords = summary.get("coordinates")
        coord_check = "not_available_on_wikipedia"
        coord_ok = True
        if isinstance(wp_coords, dict) and "lat" in wp_coords and "lon" in wp_coords:
            try:
                dlat = abs(float(wp_coords["lat"]) - float(out["latitude"]))
                dlon = abs(float(wp_coords["lon"]) - float(out["longitude"]))
                coord_ok = dlat <= self.coord_tolerance_deg and dlon <= self.coord_tolerance_deg
                coord_check = "matched" if coord_ok else f"mismatch(dlat={dlat:.3f},dlon={dlon:.3f})"
            except (TypeError, ValueError):
                coord_ok = False
                coord_check = "invalid_coordinates"

        now_iso = datetime.now(timezone.utc).isoformat()
        evidence = list(out.get("verification_evidence") or [])
        evidence.append({
            "source": "wikipedia_en_rest_summary",
            "url": f"{WIKIPEDIA_SUMMARY_BASE}{urllib.parse.quote(title, safe='')}",
            "license": WIKIPEDIA_LICENSE,
            "checked_at": now_iso,
            "wikibase_item_match": qid_matches,
            "coordinate_check": coord_check,
        })
        out["verification_evidence"] = evidence
        scope = dict(out.get("license_scope") or {})
        scope["cross_source_wikipedia_summary"] = WIKIPEDIA_LICENSE
        out["license_scope"] = scope

        if qid_matches and coord_ok:
            out["verification_status"] = "CROSS_SOURCE_VERIFIED"
            out["last_verification_timestamp"] = now_iso
        else:
            out["verification_status"] = "NEEDS_REVIEW"
        return out
