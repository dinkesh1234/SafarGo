"""Unit tests for KL/GA Step 2 rules, PII redaction, PB/HR 23-district configs, and collector fixes."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.geonames_collector import GeoNamesCollector
from Collectors.osm_collector import OSMOverpassCollector, classify_osm_tags
from Processing.privacy_filter import redact_pii_text, scan_and_filter_privacy
from Processing.region_rules import (
    GOA_BEACH_QUARANTINE_IDS,
    GOA_CONFLICT_FIXES,
    GOA_NEEDS_REVIEW,
    KERALA_BEACH_QUARANTINE_IDS,
    KERALA_NEEDS_REVIEW,
    KERALA_NP_QUARANTINE_IDS,
    KERALA_OUT_OF_STATE_IDS,
    goa_category_override,
    kerala_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.regional_verifier import build_updated_gujarat_boundary_index


class KeralaGoaPunjabHaryanaTests(unittest.TestCase):
    def test_kerala_and_goa_step2_rules(self) -> None:
        self.assertIn("gn_1264403", KERALA_OUT_OF_STATE_IDS)
        self.assertIn("osm_w159049291", KERALA_OUT_OF_STATE_IDS)
        self.assertIn("ov_59b28e87-99ea-4ff0-b750-55c8a4fbc166", KERALA_BEACH_QUARANTINE_IDS)
        self.assertIn("osm_w799399275", KERALA_NP_QUARANTINE_IDS)
        self.assertEqual(len(KERALA_NEEDS_REVIEW), 11)
        self.assertEqual(KERALA_NEEDS_REVIEW["wd_Q23808104"]["fix_coords"], (9.37413, 77.00182))
        self.assertEqual(kerala_category_override({"id": "wd_Q7144690"})[0], "hill_station")

        self.assertIn("ov_442036e7-bac1-4dc1-b5af-2e6d5d5b6f88", GOA_BEACH_QUARANTINE_IDS)
        self.assertEqual(len(GOA_NEEDS_REVIEW), 3)
        self.assertEqual(GOA_CONFLICT_FIXES["wd_Q7489022"]["fix_coords"], (15.395832, 73.967768))
        self.assertEqual(goa_category_override({"id": "osm_n12177771408"})[0], "religious")
        self.assertEqual(
            goa_category_override({"id": "ov_x", "category": "beach", "name": "Test Beach Shack"})[0],
            "food_culture",
        )

    def test_osm_wayside_shrine_and_punjabi_name_preservation(self) -> None:
        self.assertEqual(classify_osm_tags({"historic": "wayside_shrine"}, "fort"), ("religious", "historic.wayside_shrine"))
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-PB", country="India", state="Punjab")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 101,
                    "lat": 31.62,
                    "lon": 74.8765,
                    "tags": {
                        "name": "Harmandir Sahib",
                        "name:en": "Golden Temple",
                        "name:pa": "ਹਰਿਮੰਦਰ ਸਾਹਿਬ",
                        "name:hi": "स्वर्ण मंदिर",
                        "amenity": "place_of_worship",
                    },
                },
                "religious",
                "2026-12-29T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertIn("ਹਰਿਮੰਦਰ ਸਾਹਿਬ", rec["alternative_names"])
            self.assertEqual(rec["name_hi"], "स्वर्ण मंदिर")
            self.assertEqual(rec["category"], "religious")

    def test_privacy_redaction_clears_phone_in_evidence(self) -> None:
        redacted, changed = redact_pii_text("kiara bnb home 8888852400")
        self.assertTrue(changed)
        self.assertNotIn("8888852400", redacted)
        ok, _ = scan_and_filter_privacy({"verification_evidence": [{"name_matched": redacted}]})
        self.assertTrue(ok)

    def test_punjab_and_haryana_configs_cover_23_official_districts_each(self) -> None:
        pb = json.loads((AI_ROOT / "Config" / "regions" / "punjab.json").read_text(encoding="utf-8"))
        self.assertEqual(len(pb["districts"]), 23)
        pb_names = {d["name"] for d in pb["districts"]}
        self.assertIn("Malerkotla", pb_names)
        self.assertNotIn("Chandigarh", pb_names)
        self.assertEqual(pb["local_lang"], "pa")
        self.assertEqual(pb["geonames_admin1"], "23")
        self.assertEqual(pb["osm_area_iso"], "IN-PB")
        self.assertGreaterEqual(len(pb["flagship_qids"]), 30)
        pb_alias, pb_off = build_district_lookup(pb)
        self.assertEqual(standardize_district({"admin_label_raw": "Ajitgarh"}, pb_alias, pb_off)[0], "Sahibzada Ajit Singh Nagar")

        hr = json.loads((AI_ROOT / "Config" / "regions" / "haryana.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hr["districts"]), 23)
        hr_names = {d["name"] for d in hr["districts"]}
        self.assertIn("Hansi", hr_names)
        self.assertNotIn("Chandigarh", hr_names)
        self.assertEqual(hr["local_lang"], "hi")
        self.assertEqual(hr["geonames_admin1"], "10")
        self.assertEqual(hr["osm_area_iso"], "IN-HR")
        self.assertGreaterEqual(len(hr["flagship_qids"]), 30)
        hr_alias, hr_off = build_district_lookup(hr)
        self.assertEqual(standardize_district({"admin_label_raw": "Gurgaon"}, hr_alias, hr_off)[0], "Gurugram")
        self.assertEqual(standardize_district({"admin_label_raw": "Narnaund"}, hr_alias, hr_off)[0], "Hansi")

    def test_haryana_hansi_boundary_overlay_matches_if_cached(self) -> None:
        data_root = AI_ROOT.parent / "AI Data" / "Metadata"
        gb = data_root / "_shared_cache" / "geoBoundaries-IND-ADM2_simplified.geojson"
        hr_osm = data_root / "India" / "Haryana" / "cache" / "osm_haryana_districts.json"
        if not (gb.is_file() and hr_osm.is_file()):
            self.skipTest("Haryana OSM boundary cache not present")
        hr = json.loads((AI_ROOT / "Config" / "regions" / "haryana.json").read_text(encoding="utf-8"))
        hr_alias, _ = build_district_lookup(hr)
        bidx, bsrc = build_updated_gujarat_boundary_index(gb, hr_osm, hr_alias)
        self.assertIn("Hansi", bsrc)
        # Hansi town (~29.097, 75.963) must resolve to Hansi, Hisar city (~29.149, 75.721) to Hisar.
        self.assertEqual(bidx.lookup(29.097, 75.963)[0], "Hansi")
        self.assertEqual(bidx.lookup(29.149, 75.721)[0], "Hisar")
        # Chandigarh UT (30.733, 76.779) must NOT fall inside Haryana.
        self.assertIsNone(bidx.lookup(30.733, 76.779))

    def test_geonames_does_not_misassign_devanagari_to_marathi_for_punjabi(self) -> None:
        gn = GeoNamesCollector(cache_dir=Path("."), admin1_code="23", country="India", state="Punjab", local_lang="pa")
        self.assertEqual(gn.local_lang, "pa")

    def test_himachal_and_uttarakhand_configs_and_himalayan_osm_tags(self) -> None:
        hp = json.loads((AI_ROOT / "Config" / "regions" / "himachal_pradesh.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hp["districts"]), 12)
        self.assertEqual(hp["osm_area_iso"], "IN-HP")
        self.assertEqual(hp["geonames_admin1"], "11")
        self.assertEqual(hp["ourairports_regions"], ["IN-HP"])
        self.assertGreaterEqual(len(hp["flagship_qids"]), 35)

        uk = json.loads((AI_ROOT / "Config" / "regions" / "uttarakhand.json").read_text(encoding="utf-8"))
        self.assertEqual(len(uk["districts"]), 13)
        self.assertEqual(uk["osm_area_iso"], "IN-UK")
        self.assertEqual(uk["geonames_admin1"], "39")
        self.assertEqual(uk["ourairports_regions"], ["IN-UT"])
        self.assertGreaterEqual(len(uk["flagship_qids"]), 35)
        uk_alias, uk_off = build_district_lookup(uk)
        self.assertEqual(standardize_district({"admin_label_raw": "Garhwāl"}, uk_alias, uk_off)[0], "Pauri Garhwal")

        self.assertEqual(classify_osm_tags({"natural": "valley"}, "tourist_attraction"), ("mountain_trek", "natural.valley"))
        self.assertEqual(classify_osm_tags({"natural": "glacier"}, "tourist_attraction"), ("mountain_trek", "natural.glacier"))
        self.assertEqual(classify_osm_tags({"natural": "saddle"}, "tourist_attraction"), ("mountain_trek", "natural.saddle"))
        self.assertEqual(classify_osm_tags({"mountain_pass": "yes"}, "tourist_attraction"), ("mountain_trek", "mountain_pass"))

        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-HP", country="India", state="Himachal Pradesh")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 555,
                    "lat": 32.3716,
                    "lon": 77.2466,
                    "tags": {"name": "Rohtang Pass", "name:hi": "रोहतांग दर्रा", "mountain_pass": "yes", "ele": "3978"},
                },
                "mountain_trek",
                "2026-12-29T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertEqual(rec["elevation_m"], 3978.0)
            self.assertEqual(rec["name_hi"], "रोहतांग दर्रा")
            # Never fabricate seasonal availability or accessibility when absent from source tags.
            self.assertIsNone(rec["best_visiting_season"])
            self.assertIsNone(rec["accessibility_info"])
