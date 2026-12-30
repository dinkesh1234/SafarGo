"""Reusable, rate-limited, cached & checkpointed Wikidata SPARQL collector for SafarGo.

Expands cleanly from Maharashtra -> all Indian states -> India -> global via region config JSON.
Source license: CC0 1.0 Public Domain Dedication (https://www.wikidata.org/wiki/Wikidata:Licensing).
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from Collectors.base import BaseCollector, CollectorResult

WIKIDATA_SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
WIKIDATA_LICENSE = "CC0-1.0"
DEFAULT_USER_AGENT = (
    "SafarGoTravelCollector/1.0 "
    "(open-data travel research; https://github.com/dinkesh1234/Mega-Project)"
)


def parse_wkt_point(wkt: str) -> tuple[float, float] | None:
    """Parse Wikidata WKT 'Point(lon lat)' into (lat, lon)."""
    if not isinstance(wkt, str):
        return None
    text = wkt.strip()
    if not text.upper().startswith("POINT(") or not text.endswith(")"):
        return None
    parts = text[6:-1].strip().split()
    if len(parts) != 2:
        return None
    try:
        lon = float(parts[0])
        lat = float(parts[1])
    except ValueError:
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    return (round(lat, 6), round(lon, 6))


@dataclass
class RetryConfig:
    timeout_sec: float = 45.0
    max_retries: int = 3
    backoff_base_sec: float = 1.5
    min_interval_sec: float = 1.1


@dataclass
class CollectionStats:
    queries_executed: int = 0
    cache_hits: int = 0
    retries: int = 0
    errors: list[str] = field(default_factory=list)
    started_at: str = ""
    finished_at: str = ""


HttpFetcher = Callable[[str, dict[str, str], float], str]


def default_http_fetch(url: str, headers: dict[str, str], timeout_sec: float) -> str:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        return resp.read().decode("utf-8")


def _extract_value(binding: dict[str, Any], key: str) -> str | None:
    val = binding.get(key, {}).get("value")
    if isinstance(val, str):
        stripped = val.strip()
        return stripped if stripped else None
    return None


def _extract_qid(uri: str | None) -> str | None:
    if not uri:
        return None
    tail = uri.rsplit("/", 1)[-1].strip()
    return tail if tail.startswith("Q") else None


def _clean_label(value: str | None, qid: str | None = None) -> str | None:
    if not value:
        return None
    if qid and value == qid:
        return None
    # Skip Wikidata auto-fallback Q-ID strings like "Q123456"
    if value.startswith("Q") and value[1:].isdigit():
        return None
    return value


def build_category_sparql(
    state_qid: str,
    class_qids: list[str],
    limit: int = 120,
    offset: int = 0,
    district_qid: str | None = None,
    local_lang: str = "mr",
) -> str:
    """Build a fast bounded-hop SPARQL query for a region/district & Wikidata class Q-IDs."""
    values_clause = " ".join(f"wd:{q}" for q in class_qids)
    region_clause = (
        f"{{ ?item wdt:P131 wd:{district_qid} . }} UNION {{ ?item wdt:P131/wdt:P131 wd:{district_qid} . }}"
        if district_qid
        else f"{{ ?item wdt:P131 wd:{state_qid} . }} UNION {{ ?item wdt:P131/wdt:P131 wd:{state_qid} . }} UNION {{ ?item wdt:P131/wdt:P131/wdt:P131 wd:{state_qid} . }}"
    )
    local_opt = (
        f'OPTIONAL {{ ?item rdfs:label ?itemLabelLocal FILTER(LANG(?itemLabelLocal) = "{local_lang}") }}'
        if local_lang and local_lang != "mr"
        else 'OPTIONAL { ?item rdfs:label ?itemLabelMr FILTER(LANG(?itemLabelMr) = "mr") }'
    )
    local_sel = "?itemLabelLocal" if local_lang and local_lang != "mr" else "?itemLabelMr"
    return f"""
SELECT DISTINCT ?item ?itemLabelEn {local_sel} ?itemLabelHi ?descEn
       ?coord ?admin ?adminLabel ?elevation ?website ?articleEn ?typeClass
