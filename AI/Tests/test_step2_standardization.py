"""Unit tests for canonical storage, checksums, Q-ID distance guard & reusable regional collector."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.massive_pipeline import resolve_entities
from Processing.storage import CanonicalRegionPaths, atomic_write_jsonl, sha256_file
from Scripts.collect_region import collect_region


class Step2StandardizationTests(unittest.TestCase):
    def test_canonical_paths_and_atomic_write_no_tmp_leftover(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AIDataPaths.from_root(tmp)
            rp = CanonicalRegionPaths.for_region(paths, "India", "Maharashtra")
            rp.ensure_dirs()
            self.assertTrue(str(rp.knowledge_jsonl).endswith("Knowledge\\India\\Maharashtra\\knowledge.jsonl") or str(rp.knowledge_jsonl).endswith("Knowledge/India/Maharashtra/knowledge.jsonl"))
            self.assertTrue(str(rp.train_jsonl).endswith("Training\\India\\Maharashtra\\train.jsonl") or str(rp.train_jsonl).endswith("Training/India/Maharashtra/train.jsonl"))
            self.assertTrue(str(rp.audit_report_json).endswith("audit_report.json"))
            self.assertTrue(str(rp.manifest_json).endswith("dataset_manifest.json"))

            atomic_write_jsonl(rp.master_jsonl, [{"id": "a"}, {"id": "b"}])
            self.assertTrue(rp.master_jsonl.is_file())
            self.assertEqual(len(list(rp.cleaned_dir.glob("*.tmp"))), 0)
            self.assertEqual(len(sha256_file(rp.master_jsonl)), 64)

    def test_qid_distance_guard_prevents_merging_unrelated_distant_bus_stops(self) -> None:
        records = [
            {
                "id": "osm_n1",
                "name": "Dehu Phata Bus Stand",
                "name_en": "Dehu Phata Bus Stand",
                "category": "transportation",
                "latitude": 18.6713,
                "longitude": 73.8919,
                "data_license": "ODbL-1.0",
                "source_identifiers": {"wikidata_qid": "Q99999"},
                "source_urls": ["https://www.openstreetmap.org/node/1"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
            {
                "id": "osm_n2",
                "name": "Swargate Bus Stand",
                "name_en": "Swargate Bus Stand",
                "category": "transportation",
                "latitude": 18.5010,  # ~19 km away -> MUST NOT merge via bad shared Q-ID
                "longitude": 73.8630,
                "data_license": "ODbL-1.0",
                "source_identifiers": {"wikidata_qid": "Q99999"},
                "source_urls": ["https://www.openstreetmap.org/node/2"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
        ]
        entities, merged, _ = resolve_entities(records)
        self.assertEqual(len(entities), 2)
        self.assertEqual(merged, 0)

    def test_reusable_collect_region_works_for_synthetic_other_region_offline(self) -> None:
        synthetic_cfg = {
            "country": "India",
            "state": "SyntheticState",
            "state_qid": "Q000000",
            "osm_area_iso": "IN-XX",
            "geonames_admin1": "99",
            "ourairports_regions": ["IN-XX"],
            "bounding_box": {"min_lat": 10.0, "max_lat": 15.0, "min_lon": 70.0, "max_lon": 75.0},
            "districts": [
                {"name": "Alpha District", "division": "North Division", "qid": "Q1", "aliases": ["Alpha"]}
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            paths = AIDataPaths.from_root(tmp)
            rp = CanonicalRegionPaths.for_region(paths, "India", "SyntheticState")
            rp.ensure_dirs()
            atomic_write_jsonl(
                rp.raw_file("wikidata"),
                [
                    {
                        "id": "wd_S1",
                        "name": "Synthetic Fort",
                        "name_en": "Synthetic Fort",
                        "country": "India",
                        "state": "SyntheticState",
                        "category": "fort",
                        "latitude": 12.5,
                        "longitude": 72.5,
                        "admin_label_raw": "Alpha",
                        "data_license": "CC0-1.0",
                        "source_identifiers": {"wikidata_qid": "QS1"},
                        "source_urls": ["https://www.wikidata.org/wiki/QS1"],
                        "verification_status": "SOURCE_COLLECTED",
                    }
                ],
            )
            audit = collect_region(synthetic_cfg, data_paths=paths, use_cached_raw_only=True)
            self.assertEqual(audit["totals"]["unique_travel_entities"], 1)
            self.assertTrue(rp.master_jsonl.is_file())
            self.assertTrue(rp.knowledge_jsonl.is_file())
            self.assertTrue(rp.audit_report_json.is_file())
            self.assertTrue(rp.manifest_json.is_file())
            manifest = json.loads(rp.manifest_json.read_text(encoding="utf-8"))
            self.assertIn("master_entities.jsonl", manifest["files"])
            self.assertEqual(len(manifest["version_history"]), 1)


if __name__ == "__main__":
    unittest.main()
