"""Unit tests for TG/AP/OD rules, KA/TN configs, Indic-safe folding, and native-name preservation."""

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
from Collectors.overture_collector import classify_overture_place
from Collectors.wikidata_collector import WikidataCollector
from Processing.region_rules import (
    ANDHRA_PRADESH_BEACH_QUARANTINE_IDS,
    ANDHRA_PRADESH_NEEDS_REVIEW,
    ANDHRA_PRADESH_OUT_OF_STATE_IDS,
    KARNATAKA_BEACH_QUARANTINE_IDS,
    KARNATAKA_CONFLICT_FIXES,
    KARNATAKA_NEEDS_REVIEW,
    KARNATAKA_NP_QUARANTINE_IDS,
    TAMIL_NADU_BEACH_QUARANTINE_IDS,
    TAMIL_NADU_CONFLICT_FIXES,
    TAMIL_NADU_NEEDS_REVIEW,
    TAMIL_NADU_OUT_OF_STATE_IDS,
    TELANGANA_BEACH_QUARANTINE_IDS,
    TELANGANA_BORDER_DAMS,
    TELANGANA_NEEDS_REVIEW,
    TELANGANA_OUT_OF_STATE_IDS,
    andhra_pradesh_category_override,
    karnataka_category_override,
    tamil_nadu_category_override,
    telangana_category_override,
)
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.splitter import _norm_title_folded
from Scripts.finalize_region import fold_diacritics


