"""Offline unit tests for SafarGo Maharashtra Wikidata collector, verifier, and regional pipeline."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = AI_ROOT.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.wikidata_collector import (
    RetryConfig,
    WikidataCollector,
    parse_wkt_point,
)
from Collectors.wikimedia_verifier import WikimediaCrossVerifier
from Config.paths import AIDataPaths
from Processing.regional_pipeline import (
    build_district_lookup,
    deduplicate_regional,
    is_within_bbox,
    process_regional_dataset,
    standardize_district,
)


def _sample_sparql_response(qid: str = "Q3626515", name_en: str = "Raigad Fort", name_mr: str = "रायगड किल्ला", coord: str = "Point(73.4408 18.2347)", admin: str = "Raigad district") -> str:
    return json.dumps({
        "results": {
            "bindings": [
                {
                    "item": {"value": f"http://www.wikidata.org/entity/{qid}"},
                    "itemLabelEn": {"value": name_en},
                    "itemLabelMr": {"value": name_mr},
                    "itemLabelHi": {"value": "रायगढ़ किला"},
                    "descEn": {"value": "Hill fort in Raigad district, Maharashtra, India"},
                    "coord": {"value": coord},
                    "adminLabel": {"value": admin},
                    "elevation": {"value": "820"},
                    "articleEn": {"value": "https://en.wikipedia.org/wiki/Raigad_Fort"},
                    "typeClass": {"value": "http://www.wikidata.org/entity/Q57821"},
                }
            ]
        }
    })


class MaharashtraDataInfrastructureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.region_config = json.loads(
            (AI_ROOT / "Config" / "regions" / "maharashtra.json").read_text(encoding="utf-8")
        )
        self.base_paths = AIDataPaths.from_root(REPO_ROOT / "AI Data")

    def test_region_config_covers_all_36_districts_across_6_divisions(self) -> None:
        districts = self.region_config["districts"]
        self.assertEqual(len(districts), 36)
        divisions = {d["division"] for d in districts}
        self.assertEqual(len(divisions), 6)
        self.assertTrue(all(d["qid"].startswith("Q") for d in districts))

    def test_historical_district_aliases_map_to_official_names(self) -> None:
        alias_map, official_map = build_district_lookup(self.region_config)
        self.assertEqual(standardize_district({"admin_label_raw": "Aurangabad district"}, alias_map, official_map), ("Chhatrapati Sambhajinagar", "Chhatrapati Sambhajinagar Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Osmanabad district"}, alias_map, official_map), ("Dharashiv", "Chhatrapati Sambhajinagar Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Ahmednagar district"}, alias_map, official_map), ("Ahilyanagar", "Nashik Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Bombay"}, alias_map, official_map), ("Mumbai City", "Konkan Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Kolaba"}, alias_map, official_map), ("Raigad", "Konkan Division"))

    def test_parse_wkt_point_and_maharashtra_bbox(self) -> None:
        self.assertEqual(parse_wkt_point("Point(73.4408 18.2347)"), (18.2347, 73.4408))
        self.assertIsNone(parse_wkt_point("Point(200 18.0)"))
        self.assertIsNone(parse_wkt_point("bad"))
        bbox = self.region_config["bounding_box"]
        self.assertTrue(is_within_bbox(18.5204, 73.8567, bbox))  # Pune
        self.assertFalse(is_within_bbox(28.6139, 77.2090, bbox))  # Delhi

    def test_collector_retries_with_backoff_and_caches(self) -> None:
        attempts = {"count": 0}
        sleeps: list[float] = []

        def flaky_fetcher(url: str, headers: dict[str, str], timeout: float) -> str:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise urllib.error.HTTPError(url, 429, "Too Many Requests", hdrs=None, fp=None)  # type: ignore[arg-type]
            return _sample_sparql_response()

        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "cache"
            collector = WikidataCollector(
                region_config=self.region_config,
                cache_dir=cache_dir,
                retry_config=RetryConfig(max_retries=2, backoff_base_sec=0.5, min_interval_sec=0.1),
                fetcher=flaky_fetcher,
                sleep_fn=lambda s: sleeps.append(s),
            )
            rows_1 = collector.execute_sparql("SELECT * WHERE { } LIMIT 1")
            rows_2 = collector.execute_sparql("SELECT * WHERE { } LIMIT 1")
            self.assertEqual(len(rows_1), 1)
            self.assertEqual(len(rows_2), 1)
            self.assertEqual(attempts["count"], 2)
            self.assertEqual(collector.stats.retries, 1)
            self.assertEqual(collector.stats.cache_hits, 1)
            self.assertIn(0.5, sleeps)

    def test_collector_network_failure_reported_in_warnings_and_stats(self) -> None:
        def failing_fetcher(url: str, headers: dict[str, str], timeout: float) -> str:
            raise urllib.error.URLError("offline")

        collector = WikidataCollector(
            region_config={**self.region_config, "flagship_qids": {"Q3626515": "fort"}, "categories": {}},
            retry_config=RetryConfig(max_retries=1, backoff_base_sec=0.01, min_interval_sec=0.0),
            fetcher=failing_fetcher,
            sleep_fn=lambda _: None,
        )
        res = collector.collect(limit=10, include_flagships=True, resume=False)
        self.assertEqual(res.records, [])
        self.assertGreaterEqual(len(res.warnings), 1)
        self.assertGreaterEqual(len(collector.stats.errors), 1)

    def test_collector_checkpoint_recovery_and_incremental_merge(self) -> None:
        calls = {"n": 0}

        def fetcher(url: str, headers: dict[str, str], timeout: float) -> str:
            calls["n"] += 1
            return _sample_sparql_response(qid="Q3626515", name_en="Raigad Fort")

        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / "checkpoint.json"
            cfg = {**self.region_config, "flagship_qids": {"Q3626515": "fort"}, "categories": {}}
            collector = WikidataCollector(
                region_config=cfg,
                checkpoint_path=cp,
                retry_config=RetryConfig(min_interval_sec=0.0),
                fetcher=fetcher,
                sleep_fn=lambda _: None,
            )
            r1 = collector.collect(include_flagships=True, resume=True)
            self.assertEqual(len(r1.records), 1)
            self.assertEqual(calls["n"], 1)

            existing = {r["id"]: r for r in r1.records}
            r2 = collector.collect(include_flagships=True, resume=True, existing_records=existing)
            self.assertEqual(len(r2.records), 1)
            # Flagship query skipped on resume because checkpoint recorded it
            self.assertEqual(calls["n"], 1)

    def test_wikimedia_cross_verifier_promotes_only_matching_records_and_separates_license(self) -> None:
        def wp_match(url: str, headers: dict[str, str], timeout: float) -> str:
            return json.dumps({
                "wikibase_item": "Q3626515",
                "coordinates": {"lat": 18.2348, "lon": 73.4409},
            })

        def wp_mismatch(url: str, headers: dict[str, str], timeout: float) -> str:
            return json.dumps({
                "wikibase_item": "Q9999999",
                "coordinates": {"lat": 18.2348, "lon": 73.4409},
            })

        base_rec = {
            "id": "wd_Q3626515",
            "latitude": 18.2347,
            "longitude": 73.4408,
            "data_license": "CC0-1.0",
            "license_scope": {"structured_fields": "CC0-1.0"},
            "source_identifiers": {
                "wikidata_qid": "Q3626515",
                "enwiki_url": "https://en.wikipedia.org/wiki/Raigad_Fort",
            },
            "verification_status": "SCHEMA_VALIDATED",
        }
        v_ok = WikimediaCrossVerifier(fetcher=wp_match, sleep_fn=lambda _: None).verify_record(base_rec)
        self.assertEqual(v_ok["verification_status"], "CROSS_SOURCE_VERIFIED")
        self.assertEqual(v_ok["data_license"], "CC0-1.0")
        self.assertEqual(v_ok["license_scope"]["cross_source_wikipedia_summary"], "CC-BY-SA-4.0")

        v_bad = WikimediaCrossVerifier(fetcher=wp_mismatch, sleep_fn=lambda _: None).verify_record(base_rec)
        self.assertEqual(v_bad["verification_status"], "NEEDS_REVIEW")

    def test_regional_pipeline_paths_dedup_privacy_and_verification_separation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AIDataPaths.from_root(tmp)
            paths.ensure_dirs()
            (paths.schemas / "regional_destination.schema.json").write_text(
                (self.base_paths.schemas / "regional_destination.schema.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            base_common = {
                "country": "India",
                "state": "Maharashtra",
                "alternative_names": [],
                "name_mr": "रायगड किल्ला",
                "name_hi": "रायगढ़ किला",
                "division": None,
                "nearest_city": None,
                "category": "fort",
                "subcategory": "Q57821",
                "elevation_m": 820.0,
                "description": "Historic hill fort in Raigad district, Maharashtra.",
                "historical_significance": None,
                "cultural_significance": None,
                "best_visiting_season": None,
                "accessibility_info": None,
                "transportation_info": None,
                "nearby_attractions": [],
                "official_website": None,
                "source_identifiers": {"wikidata_qid": "Q3626515"},
                "source_urls": ["https://www.wikidata.org/wiki/Q3626515"],
                "data_license": "CC0-1.0",
                "license_scope": {"structured_fields": "CC0-1.0"},
                "collection_timestamp": "2026-12-27T00:00:00+00:00",
                "last_verification_timestamp": None,
                "data_quality_score": 0,
                "verification_evidence": [],
                "schema_version": "2.0.0",
            }
            raw_records = [
                {**base_common, "id": "wd_Q1", "name": "Raigad Fort", "name_en": "Raigad Fort", "district": None, "admin_label_raw": "Kolaba", "latitude": 18.2347, "longitude": 73.4408, "verification_status": "SOURCE_COLLECTED"},
                {**base_common, "id": "wd_Q2", "name": "Raigad Fort", "name_en": "Raigad Fort", "district": None, "admin_label_raw": "Raigad district", "latitude": 18.2349, "longitude": 73.4409, "verification_status": "SOURCE_COLLECTED"},
                {**base_common, "id": "wd_Q3", "name": "OutsideMH", "name_en": "OutsideMH", "district": None, "admin_label_raw": "Delhi", "latitude": 28.61, "longitude": 77.20, "verification_status": "SOURCE_COLLECTED"},
                {**base_common, "id": "wd_Q4", "name": "PII Place", "name_en": "PII Place", "description": "Call 9876543210 or mail a@b.com", "latitude": 18.5, "longitude": 73.8, "verification_status": "SOURCE_COLLECTED"},
                {**base_common, "id": "wd_Q5", "name": "Verified Fort", "name_en": "Verified Fort", "district": "Pune", "latitude": 18.366, "longitude": 73.755, "verification_status": "CROSS_SOURCE_VERIFIED"},
            ]
            stats = process_regional_dataset(raw_records, self.region_config, paths)
            self.assertEqual(stats["totals"]["raw_collected"], 5)
            self.assertEqual(stats["totals"]["unique_cleaned"], 2)  # Q1 + Q5
            self.assertEqual(stats["totals"]["cross_source_verified"], 1)  # Q5 only
            self.assertEqual(stats["totals"]["schema_validated_only"], 1)  # Q1 only
            self.assertEqual(stats["totals"]["duplicates_removed"], 1)  # Q2
            self.assertEqual(stats["totals"]["quarantined_total"], 3)  # Q2 + Q3 + Q4
            self.assertTrue((paths.root / "Verified" / "India" / "Maharashtra" / "destinations_verified.jsonl").is_file())
            verified_lines = (paths.root / "Verified" / "India" / "Maharashtra" / "destinations_verified.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(verified_lines), 1)
            self.assertEqual(json.loads(verified_lines[0])["id"], "wd_Q5")

    def test_deduplicate_regional(self) -> None:
        u, d = deduplicate_regional([
            {"id": "wd_1", "name": "Fort A", "name_en": "Fort A", "latitude": 18.5, "longitude": 73.8},
            {"id": "wd_1", "name": "Fort A", "name_en": "Fort A", "latitude": 19.0, "longitude": 74.0},
            {"id": "wd_2", "name": "fort a", "name_en": "fort a", "latitude": 18.501, "longitude": 73.801},
        ])
        self.assertEqual(len(u), 1)
        self.assertEqual(len(d), 2)


if __name__ == "__main__":
    unittest.main()