WHERE {{
  VALUES ?typeClass {{ {values_clause} }}
  ?item wdt:P31 ?typeClass .
  {region_clause}
  ?item wdt:P625 ?coord .
  OPTIONAL {{ ?item rdfs:label ?itemLabelEn FILTER(LANG(?itemLabelEn) = "en") }}
  {local_opt}
  OPTIONAL {{ ?item rdfs:label ?itemLabelHi FILTER(LANG(?itemLabelHi) = "hi") }}
  OPTIONAL {{ ?item schema:description ?descEn FILTER(LANG(?descEn) = "en") }}
  OPTIONAL {{ ?item wdt:P131 ?admin . ?admin rdfs:label ?adminLabel FILTER(LANG(?adminLabel) = "en") }}
  OPTIONAL {{ ?item wdt:P2044 ?elevation }}
  OPTIONAL {{ ?item wdt:P856 ?website }}
  OPTIONAL {{
    ?articleEn schema:about ?item ;
               schema:isPartOf <https://en.wikipedia.org/> .
  }}
}}
LIMIT {int(limit)}
OFFSET {int(offset)}
""".strip()


def build_district_discovery_sparql(
    district_qid: str,
    class_qids: list[str],
    limit: int = 35,
    local_lang: str = "mr",
) -> str:
    """Fast bounded-hop district SPARQL query for balanced coverage across all districts."""
    values_clause = " ".join(f"wd:{q}" for q in class_qids)
    local_opt = (
        f'OPTIONAL {{ ?item rdfs:label ?itemLabelLocal FILTER(LANG(?itemLabelLocal) = "{local_lang}") }}'
        if local_lang and local_lang != "mr"
        else 'OPTIONAL { ?item rdfs:label ?itemLabelMr FILTER(LANG(?itemLabelMr) = "mr") }'
    )
    local_sel = "?itemLabelLocal" if local_lang and local_lang != "mr" else "?itemLabelMr"
    return f"""
SELECT DISTINCT ?item ?itemLabelEn {local_sel} ?itemLabelHi ?descEn
       ?coord ?admin ?adminLabel ?elevation ?website ?articleEn ?typeClass
WHERE {{
  VALUES ?typeClass {{ {values_clause} }}
  ?item wdt:P31 ?typeClass .
  {{ ?item wdt:P131 wd:{district_qid} . }} UNION {{ ?item wdt:P131/wdt:P131 wd:{district_qid} . }}
  ?item wdt:P625 ?coord .
  OPTIONAL {{ ?item rdfs:label ?itemLabelEn FILTER(LANG(?itemLabelEn) = "en") }}
  {local_opt}
  OPTIONAL {{ ?item rdfs:label ?itemLabelHi FILTER(LANG(?itemLabelHi) = "hi") }}
  OPTIONAL {{ ?item schema:description ?descEn FILTER(LANG(?descEn) = "en") }}
  OPTIONAL {{ ?item wdt:P131 ?admin . ?admin rdfs:label ?adminLabel FILTER(LANG(?adminLabel) = "en") }}
  OPTIONAL {{ ?item wdt:P2044 ?elevation }}
  OPTIONAL {{ ?item wdt:P856 ?website }}
  OPTIONAL {{
    ?articleEn schema:about ?item ;
               schema:isPartOf <https://en.wikipedia.org/> .
  }}
}}
LIMIT {int(limit)}
""".strip()


def build_direct_qids_sparql(qids: list[str], local_lang: str = "mr") -> str:
    """Fetch named flagship destination Q-IDs directly (e.g., Raigad Fort, Statue of Unity)."""
    values_clause = " ".join(f"wd:{q}" for q in qids)
    local_opt = (
        f'OPTIONAL {{ ?item rdfs:label ?itemLabelLocal FILTER(LANG(?itemLabelLocal) = "{local_lang}") }}'
        if local_lang and local_lang != "mr"
        else 'OPTIONAL { ?item rdfs:label ?itemLabelMr FILTER(LANG(?itemLabelMr) = "mr") }'
    )
    local_sel = "?itemLabelLocal" if local_lang and local_lang != "mr" else "?itemLabelMr"
    return f"""
SELECT DISTINCT ?item ?itemLabelEn {local_sel} ?itemLabelHi ?descEn
       ?coord ?admin ?adminLabel ?elevation ?website ?articleEn ?typeClass
