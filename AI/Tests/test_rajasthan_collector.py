"""Unit tests for Rajasthan config, Hindi script routing, and Overture noise guards."""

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
from Collectors.overture_collector import OverturePlacesCollector, classify_overture_place
from Processing.geo_boundaries import RegionBoundaryIndex
from Processing.regional_pipeline import build_district_lookup


class RajasthanCollectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rj_cfg = json.loads((AI_ROOT / "Config" / "regions" / "rajasthan.json").read_text(encoding="utf-8"))

    def test_rajasthan_config_has_41_official_districts_across_7_divisions(self) -> None:
        districts = self.rj_cfg["districts"]
        self.assertEqual(len(districts), 41)
        divisions = {d["division"] for d in districts}
        self.assertEqual(len(divisions), 7)
        names = {d["name"] for d in districts}
        for retained in ("Balotra", "Beawar", "Deeg", "Didwana-Kuchaman", "Khairthal-Tijara", "Kotputli-Behror", "Phalodi", "Salumbar"):
            self.assertIn(retained, names)
        for abolished in ("Anupgarh", "Dudu", "Gangapur City", "Jaipur Rural", "Jodhpur Rural", "Kekri", "Neem Ka Thana", "Sanchore", "Shahpura"):
            self.assertNotIn(abolished, names)
        self.assertEqual(self.rj_cfg["local_lang"], "hi")
        self.assertEqual(self.rj_cfg["geonames_admin1"], "24")
        self.assertEqual(self.rj_cfg["osm_area_iso"], "IN-RJ")
        self.assertGreaterEqual(len(self.rj_cfg["flagship_qids"]), 35)

    def test_geonames_routes_devanagari_to_name_hi_for_rajasthan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "IN.zip"
            rows = [
                "1269515\tJaipur\tJaipur\tजयपुर,Jeypore\t26.91962\t75.78781\tP\tPPLA\tIN\t\t24\t110\t\t\t3046163\t431\t\tAsia/Kolkata\t2024-01-01",
            ]
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("IN.txt", "\n".join(rows))
            gn = GeoNamesCollector(cache_dir=Path(tmp), admin1_code="24", country="India", state="Rajasthan", local_lang="hi")
            recs = gn.parse_zip_stream(zip_path, {"110": "Jaipur"})
            self.assertEqual(len(recs), 1)
            self.assertEqual(recs[0]["name_hi"], "जयपुर")
            self.assertIsNone(recs[0]["name_mr"])

    def test_overture_ingestion_rejects_residential_and_industrial_noise(self) -> None:
        self.assertEqual(classify_overture_place("baori", {"primary": "chand_baori"})[0], "heritage_site")
        self.assertEqual(classify_overture_place("haveli", {"primary": "haveli"})[0], "heritage_site")
        self.assertIsNone(classify_overture_place("beach_equipment_rental", {"primary": "beach_equipment_rental"})[0])

        with tempfile.TemporaryDirectory() as tmp:
            geo = Path(tmp) / "adm2.geojson"
            geo.write_text(
                json.dumps({
                    "type": "FeatureCollection",
                    "features": [{
                        "type": "Feature",
                        "properties": {"shapeName": "Jaipur"},
                        "geometry": {"type": "Polygon", "coordinates": [[[75.5, 26.6], [76.2, 26.6], [76.2, 27.3], [75.5, 27.3], [75.5, 26.6]]]},
                    }],
                }),
                encoding="utf-8",
            )
            alias_map, _ = build_district_lookup(self.rj_cfg)
            bidx = RegionBoundaryIndex.from_geojson(geo, alias_map)
            col = OverturePlacesCollector(region_config=self.rj_cfg, cache_dir=Path(tmp), boundary_index=bidx, min_confidence=0.40)

            base = {
                "id": "rj-1",
                "confidence": 0.9,
                "operating_status": "open",
                "bbox": {"xmin": 75.8, "xmax": 75.8, "ymin": 26.9, "ymax": 26.9},
                "websites": [],
                "addresses": [],
                "sources": [{"dataset": "meta", "license": "CDLA-Permissive-2.0"}],
                "brand": None,
            }
            # Noise rejected
            self.assertIsNone(col.row_to_record({**base, "names": {"primary": "Ozone Residency"}, "basic_category": "historic_site", "taxonomy": {"primary": "historic_site"}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))
            self.assertIsNone(col.row_to_record({**base, "names": {"primary": "Shanti Housing Society"}, "basic_category": "lodging", "taxonomy": {"primary": "lodging"}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))
            self.assertIsNone(col.row_to_record({**base, "names": {"primary": "Apex Crane Service"}, "basic_category": "beach_equipment_rental", "taxonomy": {"primary": "beach_equipment_rental"}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))
            # Real heritage & hotels kept
            ok_palace = col.row_to_record({**base, "names": {"primary": "Hawa Mahal"}, "basic_category": "historic_site", "taxonomy": {"primary": "historic_site"}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00")
            self.assertIsNotNone(ok_palace)
            self.assertEqual(ok_palace["district"], "Jaipur")
            ok_hotel = col.row_to_record({**base, "names": {"primary": "Rambagh Palace Hotel"}, "basic_category": "lodging", "taxonomy": {"primary": "lodging"}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00")
            self.assertIsNotNone(ok_hotel)

    def test_rajasthan_step2_verification_rules(self) -> None:
        from Processing.region_rules import (
            RAJASTHAN_BEACH_QUARANTINE_IDS,
            RAJASTHAN_BORDER_STREAMS,
            RAJASTHAN_NEEDS_REVIEW,
            RAJASTHAN_NP_QUARANTINE_IDS,
            RAJASTHAN_OUT_OF_STATE_IDS,
            rajasthan_category_override,
        )

        self.assertEqual(len(RAJASTHAN_BEACH_QUARANTINE_IDS), 9)
        self.assertEqual(len(RAJASTHAN_OUT_OF_STATE_IDS), 17)
        self.assertEqual(len(RAJASTHAN_BORDER_STREAMS), 8)
        self.assertEqual(len(RAJASTHAN_NEEDS_REVIEW), 5)
        self.assertGreaterEqual(len(RAJASTHAN_NP_QUARANTINE_IDS), 15)
        self.assertEqual(rajasthan_category_override({"id": "ov_5a385f0d-4aad-4aa6-9917-e2d03a9feb5b", "category": "beach", "name": "Chopati at Jhalrapatan"})[0], "food_culture")
        self.assertEqual(rajasthan_category_override({"id": "ov_1", "category": "national_park", "name": "ITC Welcome Heritage Forest Lodge"})[0], "accommodation")
        self.assertEqual(rajasthan_category_override({"id": "ov_2", "category": "national_park", "name": "Badal Mahal"})[0], "monument")
        self.assertEqual(rajasthan_category_override({"id": "ov_3", "category": "national_park", "name": "Jhalana Leopard Reserve"})[0], "wildlife_sanctuary")

    def test_locality_category_guard_and_finalizer_helpers(self) -> None:
        from Processing.regional_verifier import categories_compatible
        from Scripts.finalize_region import (
            fold_diacritics,
            is_false_locality_evidence,
            is_remaining_poi_noise,
        )

        # Locality nodes MUST NOT verify specific POIs (temples, hotels, forts, stations, etc.)
        self.assertFalse(categories_compatible("religious", "locality"))
        self.assertFalse(categories_compatible("accommodation", "locality"))
        self.assertFalse(categories_compatible("transportation", "locality"))
        self.assertFalse(categories_compatible("fort", "locality"))
        self.assertFalse(categories_compatible("museum", "locality"))
        # Settlement-compatible categories are still allowed
        self.assertTrue(categories_compatible("tourist_attraction", "locality"))
        self.assertTrue(categories_compatible("hill_station", "locality"))
        self.assertTrue(categories_compatible("heritage_site", "locality"))

        # False locality evidence detector
        self.assertTrue(is_false_locality_evidence("religious", {"type": "bulk_cross_source_match", "source": "osm_places", "ref_id": "n1"}, {}))
        self.assertTrue(is_false_locality_evidence("religious", {"type": "bulk_cross_source_match", "source": "geonames_full", "ref_id": "999"}, {"999": ("लाडनू", None)}))
        self.assertFalse(is_false_locality_evidence("religious", {"type": "bulk_cross_source_match", "source": "openstreetmap", "ref_id": "n1"}, {}))
        self.assertFalse(is_false_locality_evidence("tourist_attraction", {"type": "bulk_cross_source_match", "source": "osm_places", "ref_id": "n1"}, {}))

        # Diacritic folding & remaining noise filter
        self.assertEqual(fold_diacritics("Galāi Sāgar"), "galai sagar")
        self.assertEqual(fold_diacritics("Nābhelu Tank"), "nabhelu tank")
        self.assertTrue(is_remaining_poi_noise({"id": "ov_1", "category": "accommodation", "subcategory": "lodging", "name": "Mansarovar Plaza PG Hostel for Boys"})[0])
        self.assertTrue(is_remaining_poi_noise({"id": "ov_2", "category": "heritage_site", "name": "PWD Choraha"})[0])
        self.assertFalse(is_remaining_poi_noise({"id": "ov_3", "category": "heritage_site", "name": "Statue Circle"})[0])
        self.assertFalse(is_remaining_poi_noise({"id": "ov_4", "category": "accommodation", "subcategory": "lodging", "name": "Hotel Taj Lake Palace"})[0])


if __name__ == "__main__":
    unittest.main()
