"""Verification suite for SafarGo AI & independent data infrastructure."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = AI_ROOT.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths, resolve_ai_data_root
from Processing.deduplicator import deduplicate_records
from Processing.normalizer import normalize_record
from Processing.pipeline import run_pipeline
from Processing.privacy_filter import scan_and_filter_privacy
from Processing.quality import score_record_quality
from Processing.schema_validator import load_schema, validate_record
from Processing.splitter import split_dataset


class SafarGoAIInfrastructureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = AIDataPaths.from_root(REPO_ROOT / "AI Data")
        self.fixture_path = AI_ROOT / "Tests" / "fixtures" / "synthetic_destinations.jsonl"

    def test_required_directory_structure_exists(self) -> None:
        for subdir in (
            "Collectors",
            "Processing",
            "Knowledge",
            "Models",
            "Agents",
            "Services",
            "Providers",
            "Evaluation",
            "Config",
            "Scripts",
            "Tests",
            "docs",
        ):
            self.assertTrue((AI_ROOT / subdir).is_dir(), f"Missing AI/{subdir}")

        for subdir in (
            "Raw",
            "Cleaned",
            "Verified",
            "Training",
            "Validation",
            "Evaluation",
            "Knowledge",
            "Metadata",
            "Sources",
            "Schemas",
            "Quarantine",
        ):
            self.assertTrue((self.paths.root / subdir).is_dir(), f"Missing AI Data/{subdir}")

    def test_schemas_and_source_manifest_are_valid_json(self) -> None:
        for schema_file in (
            "travel_destination.schema.json",
            "dynamic_travel_data.schema.json",
            "itinerary_and_recommendation.schema.json",
        ):
            schema = load_schema(self.paths.schemas / schema_file)
            self.assertEqual(schema["version"], "1.0.0")
            self.assertIn("required", schema)

        manifest = json.loads((self.paths.sources / "source_manifest.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(manifest["sources"]), 6)

    def test_configurable_dataset_paths_via_env_var(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("SAFARGO_AI_DATA_DIR")
            os.environ["SAFARGO_AI_DATA_DIR"] = tmp
            try:
                resolved = resolve_ai_data_root()
                self.assertEqual(resolved, Path(tmp).resolve())
            finally:
                if old is None:
                    os.environ.pop("SAFARGO_AI_DATA_DIR", None)
                else:
                    os.environ["SAFARGO_AI_DATA_DIR"] = old

    def test_normalization_cleans_whitespace_tags_coords_and_missing_values(self) -> None:
        raw = {
            "id": "  syn_1 ",
            "name": "  Raigad   Fort  ",
            "category": "Historical Monument",
            "geography": {"country": "India", "city": "   "},
            "coordinates": {"lat": 18.23456789, "lon": 73.44556677},
            "tags": ["Fort", " fort ", "Maharashtra"],
        }
        norm = normalize_record(raw)
        self.assertEqual(norm["id"], "syn_1")
        self.assertEqual(norm["name"], "Raigad Fort")
        self.assertEqual(norm["category"], "historical_monument")
        self.assertNotIn("city", norm["geography"])
        self.assertEqual(norm["coordinates"]["lat"], 18.234568)
        self.assertEqual(norm["tags"], ["fort", "maharashtra"])
        self.assertIsNone(norm["last_verified_date"])

    def test_duplicate_detection_by_id_and_proximity(self) -> None:
        records = [
            {"id": "a", "name": "Fort One", "coordinates": {"lat": 18.5, "lon": 73.8}},
            {"id": "a", "name": "Fort One Copy", "coordinates": {"lat": 19.0, "lon": 74.0}},
            {"id": "b", "name": "fort one", "coordinates": {"lat": 18.501, "lon": 73.801}},
            {"id": "c", "name": "Beach One", "coordinates": {"lat": 16.9, "lon": 73.3}},
        ]
        unique, dups = deduplicate_records(records)
        self.assertEqual(len(unique), 2)
        self.assertEqual(len(dups), 2)

    def test_privacy_filter_catches_pii_and_secrets(self) -> None:
        clean_ok, clean_findings = scan_and_filter_privacy(
            {"id": "ok_1", "name": "Public Fort", "description": "Open heritage landmark."}
        )
        self.assertTrue(clean_ok)
        self.assertEqual(clean_findings, [])

        bad_ok, bad_findings = scan_and_filter_privacy(
            {
                "id": "bad_1",
                "description": "Contact traveler@example.com or +91 9876543210",
                "api_key": "fake_test_key_placeholder",
            }
        )
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_findings), 3)

    def test_invalid_schema_record_rejected(self) -> None:
        schema = load_schema(self.paths.schemas / "travel_destination.schema.json")
        errors = validate_record(
            {
                "id": "x",
                "name": "A",
                "description": "short",
                "category": "not_real",
                "geography": {"country": "India"},
                "coordinates": {"lat": 999, "lon": 73},
                "source_name": "Test",
                "source_url": "ftp://invalid",
                "license": "CC0-1.0",
                "collection_date": "27-12-2026",
                "data_quality_status": "low",
                "verification_status": "synthetic_fixture",
                "schema_version": "0.1.0",
            },
            schema,
        )
        self.assertGreaterEqual(len(errors), 5)

    def test_quality_scoring_and_deterministic_splitting(self) -> None:
        score, status = score_record_quality(
            {
                "name": "Synthetic Fort",
                "description": "A sufficiently detailed synthetic description for testing quality scores.",
                "geography": {"country": "India", "state": "Maharashtra", "city": "Pune"},
                "coordinates": {"lat": 18.36, "lon": 73.75},
                "source_name": "Fixture",
                "source_url": "https://example.invalid/1",
                "license": "CC0-1.0",
                "tags": ["fort"],
                "last_verified_date": "2026-12-27",
            }
        )
        self.assertGreaterEqual(score, 80)
        self.assertEqual(status, "high")

        records = [{"id": f"rec_{i}"} for i in range(50)]
        split_a = split_dataset(records)
        split_b = split_dataset(records)
        self.assertEqual(split_a, split_b)
        self.assertEqual(
            len(split_a["train"]) + len(split_a["validation"]) + len(split_a["evaluation"]),
            50,
        )

    def test_end_to_end_pipeline_with_synthetic_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_paths = AIDataPaths.from_root(tmp)
            tmp_paths.ensure_dirs()
            (tmp_paths.schemas / "travel_destination.schema.json").write_text(
                (self.paths.schemas / "travel_destination.schema.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            report = run_pipeline(self.fixture_path, data_paths=tmp_paths, write_outputs=True)
            self.assertEqual(report.input_count, 6)
            self.assertEqual(report.cleaned_count, 3)
            self.assertEqual(report.duplicate_count, 1)
            self.assertEqual(report.quarantined_count, 3)  # 1 privacy + 1 schema + 1 duplicate
            self.assertTrue((tmp_paths.metadata / "latest_pipeline_report.json").is_file())
            self.assertTrue((tmp_paths.quarantine / "destinations_quarantine.jsonl").is_file())


if __name__ == "__main__":
    unittest.main()
