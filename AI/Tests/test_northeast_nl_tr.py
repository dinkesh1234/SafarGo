"""Unit tests for Nagaland & Tripura configs, OSM boundaries, regional languages, and Step 2 rules."""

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
    NAGALAND_BORDER_OVERRIDES,
    NAGALAND_COORD_FIXES,
    NAGALAND_NEEDS_REVIEW,
    NAGALAND_NP_QUARANTINE_IDS,
    NAGALAND_OUT_OF_STATE_IDS,
    TRIPURA_BORDER_OVERRIDES,
    TRIPURA_COORD_FIXES,
    TRIPURA_MULTILINGUAL_FIXES,
    TRIPURA_NEEDS_REVIEW,
    TRIPURA_NP_QUARANTINE_IDS,
    TRIPURA_OUT_OF_STATE_IDS,
    nagaland_category_override,
    tripura_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.regional_verifier import build_updated_gujarat_boundary_index


class NagalandTripuraTests(unittest.TestCase):
    def test_nagaland_and_tripura_step2_rules(self) -> None:
        # Nagaland checks
        self.assertIn("osm_w681474779", NAGALAND_OUT_OF_STATE_IDS)  # Jiri-Makru WLS (Manipur)
        self.assertIn("ov_a353198a-97c4-4bad-8e32-67389c923285", NAGALAND_OUT_OF_STATE_IDS)  # Karbi Anglong, Assam
        self.assertIn("ov_652eb863-47bc-43ad-8e32-4482b2fa29f5", NAGALAND_NP_QUARANTINE_IDS)
        self.assertEqual(NAGALAND_COORD_FIXES["wd_Q107410293"]["fix_coords"], (25.676389, 94.109167))
        self.assertEqual(NAGALAND_COORD_FIXES["wd_Q21076407"]["fix_coords"], (26.232322, 94.26094))
        self.assertEqual(NAGALAND_BORDER_OVERRIDES["wd_Q8536271"][0], "Kiphire")
        self.assertEqual(NAGALAND_NEEDS_REVIEW["wd_Q107410293"]["new_status"], "CROSS_SOURCE_VERIFIED")
        self.assertEqual(nagaland_category_override({"id": "ov_da696f38-fbc9-4940-89ae-4e1261f5346c"})[0], "wildlife_sanctuary")
        self.assertEqual(nagaland_category_override({"id": "ov_74701b2f-fd29-433d-b213-a4f541d2a9bb"})[0], "lake_river")

        # Tripura checks
        self.assertIn("ov_5b99c88d-b04b-40cd-8802-bddb09236429", TRIPURA_OUT_OF_STATE_IDS)  # Chattbir Zoo, Punjab
        self.assertIn("ov_92e7e550-4fac-4563-b494-b9d1149a2b52", TRIPURA_OUT_OF_STATE_IDS)  # Nupilal, Manipur
        self.assertIn("ov_dc1da15d-3599-41c6-b513-588fa4325405", TRIPURA_NP_QUARANTINE_IDS)
        self.assertEqual(TRIPURA_COORD_FIXES["wd_Q5618257"]["fix_coords"], (23.602, 91.807626))
        self.assertEqual(TRIPURA_COORD_FIXES["wd_Q7844042"]["fix_coords"], (23.264685, 91.367047))
        self.assertEqual(TRIPURA_COORD_FIXES["wd_Q17069744"]["fix_coords"], (23.2, 91.6))
        self.assertEqual(TRIPURA_BORDER_OVERRIDES["wd_Q7882256"][0], "Unakoti")
        self.assertEqual(TRIPURA_NEEDS_REVIEW["wd_Q26791842"]["new_status"], "GEOGRAPHICALLY_VALIDATED")
        self.assertEqual(TRIPURA_MULTILINGUAL_FIXES["ov_0553d243-56d5-49de-afb3-72d576f9decb"]["name_en"], "Loknath Mandir, Bashpukur")
        self.assertEqual(tripura_category_override({"id": "osm_w751027340"})[0], "heritage_site")
        self.assertEqual(tripura_category_override({"id": "ov_45f21338-6ed5-4630-85f4-d29277e5eaba"})[0], "lake_river")

    def test_nagaland_and_tripura_configs_cover_all_official_districts(self) -> None:
        nl = json.loads((AI_ROOT / "Config" / "regions" / "nagaland.json").read_text(encoding="utf-8"))
        self.assertEqual(len(nl["districts"]), 17)
        self.assertEqual(nl["state_qid"], "Q1599")
        self.assertEqual(nl["osm_area_iso"], "IN-NL")
        self.assertEqual(nl["geonames_admin1"], "20")
        self.assertEqual(nl["local_lang"], "nag")
        nl_names = {d["name"] for d in nl["districts"]}
        for required in ("Meluri", "Chümoukedima", "Niuland", "Shamator", "Tseminyü", "Noklak"):
            self.assertIn(required, nl_names)
        nl_alias, nl_off = build_district_lookup(nl)
        self.assertEqual(standardize_district({"admin_label_raw": "Chumoukedima"}, nl_alias, nl_off)[0], "Chümoukedima")
        self.assertEqual(standardize_district({"admin_label_raw": "Meluri district"}, nl_alias, nl_off)[0], "Meluri")

        tr = json.loads((AI_ROOT / "Config" / "regions" / "tripura.json").read_text(encoding="utf-8"))
        self.assertEqual(len(tr["districts"]), 8)
        self.assertEqual(tr["state_qid"], "Q1363")
        self.assertEqual(tr["osm_area_iso"], "IN-TR")
        self.assertEqual(tr["geonames_admin1"], "26")
        self.assertEqual(tr["local_lang"], "bn")
        tr_alias, tr_off = build_district_lookup(tr)
        self.assertEqual(standardize_district({"admin_label_raw": "Sipahijula"}, tr_alias, tr_off)[0], "Sepahijala")
        self.assertEqual(standardize_district({"admin_label_raw": "Unokoti"}, tr_alias, tr_off)[0], "Unakoti")
        self.assertEqual(standardize_district({"admin_label_raw": "গোমতী জেলা"}, tr_alias, tr_off)[0], "Gomati")

    def test_nagaland_and_tripura_osm_boundaries_exclude_neighbors(self) -> None:
        data_root = AI_ROOT.parent / "AI Data" / "Metadata"
        gb = data_root / "_shared_cache" / "geoBoundaries-IND-ADM2_simplified.geojson"
        nl_osm = data_root / "India" / "Nagaland" / "cache" / "osm_nagaland_districts.json"
        tr_osm = data_root / "India" / "Tripura" / "cache" / "osm_tripura_districts.json"
        if not (gb.is_file() and nl_osm.is_file() and tr_osm.is_file()):
            self.skipTest("Nagaland/Tripura OSM boundary caches not present")

        nl = json.loads((AI_ROOT / "Config" / "regions" / "nagaland.json").read_text(encoding="utf-8"))
        nl_alias, _ = build_district_lookup(nl)
        nl_idx, nl_src = build_updated_gujarat_boundary_index(gb, nl_osm, nl_alias)
        self.assertEqual(sum(1 for v in nl_src.values() if v.startswith("osm_admin_level_5")), 17)
        self.assertEqual(nl_idx.lookup(25.6751, 94.1086)[0], "Kohima")
        self.assertEqual(nl_idx.lookup(25.6837, 94.6260)[0], "Meluri")
        # Imphal (Manipur), Jorhat (Assam), and Homalin (Myanmar) must NOT fall inside Nagaland
        self.assertIsNone(nl_idx.lookup(24.8170, 93.9368))
        self.assertIsNone(nl_idx.lookup(26.7509, 94.2037))
        self.assertIsNone(nl_idx.lookup(24.8670, 94.9170))

        tr = json.loads((AI_ROOT / "Config" / "regions" / "tripura.json").read_text(encoding="utf-8"))
        tr_alias, _ = build_district_lookup(tr)
        tr_idx, tr_src = build_updated_gujarat_boundary_index(gb, tr_osm, tr_alias)
        self.assertEqual(sum(1 for v in tr_src.values() if v.startswith("osm_admin_level_5")), 8)
        self.assertEqual(tr_idx.lookup(23.8315, 91.2868)[0], "West Tripura")
        self.assertEqual(tr_idx.lookup(23.4958, 91.3204)[0], "Sepahijala")
        # Comilla (Bangladesh), Sylhet (Bangladesh), Silchar (Assam), and Aizawl (Mizoram) must NOT fall inside Tripura
        self.assertIsNone(tr_idx.lookup(23.4607, 91.1809))
        self.assertIsNone(tr_idx.lookup(24.8949, 91.8687))
        self.assertIsNone(tr_idx.lookup(24.8333, 92.7789))
        self.assertIsNone(tr_idx.lookup(23.7271, 92.7176))

    def test_osm_preserves_nagamese_naga_bengali_kokborok_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-TR", country="India", state="Tripura")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 888,
                    "lat": 24.317,
                    "lon": 92.067,
                    "tags": {
                        "name": "Unakoti",
                        "name:en": "Unakoti",
                        "name:bn": "ঊনকোটি",
                        "name:trp": "Subrai Khung",
                        "name:nag": "Unakoti Naga",
                        "name:njo": "Unakoti Ao",
                        "name:njm": "Unakoti Angami",
                        "name:nsm": "Unakoti Sumi",
                        "name:nbe": "Unakoti Konyak",
                        "historic": "archaeological_site",
                    },
                },
                "heritage_site",
                "2026-12-30T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            for expected in ("ঊনকোটি", "Subrai Khung", "Unakoti Naga", "Unakoti Ao", "Unakoti Angami", "Unakoti Sumi", "Unakoti Konyak"):
                self.assertIn(expected, rec["alternative_names"])
