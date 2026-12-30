"""Unit tests for Arunachal Pradesh & Sikkim configs, OSM boundaries, languages, and Step 2 rules."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Collectors.osm_collector import OSMOverpassCollector
from Processing.region_rules import (
    ARUNACHAL_PRADESH_COORD_FIXES,
    ARUNACHAL_PRADESH_NEEDS_REVIEW,
    ARUNACHAL_PRADESH_NP_QUARANTINE_IDS,
    ARUNACHAL_PRADESH_OUT_OF_STATE_IDS,
    SIKKIM_BORDER_OVERRIDES,
    SIKKIM_COORD_FIXES,
    SIKKIM_NEEDS_REVIEW,
    SIKKIM_NP_QUARANTINE_IDS,
    SIKKIM_OUT_OF_STATE_IDS,
    arunachal_pradesh_category_override,
    sikkim_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.regional_verifier import build_updated_gujarat_boundary_index


class ArunachalSikkimTests(unittest.TestCase):
    def test_arunachal_and_sikkim_step2_rules(self) -> None:
        # Arunachal Pradesh
        self.assertIn("oa_429854", ARUNACHAL_PRADESH_OUT_OF_STATE_IDS)  # Dinjan Airfield, Assam
        self.assertIn("osm_r21878901", ARUNACHAL_PRADESH_OUT_OF_STATE_IDS)  # Myanmar
        self.assertIn("oa_301059", ARUNACHAL_PRADESH_NP_QUARANTINE_IDS)  # [Duplicate] Itanagar heliport
        self.assertIn("wd_Q26791172", ARUNACHAL_PRADESH_NP_QUARANTINE_IDS)  # Dafla/Daphla dup
        self.assertEqual(ARUNACHAL_PRADESH_COORD_FIXES["wd_Q1815612"]["fix_coords"], (27.471771, 96.566444))
        self.assertEqual(ARUNACHAL_PRADESH_NEEDS_REVIEW["wd_Q6875597"]["new_status"], "CROSS_SOURCE_VERIFIED")
        self.assertEqual(arunachal_pradesh_category_override({"id": "ov_8d9ebdc6-8f92-43ce-9034-0b182c4f31a3"})[0], "wildlife_sanctuary")
        self.assertEqual(arunachal_pradesh_category_override({"id": "ov_2c8f313c-2711-4c6f-a48f-de800d177d5a"})[0], "lake_river")

        # Sikkim
        self.assertIn("oa_46563", SIKKIM_OUT_OF_STATE_IDS)  # Pedong Helipad, WB
        self.assertIn("osm_r9258262", SIKKIM_OUT_OF_STATE_IDS)  # Singalila NP, WB
        self.assertIn("ov_68bfafb9-f2da-424a-9ad6-eac5c733f079", SIKKIM_NP_QUARANTINE_IDS)
        self.assertEqual(SIKKIM_COORD_FIXES["wd_Q7186635"]["fix_coords"], (27.412907, 88.583877))
        self.assertEqual(SIKKIM_COORD_FIXES["wd_Q7687208"]["fix_coords"], (27.308167, 88.298252))
        self.assertEqual(SIKKIM_BORDER_OVERRIDES["wd_Q499714"][0], "Gangtok")
        self.assertEqual(SIKKIM_BORDER_OVERRIDES["wd_Q82019"][0], "Mangan")
        self.assertEqual(SIKKIM_NEEDS_REVIEW["wd_Q5310691"]["new_status"], "CROSS_SOURCE_VERIFIED")
        self.assertEqual(sikkim_category_override({"id": "ov_2260babf-a194-4d1f-838f-cbbe06d55c84"})[0], "waterfall")
        self.assertEqual(sikkim_category_override({"id": "ov_cfb9525f-7e5d-4798-9d76-a8689421a44c"})[0], "wildlife_sanctuary")

    def test_arunachal_and_sikkim_configs_cover_all_official_districts(self) -> None:
        ar = json.loads((AI_ROOT / "Config" / "regions" / "arunachal_pradesh.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ar["districts"]), 28)
        self.assertEqual(ar["state_qid"], "Q1162")
        self.assertEqual(ar["osm_area_iso"], "IN-AR")
        self.assertEqual(ar["geonames_admin1"], "30")
        ar_names = {d["name"] for d in ar["districts"]}
        for required in ("Keyi Panyor", "Bichom", "Itanagar Capital Complex", "Shi Yomi", "Pakke-Kessang"):
            self.assertIn(required, ar_names)
        ar_alias, ar_off = build_district_lookup(ar)
        self.assertEqual(standardize_district({"admin_label_raw": "Mechuka"}, ar_alias, ar_off)[0], "Shi Yomi")
        self.assertEqual(standardize_district({"admin_label_raw": "Itanagar"}, ar_alias, ar_off)[0], "Itanagar Capital Complex")

        sk = json.loads((AI_ROOT / "Config" / "regions" / "sikkim.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sk["districts"]), 6)
        self.assertEqual(sk["state_qid"], "Q1505")
        self.assertEqual(sk["osm_area_iso"], "IN-SK")
        self.assertEqual(sk["geonames_admin1"], "29")
        self.assertEqual(sk["local_lang"], "ne")
        sk_alias, sk_off = build_district_lookup(sk)
        self.assertEqual(standardize_district({"admin_label_raw": "East Sikkim"}, sk_alias, sk_off)[0], "Gangtok")
        self.assertEqual(standardize_district({"admin_label_raw": "West Sikkim"}, sk_alias, sk_off)[0], "Gyalshing")
        self.assertEqual(standardize_district({"admin_label_raw": "Pakyong"}, sk_alias, sk_off)[0], "Pakyong")
        self.assertEqual(standardize_district({"admin_label_raw": "Soreng"}, sk_alias, sk_off)[0], "Soreng")

    def test_arunachal_and_sikkim_osm_boundaries_exclude_neighbors(self) -> None:
        data_root = AI_ROOT.parent / "AI Data" / "Metadata"
        gb = data_root / "_shared_cache" / "geoBoundaries-IND-ADM2_simplified.geojson"
        ar_osm = data_root / "India" / "Arunachal Pradesh" / "cache" / "osm_arunachal_pradesh_districts.json"
        sk_osm = data_root / "India" / "Sikkim" / "cache" / "osm_sikkim_districts.json"
        if not (gb.is_file() and ar_osm.is_file() and sk_osm.is_file()):
            self.skipTest("Arunachal/Sikkim OSM boundary caches not present")

        ar = json.loads((AI_ROOT / "Config" / "regions" / "arunachal_pradesh.json").read_text(encoding="utf-8"))
        ar_alias, _ = build_district_lookup(ar)
        ar_idx, ar_src = build_updated_gujarat_boundary_index(gb, ar_osm, ar_alias)
        self.assertEqual(sum(1 for v in ar_src.values() if v.startswith("osm_admin_level_5")), 27)
        self.assertEqual(ar_idx.lookup(27.5864, 91.8575)[0], "Tawang")
        self.assertEqual(ar_idx.lookup(27.5417, 93.8161)[0], "Lower Subansiri")
        # Guwahati (Assam), Dibrugarh (Assam), and Trashigang (Bhutan) must NOT fall inside Arunachal Pradesh
        self.assertIsNone(ar_idx.lookup(26.1445, 91.7362))
        self.assertIsNone(ar_idx.lookup(27.4728, 94.9120))
        self.assertIsNone(ar_idx.lookup(27.3331, 91.5542))

        sk = json.loads((AI_ROOT / "Config" / "regions" / "sikkim.json").read_text(encoding="utf-8"))
        sk_alias, _ = build_district_lookup(sk)
        sk_idx, sk_src = build_updated_gujarat_boundary_index(gb, sk_osm, sk_alias)
        self.assertEqual(sum(1 for v in sk_src.values() if v.startswith("osm_admin_level_5")), 6)
        self.assertEqual(sk_idx.lookup(27.3389, 88.6065)[0], "Gangtok")
        self.assertEqual(sk_idx.lookup(27.2325, 88.5883)[0], "Pakyong")
        # Darjeeling (WB), Kalimpong (WB), Taplejung (Nepal), and Thimphu (Bhutan) must NOT fall inside Sikkim
        self.assertIsNone(sk_idx.lookup(27.0410, 88.2663))
        self.assertIsNone(sk_idx.lookup(27.0594, 88.4695))
        self.assertIsNone(sk_idx.lookup(27.3500, 87.6667))
        self.assertIsNone(sk_idx.lookup(27.4728, 89.6393))

    def test_osm_preserves_bhutia_lepcha_monpa_nepali_tibetan_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-SK", country="India", state="Sikkim")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 999,
                    "lat": 27.3389,
                    "lon": 88.6065,
                    "tags": {
                        "name": "Gangtok",
                        "name:en": "Gangtok",
                        "name:ne": "गान्तोक",
                        "name:sip": "སྒང་ཏོག",
                        "name:lep": "Gangtok Lepcha",
                        "name:bo": "གང་ཏོག་",
                        "name:twm": "Tawang Monpa Test",
                        "name:kkf": "Kalaktang Monpa Test",
                        "tourism": "viewpoint",
                    },
                },
                "tourist_attraction",
                "2026-12-30T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            for expected in ("गान्तोक", "སྒང་ཏོག", "Gangtok Lepcha", "གང་ཏོག་", "Tawang Monpa Test", "Kalaktang Monpa Test"):
                self.assertIn(expected, rec["alternative_names"])
