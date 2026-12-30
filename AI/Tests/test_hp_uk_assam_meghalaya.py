"""Unit tests for HP/UK Step 2-5 rules, elevation fixes, and Assam/Meghalaya configs & boundaries."""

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
    HIMACHAL_PRADESH_ELEVATION_FIXES,
    HIMACHAL_PRADESH_NEEDS_REVIEW,
    HIMACHAL_PRADESH_NP_QUARANTINE_IDS,
    HIMACHAL_PRADESH_OUT_OF_STATE_IDS,
    UTTARAKHAND_BEACH_QUARANTINE_IDS,
    UTTARAKHAND_ELEVATION_FIXES,
    UTTARAKHAND_NEEDS_REVIEW,
    UTTARAKHAND_NP_QUARANTINE_IDS,
    UTTARAKHAND_OUT_OF_STATE_IDS,
    himachal_pradesh_category_override,
    uttarakhand_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.regional_verifier import build_updated_gujarat_boundary_index


class HimachalUttarakhandAssamMeghalayaTests(unittest.TestCase):
    def test_himachal_and_uttarakhand_step2_rules_and_elevation_fixes(self) -> None:
        # Himachal Pradesh checks
        self.assertIn("osm_r8777786", HIMACHAL_PRADESH_OUT_OF_STATE_IDS)
        self.assertIn("osm_w666664869", HIMACHAL_PRADESH_OUT_OF_STATE_IDS)
        self.assertIn("ov_f4d1d0c3-a46e-43e8-acca-fb466a79c0dc", HIMACHAL_PRADESH_NP_QUARANTINE_IDS)
        self.assertEqual(len(HIMACHAL_PRADESH_NEEDS_REVIEW), 5)
        self.assertEqual(HIMACHAL_PRADESH_NEEDS_REVIEW["wd_Q14229383"]["fix_coords"], (31.966923, 77.880699))
        self.assertEqual(HIMACHAL_PRADESH_NEEDS_REVIEW["wd_Q1544213"]["fix_coords"], (31.733333, 77.55))
        self.assertEqual(HIMACHAL_PRADESH_ELEVATION_FIXES["wd_Q25302995"]["elevation_m"], 2850.0)
        self.assertEqual(himachal_pradesh_category_override({"id": "gn_10686963"})[0], "lake_river")
        self.assertEqual(himachal_pradesh_category_override({"id": "ov_b323a50c-650d-4eca-b787-2c0f3ae8499c"})[0], "wildlife_sanctuary")

        # Uttarakhand checks
        self.assertIn("osm_w1124671305", UTTARAKHAND_OUT_OF_STATE_IDS)  # Api Nampa (Nepal)
        self.assertIn("osm_w668611261", UTTARAKHAND_OUT_OF_STATE_IDS)   # Hastinapur WLS (UP)
        self.assertIn("ov_cccfd715-f8e6-4bac-a58d-c439f1ac6a78", UTTARAKHAND_BEACH_QUARANTINE_IDS)
        self.assertIn("ov_982f1e70-b1ab-4bcf-8bff-fe4c3c9e78c6", UTTARAKHAND_NP_QUARANTINE_IDS)
        self.assertEqual(len(UTTARAKHAND_NEEDS_REVIEW), 19)
        self.assertEqual(UTTARAKHAND_NEEDS_REVIEW["wd_Q5104884"]["fix_coords"], (30.4855, 79.1983))
        self.assertEqual(UTTARAKHAND_ELEVATION_FIXES["wd_Q27962436"]["elevation_m"], 3800.0)
        self.assertIsNone(UTTARAKHAND_ELEVATION_FIXES["wd_Q7426366"]["elevation_m"])
        self.assertIsNone(UTTARAKHAND_ELEVATION_FIXES["osm_n7012272745"]["elevation_m"])
        self.assertEqual(uttarakhand_category_override({"id": "osm_w378809230"})[0], "lake_river")
        self.assertEqual(uttarakhand_category_override({"id": "ov_0c49bbed-c29a-468e-9889-d72f3a0e5f3b"})[0], "waterfall")

    def test_assam_and_meghalaya_configs_cover_all_official_districts(self) -> None:
        asm = json.loads((AI_ROOT / "Config" / "regions" / "assam.json").read_text(encoding="utf-8"))
        self.assertEqual(len(asm["districts"]), 35)
        self.assertEqual(asm["state_qid"], "Q1164")
        self.assertEqual(asm["osm_area_iso"], "IN-AS")
        self.assertEqual(asm["geonames_admin1"], "03")
        as_names = {d["name"] for d in asm["districts"]}
        self.assertIn("Sribhumi", as_names)
        self.assertIn("Bajali", as_names)
        self.assertIn("Tamulpur", as_names)
        as_alias, as_off = build_district_lookup(asm)
        self.assertEqual(standardize_district({"admin_label_raw": "Karimganj"}, as_alias, as_off)[0], "Sribhumi")
        self.assertEqual(standardize_district({"admin_label_raw": "Marigaon"}, as_alias, as_off)[0], "Morigaon")

        ml = json.loads((AI_ROOT / "Config" / "regions" / "meghalaya.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ml["districts"]), 12)
        self.assertEqual(ml["state_qid"], "Q1195")
        self.assertEqual(ml["osm_area_iso"], "IN-ML")
        self.assertEqual(ml["geonames_admin1"], "18")
        ml_names = {d["name"] for d in ml["districts"]}
        self.assertIn("Eastern West Khasi Hills", ml_names)
        self.assertIn("Ri-Bhoi", ml_names)

    def test_assam_and_meghalaya_osm_boundaries_exclude_neighbors(self) -> None:
        data_root = AI_ROOT.parent / "AI Data" / "Metadata"
        gb = data_root / "_shared_cache" / "geoBoundaries-IND-ADM2_simplified.geojson"
        as_osm = data_root / "India" / "Assam" / "cache" / "osm_assam_districts.json"
        ml_osm = data_root / "India" / "Meghalaya" / "cache" / "osm_meghalaya_districts.json"
        if not (gb.is_file() and as_osm.is_file() and ml_osm.is_file()):
            self.skipTest("Assam/Meghalaya OSM boundary caches not present")

        asm = json.loads((AI_ROOT / "Config" / "regions" / "assam.json").read_text(encoding="utf-8"))
        as_alias, _ = build_district_lookup(asm)
        as_idx, as_src = build_updated_gujarat_boundary_index(gb, as_osm, as_alias)
        self.assertEqual(sum(1 for v in as_src.values() if v.startswith("osm_admin_level_5")), 35)
        self.assertEqual(as_idx.lookup(26.1445, 91.7362)[0], "Kamrup Metropolitan")  # Guwahati
        self.assertEqual(as_idx.lookup(24.8686, 92.3578)[0], "Sribhumi")  # Sribhumi / Karimganj
        # Shillong (Meghalaya) and Sylhet (Bangladesh) must NOT fall inside Assam.
        self.assertIsNone(as_idx.lookup(25.5788, 91.8933))
        self.assertIsNone(as_idx.lookup(24.8949, 91.8687))

        ml = json.loads((AI_ROOT / "Config" / "regions" / "meghalaya.json").read_text(encoding="utf-8"))
        ml_alias, _ = build_district_lookup(ml)
        ml_idx, ml_src = build_updated_gujarat_boundary_index(gb, ml_osm, ml_alias)
        self.assertEqual(sum(1 for v in ml_src.values() if v.startswith("osm_admin_level_5")), 12)
        self.assertEqual(ml_idx.lookup(25.5788, 91.8933)[0], "East Khasi Hills")  # Shillong
        self.assertEqual(ml_idx.lookup(25.5142, 90.2024)[0], "West Garo Hills")   # Tura
        # Guwahati (Assam) and Sylhet (Bangladesh) must NOT fall inside Meghalaya.
        self.assertIsNone(ml_idx.lookup(26.1445, 91.7362))
        self.assertIsNone(ml_idx.lookup(24.8949, 91.8687))

    def test_osm_preserves_northeast_multilingual_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-AS", country="India", state="Assam")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 909,
                    "lat": 26.1665,
                    "lon": 91.7055,
                    "tags": {
                        "name": "Kamakhya Temple",
                        "name:en": "Kamakhya Temple",
                        "name:as": "কামাখ্যা মন্দিৰ",
                        "name:bn": "কামাখ্যা মন্দির",
                        "name:kha": "Shillong",
                        "name:grt": "Tura",
                        "amenity": "place_of_worship",
                    },
                },
                "religious",
                "2026-12-29T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            for expected in ("কামাখ্যা মন্দিৰ", "কামাখ্যা মন্দির", "Shillong", "Tura"):
                self.assertIn(expected, rec["alternative_names"])
