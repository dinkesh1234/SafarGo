"""Unit tests for Madhya Pradesh region config and alias mappings."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Processing.regional_pipeline import build_district_lookup, standardize_district


class MadhyaPradeshCollectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mp_cfg = json.loads((AI_ROOT / "Config" / "regions" / "madhya_pradesh.json").read_text(encoding="utf-8"))

    def test_mp_config_has_55_official_districts_across_10_divisions(self) -> None:
        districts = self.mp_cfg["districts"]
        self.assertEqual(len(districts), 55)
        self.assertEqual(len({d["division"] for d in districts}), 10)
        names = {d["name"] for d in districts}
        for newest in ("Mauganj", "Maihar", "Pandhurna", "Niwari", "Narmadapuram"):
            self.assertIn(newest, names)
        self.assertEqual(self.mp_cfg["local_lang"], "hi")
        self.assertEqual(self.mp_cfg["geonames_admin1"], "35")
        self.assertEqual(self.mp_cfg["osm_area_iso"], "IN-MP")
        self.assertGreaterEqual(len(self.mp_cfg["flagship_qids"]), 35)

    def test_mp_historical_district_aliases(self) -> None:
        alias_map, official_map = build_district_lookup(self.mp_cfg)
        self.assertEqual(standardize_district({"admin_label_raw": "Hoshangabad"}, alias_map, official_map), ("Narmadapuram", "Narmadapuram Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "East Nimar"}, alias_map, official_map), ("Khandwa", "Indore Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "West Nimar"}, alias_map, official_map), ("Khargone", "Indore Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Ashok Nagar"}, alias_map, official_map), ("Ashoknagar", "Gwalior Division"))
        self.assertEqual(standardize_district({"admin_label_raw": "Nimach"}, alias_map, official_map), ("Neemuch", "Ujjain Division"))


if __name__ == "__main__":
    unittest.main()