class SouthIndiaAndMultilingualTests(unittest.TestCase):
    def test_karnataka_config_covers_all_31_official_districts(self) -> None:
        cfg = json.loads((AI_ROOT / "Config" / "regions" / "karnataka.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cfg["districts"]), 31)
        names = {d["name"] for d in cfg["districts"]}
        for expected in ("Vijayanagara", "Bengaluru North", "Bengaluru South", "Bengaluru Urban", "Mysuru", "Dakshina Kannada", "Kodagu"):
            self.assertIn(expected, names)
        self.assertEqual(cfg["local_lang"], "kn")
        self.assertEqual(cfg["geonames_admin1"], "19")
        self.assertEqual(cfg["osm_area_iso"], "IN-KA")
        self.assertGreaterEqual(len(cfg["flagship_qids"]), 35)
        alias_map, official_map = build_district_lookup(cfg)
        self.assertEqual(standardize_district({"admin_label_raw": "Shimoga"}, alias_map, official_map)[0], "Shivamogga")
        self.assertEqual(standardize_district({"admin_label_raw": "Ramanagara"}, alias_map, official_map)[0], "Bengaluru South")

    def test_tamil_nadu_config_covers_all_38_official_districts(self) -> None:
        cfg = json.loads((AI_ROOT / "Config" / "regions" / "tamil_nadu.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cfg["districts"]), 38)
        names = {d["name"] for d in cfg["districts"]}
        for expected in ("Chengalpattu", "Kallakurichi", "Mayiladuthurai", "Ranipet", "Tenkasi", "Tirupattur", "Chennai", "Nilgiris"):
            self.assertIn(expected, names)
        self.assertEqual(cfg["local_lang"], "ta")
        self.assertEqual(cfg["geonames_admin1"], "25")
        self.assertEqual(cfg["osm_area_iso"], "IN-TN")
        self.assertGreaterEqual(len(cfg["flagship_qids"]), 35)
        alias_map, official_map = build_district_lookup(cfg)
        self.assertEqual(standardize_district({"admin_label_raw": "Tiruvallur"}, alias_map, official_map)[0], "Thiruvallur")
        self.assertEqual(standardize_district({"admin_label_raw": "Tanjore"}, alias_map, official_map)[0], "Thanjavur")

    def test_indic_safe_diacritic_folding_preserves_scripts_and_folds_latin(self) -> None:
        for fn in (_norm_title_folded, fold_diacritics):
            self.assertEqual(fn("Galāi Sāgar"), "galai sagar")
            # Kannada, Tamil, and Telugu combining vowel signs & viramas must not be stripped.
            self.assertEqual(fn("ಬೆಂಗಳೂರು"), "ಬೆಂಗಳೂರು")
            self.assertEqual(fn("பெருவுடையார் கோயில்"), "பெருவுடையார் கோயில்")
            self.assertEqual(fn("హైదరాబాద్"), "హైదరాబాద్")

    def test_wikidata_preserves_kannada_and_tamil_in_alternative_names(self) -> None:
        ka_cfg = json.loads((AI_ROOT / "Config" / "regions" / "karnataka.json").read_text(encoding="utf-8"))
        col = WikidataCollector(region_config=ka_cfg)
        rec = col._binding_to_raw_record(
            {
                "item": {"value": "http://www.wikidata.org/entity/Q456575"},
                "itemLabelEn": {"value": "Mysore Palace"},
                "itemLabelLocal": {"value": "ಮೈಸೂರು ಅರಮನೆ"},
                "coord": {"value": "Point(76.6552 12.3052)"},
                "typeClass": {"value": "http://www.wikidata.org/entity/Q4989906"},
            },
            category="monument",
            district_hint="Mysuru",
            collected_at="2026-12-29T00:00:00+00:00",
        )
        self.assertIsNotNone(rec)
        self.assertIn("ಮೈಸೂರು ಅರಮನೆ", rec["alternative_names"])
        self.assertEqual(rec["schema_version"], "2.0.0")

    def test_osm_preserves_tamil_and_telugu_native_tags_in_alternative_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-TN", country="India", state="Tamil Nadu")
            rec = osm.element_to_record(
                {
                    "type": "way",
                    "id": 99,
                    "center": {"lat": 10.7828, "lon": 79.1318},
                    "tags": {
                        "name": "Brihadisvara Temple",
                        "name:en": "Brihadisvara Temple",
                        "name:ta": "பெருவுடையார் கோயில்",
                        "amenity": "place_of_worship",
                    },
                },
                "religious",
                "2026-12-29T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertIn("பெருவுடையார் கோயில்", rec["alternative_names"])
            self.assertEqual(rec["category"], "religious")

    def test_telangana_and_andhra_pradesh_rules_cover_key_audit_findings(self) -> None:
        self.assertIn("osm_w669572140", TELANGANA_OUT_OF_STATE_IDS)
        self.assertIn("osm_w670872941", TELANGANA_OUT_OF_STATE_IDS)
        self.assertEqual(len(TELANGANA_BORDER_DAMS), 4)
        self.assertEqual(len(TELANGANA_NEEDS_REVIEW), 8)
        self.assertEqual(TELANGANA_NEEDS_REVIEW["wd_Q38303"]["fix_coords"], (19.285, 78.503))
        self.assertIn("ov_e95005fc-d19b-4ad7-bdf3-bf7fc3fc92f1", TELANGANA_BEACH_QUARANTINE_IDS)
        self.assertEqual(telangana_category_override({"id": "ov_6fb6937b-c1e4-4cb2-804d-2f87fbb0448c"})[0], "mountain_trek")
        self.assertIn("gn_1252795", ANDHRA_PRADESH_OUT_OF_STATE_IDS)
        self.assertEqual(len(ANDHRA_PRADESH_NEEDS_REVIEW), 5)
        self.assertIn("ov_23e704d6-4b9b-41b5-a3d6-5f7d98911044", ANDHRA_PRADESH_BEACH_QUARANTINE_IDS)
        self.assertEqual(andhra_pradesh_category_override({"id": "ov_81dd38fc-7909-4805-8661-8bbc7b06c8fa"})[0], "lake_river")

    def test_karnataka_and_tamil_nadu_step2_rules(self) -> None:
        self.assertIn("ov_bf386e90-dfc2-4b66-a34b-d5fd861bfba4", KARNATAKA_NP_QUARANTINE_IDS)
        self.assertIn("ov_153d3f89-bad6-41dd-85ff-0627f3dbd455", KARNATAKA_BEACH_QUARANTINE_IDS)
        self.assertEqual(len(KARNATAKA_NEEDS_REVIEW), 5)
        self.assertEqual(KARNATAKA_CONFLICT_FIXES["wd_Q19898480"]["fix_coords"], (12.981874, 77.605112))
        self.assertEqual(karnataka_category_override({"id": "ov_a16384f8-aa56-4b3b-89dc-bb82b6384c56"})[0], "garden_park")
        self.assertIn("gn_7730221", TAMIL_NADU_OUT_OF_STATE_IDS)
        self.assertIn("ov_a0eba0a0-0690-41bd-89be-dce1f6600fbf", TAMIL_NADU_BEACH_QUARANTINE_IDS)
        self.assertEqual(len(TAMIL_NADU_NEEDS_REVIEW), 11)
        self.assertEqual(TAMIL_NADU_NEEDS_REVIEW["wd_Q2824397"]["fix_coords"], (8.626145, 77.868073))
        self.assertEqual(TAMIL_NADU_CONFLICT_FIXES["wd_Q5116974"]["fix_coords"], (13.038191, 80.262385))
        self.assertEqual(tamil_nadu_category_override({"id": "wd_Q7426133"})[0], "heritage_site")

    def test_kerala_and_goa_configs_and_houseboat_backwater_classification(self) -> None:
        kl = json.loads((AI_ROOT / "Config" / "regions" / "kerala.json").read_text(encoding="utf-8"))
        self.assertEqual(len(kl["districts"]), 14)
        self.assertEqual(kl["local_lang"], "ml")
        self.assertEqual(kl["geonames_admin1"], "13")
        self.assertEqual(kl["osm_area_iso"], "IN-KL")
        self.assertGreaterEqual(len(kl["flagship_qids"]), 30)

        ga = json.loads((AI_ROOT / "Config" / "regions" / "goa.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ga["districts"]), 3)
        self.assertEqual({d["name"] for d in ga["districts"]}, {"North Goa", "South Goa", "Kushavati"})
        self.assertEqual(ga["local_lang"], "kok")
        self.assertEqual(ga["geonames_admin1"], "33")
        self.assertEqual(ga["osm_area_iso"], "IN-GA")
        self.assertGreaterEqual(len(ga["flagship_qids"]), 30)

        self.assertEqual(classify_overture_place("houseboat_rental", {"primary": "houseboat_rental", "hierarchy": []})[0], "accommodation")
        self.assertEqual(classify_overture_place("backwater_tour", {"primary": "backwater_tour", "hierarchy": []})[0], "lake_river")
        self.assertEqual(classify_overture_place("homestay", {"primary": "homestay", "hierarchy": []})[0], "accommodation")

        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-GA", country="India", state="Goa")
            rec = osm.element_to_record(
                {
                    "type": "node",
                    "id": 77,
                    "lat": 15.4909,
                    "lon": 73.8278,
                    "tags": {"name": "Panaji", "name:en": "Panaji", "name:kok": "पणजी", "name:mr": "पणजी", "tourism": "attraction"},
                },
                "tourist_attraction",
                "2026-12-29T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertIn("पणजी", rec["alternative_names"])
            self.assertEqual(rec["name_mr"], "पणजी")
