"""Unit tests for GeoBoundaries PIP, GeoNames, OurAirports, OSM Overpass, and massive entity resolution."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.geonames_collector import GeoNamesCollector
from Collectors.osm_collector import OSMOverpassCollector, classify_osm_tags
from Config.paths import AIDataPaths
from Processing.geo_boundaries import MaharashtraBoundaryIndex
from Processing.massive_pipeline import resolve_entities, run_massive_pipeline


class MassivePipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.region_config = json.loads(
            (AI_ROOT / "Config" / "regions" / "maharashtra.json").read_text(encoding="utf-8")
        )

    def test_point_in_polygon_index_matches_district_and_respects_outside(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            geo = Path(tmp) / "adm2.geojson"
            geo.write_text(
                json.dumps({
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "properties": {"shapeName": "Washim"},
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[76.8, 19.9], [77.6, 19.9], [77.6, 20.6], [76.8, 20.6], [76.8, 19.9]]],
                            },
                        }
                    ],
                }),
                encoding="utf-8",
            )
            alias_map = {"washim": ("Washim", "Amravati Division")}
            idx = MaharashtraBoundaryIndex.from_geojson(geo, alias_map)
            self.assertEqual(idx.lookup(20.1, 77.15), ("Washim", "Amravati Division"))
            self.assertIsNone(idx.lookup(18.5, 73.8))

    def test_geonames_stream_filters_maharashtra_and_extracts_devanagari(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "IN.zip"
            rows = [
                # Valid MH fort with Marathi alternate name
                "1001\tRaigad Fort\tRaigad Fort\tरायगड किल्ला,Raigarh Fort\t18.2347\t73.4408\tS\tFT\tIN\t\t16\t506\t\t\t0\t820\t\tAsia/Kolkata\t2024-01-01",
                # Wrong state (admin1=19 Karnataka) -> excluded
                "1002\tMysore Palace\tMysore Palace\t\t12.305\t76.655\tS\tPAL\tIN\t\t19\t577\t\t\t0\t770\t\tAsia/Kolkata\t2024-01-01",
                # Tiny unnamed hamlet in MH (PPL pop=200) -> excluded
                "1003\tTiny Hamlet\tTiny Hamlet\t\t19.0\t74.0\tP\tPPL\tIN\t\t16\t506\t\t\t200\t500\t\tAsia/Kolkata\t2024-01-01",
                # Major city in MH (PPL pop=50000) -> included
                "1004\tWashim\tWashim\tवाशिम\t20.11\t77.13\tP\tPPL\tIN\t\t16\t507\t\t\t50000\t546\t\tAsia/Kolkata\t2024-01-01",
            ]
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("IN.txt", "\n".join(rows))
            collector = GeoNamesCollector(cache_dir=Path(tmp))
            parsed = collector.parse_zip_stream(zip_path, {"506": "Raigad", "507": "Washim"})
            self.assertEqual(len(parsed), 2)
            self.assertEqual(parsed[0]["id"], "gn_1001")
            self.assertEqual(parsed[0]["category"], "fort")
            self.assertEqual(parsed[0]["name_mr"], "रायगड किल्ला")
            self.assertEqual(parsed[1]["id"], "gn_1004")
            self.assertEqual(parsed[1]["name_mr"], "वाशिम")

    def test_osm_tag_classification_and_element_mapping(self) -> None:
        self.assertEqual(classify_osm_tags({"historic": "fort"}, "tourist_attraction"), ("fort", "historic.fort"))
        self.assertEqual(classify_osm_tags({"tourism": "hotel"}, "tourist_attraction"), ("accommodation", "tourism.hotel"))
        self.assertEqual(classify_osm_tags({"natural": "waterfall"}, "mountain_trek"), ("waterfall", "waterfall"))
        self.assertEqual(classify_osm_tags({"railway": "station"}, "transportation"), ("transportation", "railway.station"))
        self.assertEqual(classify_osm_tags({"amenity": "restaurant"}, "food_culture"), ("food_culture", "amenity.restaurant"))

        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp))
            rec = osm.element_to_record(
                {
                    "type": "way",
                    "id": 999,
                    "center": {"lat": 18.5192, "lon": 73.8553},
                    "tags": {
                        "name": "शनिवार वाडा",
                        "name:en": "Shaniwar Wada",
                        "name:mr": "शनिवार वाडा",
                        "historic": "fort",
                        "wikidata": "Q1351060",
                        "wheelchair": "limited",
                    },
                },
                "fort",
                "2026-12-27T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertEqual(rec["id"], "osm_w999")
            self.assertEqual(rec["source_identifiers"]["wikidata_qid"], "Q1351060")
            self.assertEqual(rec["data_license"], "ODbL-1.0")
            self.assertEqual(rec["accessibility_info"], "limited")

    def test_entity_resolution_merges_cross_source_keeps_distinct_and_flags_conflicts(self) -> None:
        records = [
            {
                "id": "wd_Q1351060",
                "name": "Shaniwar Wada",
                "name_en": "Shaniwar Wada",
                "category": "fort",
                "latitude": 18.5192,
                "longitude": 73.8553,
                "data_license": "CC0-1.0",
                "source_identifiers": {"wikidata_qid": "Q1351060"},
                "source_urls": ["https://www.wikidata.org/wiki/Q1351060"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
            # OSM record matching via wikidata_qid -> merges & upgrades to CROSS_SOURCE_VERIFIED
            {
                "id": "osm_w999",
                "name": "Shaniwar Wada",
                "name_en": "Shaniwar Wada",
                "category": "fort",
                "latitude": 18.5320,  # > 0.01 deg away -> conflict logged!
                "longitude": 73.8553,
                "data_license": "ODbL-1.0",
                "source_identifiers": {"wikidata_qid": "Q1351060", "osm_id": "999"},
                "source_urls": ["https://www.openstreetmap.org/way/999"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
            # Two distinct nearby hotels -> MUST NOT merge
            {
                "id": "osm_n1",
                "name": "Hotel Alpha",
                "name_en": "Hotel Alpha",
                "category": "accommodation",
                "latitude": 19.0760,
                "longitude": 72.8777,
                "data_license": "ODbL-1.0",
                "source_identifiers": {"osm_id": "1"},
                "source_urls": ["https://www.openstreetmap.org/node/1"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
            {
                "id": "osm_n2",
                "name": "Hotel Beta",
                "name_en": "Hotel Beta",
                "category": "accommodation",
                "latitude": 19.0761,
                "longitude": 72.8778,
                "data_license": "ODbL-1.0",
                "source_identifiers": {"osm_id": "2"},
                "source_urls": ["https://www.openstreetmap.org/node/2"],
                "verification_status": "GEOGRAPHICALLY_VALIDATED",
            },
        ]
        entities, merged, supporting = resolve_entities(records)
        self.assertEqual(len(entities), 3)
        self.assertEqual(merged, 1)
        self.assertEqual(supporting, 4)
        sw = [e for e in entities if e["id"] == "wd_Q1351060"][0]
        self.assertEqual(sw["verification_status"], "CROSS_SOURCE_VERIFIED")
        self.assertEqual(sw["data_license"], "MULTI_SOURCE_SEPARATED")
        self.assertEqual(sw["license_scope"]["wikidata"], "CC0-1.0")
        self.assertEqual(sw["license_scope"]["openstreetmap"], "ODbL-1.0")
        self.assertEqual(len(sw["conflicts"]), 1)

    def test_massive_pipeline_end_to_end_splits_shards_and_privacy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AIDataPaths.from_root(tmp)
            audit = run_massive_pipeline(
                source_batches={
                    "wikidata": [
                        {
                            "id": "wd_Q1",
                            "name": "Washim Temple",
                            "name_en": "Washim Temple",
                            "country": "India",
                            "state": "Maharashtra",
                            "category": "religious",
                            "latitude": 20.11,
                            "longitude": 77.13,
                            "admin_label_raw": "Washim",
                            "data_license": "CC0-1.0",
                            "source_identifiers": {"wikidata_qid": "Q1"},
                            "source_urls": ["https://www.wikidata.org/wiki/Q1"],
                            "verification_status": "SOURCE_COLLECTED",
                        },
                        {
                            "id": "wd_Q_BAD",
                            "name": "Bad PII",
                            "description": "Email secret@example.com",
                            "country": "India",
                            "state": "Maharashtra",
                            "category": "religious",
                            "latitude": 20.11,
                            "longitude": 77.13,
                            "data_license": "CC0-1.0",
                            "source_identifiers": {},
                            "source_urls": ["https://www.wikidata.org/wiki/Q2"],
                            "verification_status": "SOURCE_COLLECTED",
                        },
                    ],
                },
                region_config=self.region_config,
                data_paths=paths,
            )
            self.assertEqual(audit["totals"]["unique_travel_entities"], 1)
            self.assertEqual(audit["totals"]["quarantined_total"], 1)
            self.assertEqual(audit["district_coverage"]["by_district"]["Washim"], 1)
            self.assertTrue((paths.root / "Cleaned" / "India" / "Maharashtra" / "by_district" / "washim.jsonl").is_file())
            self.assertTrue((paths.root / "Knowledge" / "India" / "Maharashtra" / "knowledge.jsonl").is_file())


if __name__ == "__main__":
    unittest.main()
