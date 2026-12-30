"""Unit tests for Assam & Meghalaya Steps 2-5 rules and Manipur & Mizoram Step 1 configs & boundaries."""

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
    ASSAM_BEACH_QUARANTINE_IDS,
    ASSAM_BORDER_DAMS,
    ASSAM_MULTILINGUAL_FIXES,
    ASSAM_NEEDS_REVIEW,
    ASSAM_NP_QUARANTINE_IDS,
    ASSAM_OUT_OF_STATE_IDS,
    MEGHALAYA_COORD_FIXES,
    MEGHALAYA_NP_QUARANTINE_IDS,
    MEGHALAYA_OUT_OF_STATE_IDS,
    assam_category_override,
    meghalaya_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.regional_verifier import build_updated_gujarat_boundary_index
from Scripts.finalize_region import is_remaining_poi_noise


class NortheastStatesTests(unittest.TestCase):
    def test_assam_and_meghalaya_step2_rules(self) -> None:
        # Assam checks
        self.assertIn("osm_r8756010", ASSAM_OUT_OF_STATE_IDS)  # Intangki NP (Nagaland)
        self.assertIn("ov_ebfb2ac8-8f8b-445b-a41f-fad41e66648a", ASSAM_OUT_OF_STATE_IDS)  # Kazinag NP (J&K)
        self.assertIn("ov_7c298df0-5145-4388-ba09-4013db6f2cf9", ASSAM_BEACH_QUARANTINE_IDS)  # Elephanta Beach Andaman
        self.assertIn("osm_n13382957530", ASSAM_NP_QUARANTINE_IDS)  # oegabouga cave vandalism
        self.assertEqual(set(ASSAM_BORDER_DAMS.keys()), {"osm_w1316999792", "osm_w1385974827"})
        self.assertEqual(ASSAM_NEEDS_REVIEW["wd_Q18109000"]["fix_coords"], (26.8802, 93.7193))
        self.assertEqual(ASSAM_MULTILINGUAL_FIXES["gn_1256287"]["name_mr"], "शिलचर")
        self.assertIsNone(ASSAM_MULTILINGUAL_FIXES["oa_26501"]["name_mr"])
        self.assertEqual(assam_category_override({"id": "gn_1264230"})[0], "lake_river")
        self.assertEqual(assam_category_override({"id": "ov_9a6c4988-877a-4045-bc8b-1380b8b73526"})[0], "wildlife_sanctuary")

        # Meghalaya checks
        self.assertIn("ov_7b9c17d3-11d7-491d-bd4e-f3c4077f546f", MEGHALAYA_OUT_OF_STATE_IDS)  # Royal Manas, Bhutan
        self.assertIn("osm_w366312379", MEGHALAYA_OUT_OF_STATE_IDS)  # Takerghat, Bangladesh
        self.assertIn("ov_2e458b39-f615-4bdd-bb53-07eefa164340", MEGHALAYA_NP_QUARANTINE_IDS)  # Chinese dup
        self.assertEqual(MEGHALAYA_COORD_FIXES["wd_Q5242368"]["fix_coords"], (25.185634, 92.021572))
        self.assertEqual(MEGHALAYA_COORD_FIXES["wd_Q3174875"]["fix_coords"], (25.475391, 90.37552))
        self.assertEqual(meghalaya_category_override({"id": "osm_w1267088172"})[0], "cave")
        self.assertEqual(meghalaya_category_override({"id": "ov_946c6763-48c8-4d53-99c7-086755c894b9"})[0], "tourist_attraction")
        self.assertEqual(meghalaya_category_override({"id": "ov_a517ea10-7f05-4c26-ad99-b19b9b80f58e"})[0], "waterfall")

    def test_manipur_and_mizoram_configs_cover_all_official_districts(self) -> None:
        mn = json.loads((AI_ROOT / "Config" / "regions" / "manipur.json").read_text(encoding="utf-8"))
        self.assertEqual(len(mn["districts"]), 16)
        self.assertEqual(mn["state_qid"], "Q1193")
        self.assertEqual(mn["osm_area_iso"], "IN-MN")
        self.assertEqual(mn["geonames_admin1"], "17")
        self.assertEqual(mn["local_lang"], "mni")
        mn_alias, mn_off = build_district_lookup(mn)
        self.assertEqual(standardize_district({"admin_label_raw": "Moirang"}, mn_alias, mn_off)[0], "Bishnupur")
        self.assertEqual(standardize_district({"admin_label_raw": "Moreh"}, mn_alias, mn_off)[0], "Tengnoupal")
        self.assertEqual(standardize_district({"admin_label_raw": "ꯀꯥꯛꯆꯤꯡ"}, mn_alias, mn_off)[0], "Kakching")
        # Siju Wildlife Sanctuary (Meghalaya) must NOT be in Manipur flagships
        self.assertNotIn("Q109974038", mn["flagship_qids"])

        mz = json.loads((AI_ROOT / "Config" / "regions" / "mizoram.json").read_text(encoding="utf-8"))
        self.assertEqual(len(mz["districts"]), 11)
        self.assertEqual(mz["state_qid"], "Q1502")
        self.assertEqual(mz["osm_area_iso"], "IN-MZ")
        self.assertEqual(mz["geonames_admin1"], "31")
        self.assertEqual(mz["local_lang"], "lus")
        mz_names = {d["name"] for d in mz["districts"]}
        for required in ("Hnahthial", "Khawzawl", "Saitual", "Siaha"):
            self.assertIn(required, mz_names)
        mz_alias, mz_off = build_district_lookup(mz)
        self.assertEqual(standardize_district({"admin_label_raw": "Saiha"}, mz_alias, mz_off)[0], "Siaha")

    def test_manipur_and_mizoram_osm_boundaries_exclude_neighbors(self) -> None:
        data_root = AI_ROOT.parent / "AI Data" / "Metadata"
        gb = data_root / "_shared_cache" / "geoBoundaries-IND-ADM2_simplified.geojson"
        mn_osm = data_root / "India" / "Manipur" / "cache" / "osm_manipur_districts.json"
        mz_osm = data_root / "India" / "Mizoram" / "cache" / "osm_mizoram_districts.json"
        if not (gb.is_file() and mn_osm.is_file() and mz_osm.is_file()):
            self.skipTest("Manipur/Mizoram OSM boundary caches not present")

        mn = json.loads((AI_ROOT / "Config" / "regions" / "manipur.json").read_text(encoding="utf-8"))
        mn_alias, _ = build_district_lookup(mn)
        mn_idx, mn_src = build_updated_gujarat_boundary_index(gb, mn_osm, mn_alias)
        self.assertEqual(sum(1 for v in mn_src.values() if v.startswith("osm_admin_level_5")), 16)
        self.assertEqual(mn_idx.lookup(24.8170, 93.9368)[0], "Imphal West")  # Imphal
        self.assertEqual(mn_idx.lookup(24.2500, 94.3000)[0], "Tengnoupal")  # Moreh
        # Kohima (Nagaland), Silchar (Assam), and Kalay/Myanmar must NOT fall inside Manipur
        self.assertIsNone(mn_idx.lookup(25.6751, 94.1086))
        self.assertIsNone(mn_idx.lookup(24.8333, 92.7789))
        self.assertIsNone(mn_idx.lookup(23.1942, 94.0510))

        mz = json.loads((AI_ROOT / "Config" / "regions" / "mizoram.json").read_text(encoding="utf-8"))
        mz_alias, _ = build_district_lookup(mz)
        mz_idx, mz_src = build_updated_gujarat_boundary_index(gb, mz_osm, mz_alias)
        self.assertEqual(sum(1 for v in mz_src.values() if v.startswith("osm_admin_level_5")), 11)
        self.assertEqual(mz_idx.lookup(23.7271, 92.7176)[0], "Aizawl")  # Aizawl
        self.assertEqual(mz_idx.lookup(22.4892, 92.9794)[0], "Siaha")   # Siaha
        # Silchar (Assam), Rih Dil (Myanmar), and Rangamati (Bangladesh) must NOT fall inside Mizoram
        self.assertIsNone(mz_idx.lookup(24.8333, 92.7789))
        self.assertIsNone(mz_idx.lookup(23.3414, 93.3944))
        self.assertIsNone(mz_idx.lookup(22.6533, 92.1789))

    def test_osm_preserves_meitei_mizo_bodo_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-MN", country="India", state="Manipur")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 777,
                    "lat": 24.808,
                    "lon": 93.942,
                    "tags": {
                        "name": "Kangla Fort",
                        "name:en": "Kangla Fort",
                        "name:mni": "ꯀꯪꯂꯥ",
                        "name:lus": "Kangla Kulh",
                        "name:brx": "कांग्ला",
                        "historic": "fort",
                    },
                },
                "fort",
                "2026-12-30T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            for expected in ("ꯀꯪꯂꯥ", "Kangla Kulh", "कांग्ला"):
                self.assertIn(expected, rec["alternative_names"])

    def test_student_hostel_noise_filter_handles_hostel_subcategory(self) -> None:
        flagged, reason = is_remaining_poi_noise({
            "id": "ov_test_1",
            "name": "NEHU Girls Hostel",
            "category": "accommodation",
            "subcategory": "hostel",
        })
        self.assertTrue(flagged)
        self.assertEqual(reason, "non_travel_student_pg_or_college_in_lodging")
        keep, _ = is_remaining_poi_noise({
            "id": "ov_test_2",
            "name": "Zostel Shillong",
            "category": "accommodation",
            "subcategory": "hostel",
        })
        self.assertFalse(keep)