WHERE {{
  VALUES ?item {{ {values_clause} }}
  OPTIONAL {{ ?item wdt:P31 ?typeClass }}
  OPTIONAL {{ ?item wdt:P625 ?coord }}
  OPTIONAL {{ ?item rdfs:label ?itemLabelEn FILTER(LANG(?itemLabelEn) = "en") }}
  {local_opt}
  OPTIONAL {{ ?item rdfs:label ?itemLabelHi FILTER(LANG(?itemLabelHi) = "hi") }}
  OPTIONAL {{ ?item schema:description ?descEn FILTER(LANG(?descEn) = "en") }}
  OPTIONAL {{ ?item wdt:P131 ?admin . ?admin rdfs:label ?adminLabel FILTER(LANG(?adminLabel) = "en") }}
  OPTIONAL {{ ?item wdt:P2044 ?elevation }}
  OPTIONAL {{ ?item wdt:P856 ?website }}
  OPTIONAL {{
    ?articleEn schema:about ?item ;
               schema:isPartOf <https://en.wikipedia.org/> .
  }}
}}
""".strip()


class WikidataCollector(BaseCollector):
    """Reusable regional travel destination collector backed by Wikidata SPARQL."""

    source_id = "wikidata"
    license = WIKIDATA_LICENSE

    def __init__(
        self,
        region_config: dict[str, Any],
        cache_dir: Path | None = None,
        checkpoint_path: Path | None = None,
        retry_config: RetryConfig | None = None,
        fetcher: HttpFetcher | None = None,
        user_agent: str = DEFAULT_USER_AGENT,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.region_config = region_config
        self.cache_dir = cache_dir
        self.checkpoint_path = checkpoint_path
        self.retry_config = retry_config or RetryConfig()
        self.fetcher = fetcher or default_http_fetch
        self.user_agent = user_agent
        self.sleep_fn = sleep_fn
        self._last_request_ts = 0.0
        self.stats = CollectionStats()

    def _cache_file(self, query_key: str) -> Path | None:
        if self.cache_dir is None:
            return None
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(query_key.encode("utf-8")).hexdigest()[:24]
        return self.cache_dir / f"wd_{digest}.json"

    def _load_checkpoint(self) -> dict[str, Any]:
        if self.checkpoint_path and self.checkpoint_path.is_file():
            try:
                return json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return {"completed_keys": []}
        return {"completed_keys": []}

    def _save_checkpoint(self, state: dict[str, Any]) -> None:
        if not self.checkpoint_path:
            return
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def execute_sparql(self, query: str, use_cache: bool = True) -> list[dict[str, Any]]:
        """Execute a SPARQL query with local cache, rate-limiting, retries, and exponential backoff."""
        cache_path = self._cache_file(query) if use_cache else None
        if cache_path and cache_path.is_file():
            self.stats.cache_hits += 1
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            return data.get("results", {}).get("bindings", [])

        url = f"{WIKIDATA_SPARQL_ENDPOINT}?format=json&query={urllib.parse.quote(query)}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/sparql-results+json",
        }

        last_error: Exception | None = None
        for attempt in range(self.retry_config.max_retries + 1):
            elapsed = time.monotonic() - self._last_request_ts
            wait_for_rate = self.retry_config.min_interval_sec - elapsed
            if self._last_request_ts > 0 and wait_for_rate > 0:
                self.sleep_fn(wait_for_rate)

            try:
                self._last_request_ts = time.monotonic()
                body = self.fetcher(url, headers, self.retry_config.timeout_sec)
                parsed = json.loads(body)
                self.stats.queries_executed += 1
                if cache_path:
                    cache_path.write_text(body, encoding="utf-8")
                return parsed.get("results", {}).get("bindings", [])
            except urllib.error.HTTPError as exc:
                last_error = exc
                retryable = exc.code in (429, 500, 502, 503, 504)
                if not retryable or attempt >= self.retry_config.max_retries:
                    break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                if attempt >= self.retry_config.max_retries:
                    break

            self.stats.retries += 1
            delay = self.retry_config.backoff_base_sec * (2 ** attempt)
            self.sleep_fn(delay)

        msg = f"SPARQL request failed after retries: {last_error}"
        self.stats.errors.append(msg)
        raise RuntimeError(msg)

    def _binding_to_raw_record(
        self,
        binding: dict[str, Any],
        category: str,
        district_hint: str | None,
        collected_at: str,
    ) -> dict[str, Any] | None:
        item_uri = _extract_value(binding, "item")
        qid = _extract_qid(item_uri)
        if not qid:
            return None

        coord_raw = _extract_value(binding, "coord")
        parsed_coord = parse_wkt_point(coord_raw) if coord_raw else None
        if parsed_coord is None:
            return None
        lat, lon = parsed_coord

        local_lang = self.region_config.get("local_lang", "mr")
        name_en = _clean_label(_extract_value(binding, "itemLabelEn"), qid)
        name_mr = _clean_label(_extract_value(binding, "itemLabelMr"), qid)
        name_local = _clean_label(_extract_value(binding, "itemLabelLocal"), qid)
        name_gu = name_local if local_lang == "gu" else None
        if local_lang == "mr" and name_local and not name_mr:
            name_mr = name_local
        name_hi = _clean_label(_extract_value(binding, "itemLabelHi"), qid)
        name = name_en or name_gu or name_mr or name_hi
        if not name:
            return None

        alt_raw = _extract_value(binding, "altLabels")
        alt_names_set = {a.strip() for a in (alt_raw.split("||") if alt_raw else []) if a.strip()}
        if name_local and name_local != name_en and local_lang not in ("mr", "gu"):
            alt_names_set.add(name_local)
        alt_names = sorted(alt_names_set)
        elevation_raw = _extract_value(binding, "elevation")
        elevation_m: float | None = None
        if elevation_raw:
            try:
                elevation_m = round(float(elevation_raw), 1)
            except ValueError:
                elevation_m = None

        website = _extract_value(binding, "website")
        if website and not website.startswith(("http://", "https://")):
            website = None

        admin_label = _clean_label(_extract_value(binding, "adminLabel"))
        article_en = _extract_value(binding, "articleEn")
        type_qid = _extract_qid(_extract_value(binding, "typeClass"))

        source_urls = [f"https://www.wikidata.org/wiki/{qid}"]
        if article_en and article_en.startswith(("http://", "https://")):
            source_urls.append(article_en)

        return {
            "id": f"wd_{qid}",
            "name": name,
            "alternative_names": alt_names,
            "name_en": name_en,
            "name_mr": name_mr,
            "name_gu": name_gu,
            "name_hi": name_hi,
            "country": self.region_config.get("country", "India"),
            "state": self.region_config.get("state", "Maharashtra"),
            "district": district_hint,
            "admin_label_raw": admin_label,
            "division": None,
            "nearest_city": None,
            "category": category,
            "subcategory": type_qid,
            "latitude": lat,
            "longitude": lon,
            "elevation_m": elevation_m,
            "description": _extract_value(binding, "descEn"),
            "historical_significance": None,
            "cultural_significance": None,
            "best_visiting_season": None,
            "accessibility_info": None,
            "transportation_info": None,
            "nearby_attractions": [],
            "official_website": website,
            "source_identifiers": {
                "wikidata_qid": qid,
                "enwiki_url": article_en,
                "type_qid": type_qid,
            },
            "source_urls": source_urls,
            "data_license": WIKIDATA_LICENSE,
            "license_scope": {
                "structured_fields": WIKIDATA_LICENSE,
                "cross_source_wikipedia_summary": "not_fetched",
            },
            "collection_timestamp": collected_at,
            "last_verification_timestamp": None,
            "data_quality_score": 0,
            "verification_status": "SOURCE_COLLECTED",
            "verification_evidence": [],
            "schema_version": "2.0.0",
        }

    def collect(
        self,
        region: str = "Maharashtra, India",
        limit: int = 100,
        categories: list[str] | None = None,
        per_district_limit: int = 0,
        include_flagships: bool = True,
        resume: bool = True,
        existing_records: dict[str, dict[str, Any]] | None = None,
    ) -> CollectorResult:
        """Collect genuine travel records incrementally with checkpoint recovery."""
        self.stats = CollectionStats(started_at=datetime.now(timezone.utc).isoformat())
        collected_at = self.stats.started_at
        state_qid = self.region_config["state_qid"]
        cat_map: dict[str, list[str]] = self.region_config.get("categories", {})
        selected_cats = categories or list(cat_map.keys())
        warnings: list[str] = []

        merged: dict[str, dict[str, Any]] = dict(existing_records or {})
        checkpoint = self._load_checkpoint() if resume else {"completed_keys": []}
        completed_keys: set[str] = set(checkpoint.get("completed_keys", []))

        def merge_binding(binding: dict[str, Any], cat: str, district_hint: str | None) -> None:
            rec = self._binding_to_raw_record(binding, cat, district_hint, collected_at)
            if not rec:
                return
            rid = rec["id"]
            if rid not in merged:
                merged[rid] = rec
            else:
                # Preserve existing richer fields & fill missing ones incrementally
                cur = merged[rid]
                for field_name in ("name_en", "name_mr", "name_gu", "name_hi", "description", "official_website", "elevation_m", "district"):
                    if not cur.get(field_name) and rec.get(field_name):
                        cur[field_name] = rec[field_name]
                if rec.get("alternative_names"):
                    cur["alternative_names"] = sorted(
                        set(cur.get("alternative_names") or []) | set(rec["alternative_names"])
                    )
                if rec.get("source_urls"):
                    cur["source_urls"] = sorted(set(cur.get("source_urls") or []) | set(rec["source_urls"]))

        # 1. Flagship curated Q-IDs (if configured and requested)
        local_lang = self.region_config.get("local_lang", "mr")
        flagships: dict[str, str] = self.region_config.get("flagship_qids", {})
        if include_flagships and flagships:
            cp_key = "flagships"
            if cp_key not in completed_keys:
                qids = list(flagships.keys())
                try:
                    rows = self.execute_sparql(build_direct_qids_sparql(qids, local_lang=local_lang))
                    for row in rows:
                        qid = _extract_qid(_extract_value(row, "item"))
                        cat = flagships.get(qid or "", "tourist_attraction")
                        merge_binding(row, cat, None)
                    completed_keys.add(cp_key)
                    self._save_checkpoint({"completed_keys": sorted(completed_keys), "region": region})
                except RuntimeError as exc:
                    warnings.append(f"Flagships query error: {exc}")

        # 2. Category queries across state
        per_cat_limit = max(10, min(250, limit // max(1, len(selected_cats))))
        for cat in selected_cats:
            class_qids = cat_map.get(cat)
            if not class_qids:
                continue
            cp_key = f"cat:{cat}:{per_cat_limit}"
            if cp_key in completed_keys:
                continue
            try:
                query = build_category_sparql(state_qid, class_qids, limit=per_cat_limit, local_lang=local_lang)
                rows = self.execute_sparql(query)
                for row in rows:
                    merge_binding(row, cat, None)
                completed_keys.add(cp_key)
                self._save_checkpoint({"completed_keys": sorted(completed_keys), "region": region})
            except RuntimeError as exc:
                warnings.append(f"Category '{cat}' error: {exc}")

        # 3. District-balanced queries across all districts for broad geographical coverage
        if per_district_limit > 0:
            all_attr_qids = self.region_config.get("district_discovery_qids", [])
            for dist in self.region_config.get("districts", []):
                dqid = dist.get("qid")
                dname = dist.get("name")
                if not dqid or not all_attr_qids:
                    continue
                cp_key = f"dist:{dqid}:{per_district_limit}"
                if cp_key in completed_keys:
                    continue
                try:
                    query = build_district_discovery_sparql(dqid, all_attr_qids, limit=per_district_limit, local_lang=local_lang)
                    rows = self.execute_sparql(query)
                    for row in rows:
                        t_qid = _extract_qid(_extract_value(row, "typeClass"))
                        mapped_cat = self.region_config.get("type_qid_to_category", {}).get(
                            t_qid or "", "tourist_attraction"
                        )
                        merge_binding(row, mapped_cat, dname)
                    completed_keys.add(cp_key)
                    self._save_checkpoint({"completed_keys": sorted(completed_keys), "region": region})
                except RuntimeError as exc:
                    warnings.append(f"District '{dname}' error: {exc}")

        self.stats.finished_at = datetime.now(timezone.utc).isoformat()
        records_out = sorted(merged.values(), key=lambda r: r["id"])
        return CollectorResult(
            source_id=self.source_id,
            records=records_out,
            collected_at=collected_at,
            license=self.license,
            warnings=warnings,
        )
