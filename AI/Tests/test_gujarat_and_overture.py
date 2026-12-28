"""Unit tests for Gujarat config, Gujarati script support, splitter fix, and Overture Maps collector."""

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
from Collectors.osm_collector import OSMOverpassCollector, build_overpass_query, classify_osm_tags
from Collectors.overture_collector import (
    OVERTURE_COLUMNS,
    OverturePlacesCollector,
    classify_overture_place,
)
from Processing.geo_boundaries import RegionBoundaryIndex
from Processing.privacy_filter import scan_and_filter_privacy
from Processing.regional_pipeline import build_district_lookup, standardize_district
from Processing.schema_validator import load_schema, validate_record
from Processing.splitter import split_dataset


class GujaratAndOvertureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.gj_cfg = json.loads((AI_ROOT / "Config" / "regions" / "gujarat.json").read_text(encoding="utf-8"))

    def test_gujarat_config_covers_all_34_districts_and_flagships(self) -> None:
        districts = self.gj_cfg["districts"]
        self.assertEqual(len(districts), 34)
        names = {d["name"] for d in districts}
        self.assertIn("Vav-Tharad", names)
        self.assertIn("Banaskantha", names)
        self.assertTrue(all(d["qid"].startswith("Q") for d in districts))
        self.assertEqual(self.gj_cfg["local_lang"], "gu")
        self.assertEqual(self.gj_cfg["geonames_admin1"], "09")
        self.assertEqual(self.gj_cfg["osm_area_iso"], "IN-GJ")
        self.assertGreaterEqual(len(self.gj_cfg["flagship_qids"]), 30)

    def test_gujarat_geoboundaries_spelling_aliases_map_accurately(self) -> None:
        alias_map, official_map = build_district_lookup(self.gj_cfg)
        cases = {
            "Ahmadabad": "Ahmedabad",
            "Aravali": "Aravalli",
            "Banas Kantha": "Banaskantha",
            "Batod": "Botad",
            "Dohad": "Dahod",
            "Kachchh": "Kutch",
            "Mahesana": "Mehsana",
            "Panch Mahals": "Panchmahal",
            "Sabar Kantha": "Sabarkantha",
            "The Dangs": "Dang",
        }
        for raw, expected in cases.items():
            dist, div = standardize_district({"admin_label_raw": raw}, alias_map, official_map)
            self.assertEqual(dist, expected, f"Alias {raw!r} mapped to {dist!r} instead of {expected!r}")
            self.assertIsNotNone(div)

    def test_splitter_hashes_doc_id_independent_of_record_order(self) -> None:
        a = [{"doc_id": f"ov_{i}", "title": f"Place {i}"} for i in range(40)]
        b = list(reversed(a))
        sa = {k: {r["doc_id"] for r in v} for k, v in split_dataset(a).items()}
        sb = {k: {r["doc_id"] for r in v} for k, v in split_dataset(b).items()}
        self.assertEqual(sa, sb)

    def test_geonames_extracts_gujarati_script_for_gujarat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "IN.zip"
            rows = [
                "1279233\tAhmedabad\tAhmedabad\tઅમદાવાદ,अहमदाबाद,Amdavad\t23.02579\t72.58727\tP\tPPLA2\tIN\t\t09\t474\t\t\t5570585\t53\t\tAsia/Kolkata\t2024-01-01",
            ]
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("IN.txt", "\n".join(rows))
            gn = GeoNamesCollector(cache_dir=Path(tmp), admin1_code="09", country="India", state="Gujarat", local_lang="gu")
            recs = gn.parse_zip_stream(zip_path, {"474": "Ahmadābād"})
            self.assertEqual(len(recs), 1)
            self.assertEqual(recs[0]["name_gu"], "અમદાવાદ")
            self.assertEqual(recs[0]["name_hi"], "अहमदाबाद")
            self.assertIsNone(recs[0]["name_mr"])

    def test_osm_query_is_region_agnostic_and_supports_stepwell_and_gujarati(self) -> None:
        q = build_overpass_query("IN-GJ", 'nwr["historic"="stepwell"](area.region);')
        self.assertIn('area["ISO3166-2"="IN-GJ"]', q)
        self.assertIn("->.region;", q)
        self.assertNotIn(".mh", q)
        self.assertEqual(classify_osm_tags({"historic": "stepwell"}, "fort"), ("heritage_site", "historic.stepwell"))
        self.assertEqual(classify_osm_tags({"historic": "tomb"}, "fort"), ("monument", "historic.tomb"))
        self.assertEqual(classify_osm_tags({"tourism": "aquarium"}, "tourist_attraction"), ("tourist_attraction", "tourism.aquarium"))

        with tempfile.TemporaryDirectory() as tmp:
            osm = OSMOverpassCollector(cache_dir=Path(tmp), area_iso="IN-GJ", country="India", state="Gujarat")
            rec = osm.element_to_record(
                {
                    "type": "way",
                    "id": 42,
                    "center": {"lat": 23.1667, "lon": 72.58},
                    "tags": {"name": "Adalaj Stepwell", "name:gu": "અડાલજની વાવ", "historic": "stepwell"},
                },
                "heritage_site",
                "2026-12-27T00:00:00+00:00",
            )
            self.assertIsNotNone(rec)
            self.assertEqual(rec["name_gu"], "અડાલજની વાવ")
            self.assertEqual(rec["category"], "heritage_site")

    def test_overture_excludes_pii_columns_and_non_travel_businesses(self) -> None:
        for forbidden in ("emails", "phones", "socials"):
            self.assertNotIn(forbidden, OVERTURE_COLUMNS)

        self.assertEqual(classify_overture_place("restaurant", {"primary": "indian_restaurant", "hierarchy": ["eat_and_drink", "restaurant"]})[0], "food_culture")
        self.assertEqual(classify_overture_place("hotel", {"primary": "resort", "hierarchy": ["accommodation", "hotel"]})[0], "accommodation")
        self.assertEqual(classify_overture_place("hindu_temple", {"primary": "hindu_temple", "hierarchy": ["religious_organization"]})[0], "religious")
        self.assertEqual(classify_overture_place("museum", {"primary": "history_museum", "hierarchy": ["arts_and_entertainment", "museum"]})[0], "museum")
        self.assertIsNone(classify_overture_place("dentist", {"primary": "dentist", "hierarchy": ["health_and_medical"]})[0])
        self.assertIsNone(classify_overture_place("real_estate_agent", {"primary": "real_estate_agent", "hierarchy": ["professional_services"]})[0])
        self.assertIsNone(classify_overture_place("plumber", {"primary": "plumber", "hierarchy": ["home_services"]})[0])

    def test_overture_row_to_record_filters_closed_low_conf_and_uses_pip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            geo = Path(tmp) / "adm2.geojson"
            geo.write_text(
                json.dumps({
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "properties": {"shapeName": "Ahmadabad"},
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[72.3, 22.8], [72.8, 22.8], [72.8, 23.3], [72.3, 23.3], [72.3, 22.8]]],
                            },
                        }
                    ],
                }),
                encoding="utf-8",
            )
            alias_map, _ = build_district_lookup(self.gj_cfg)
            bidx = RegionBoundaryIndex.from_geojson(geo, alias_map)
            col = OverturePlacesCollector(region_config=self.gj_cfg, cache_dir=Path(tmp), boundary_index=bidx, min_confidence=0.40)

            base_row = {
                "id": "1234567890-abc",
                "names": {"primary": "Sabarmati Riverfront", "common": [("en", "Sabarmati Riverfront"), ("gu", "સાબરમતી રિવરફ્રન્ટ")]},
                "basic_category": "park",
                "taxonomy": {"primary": "park", "hierarchy": ["attractions_and_activities", "park"]},
                "confidence": 0.91,
                "operating_status": "open",
                "bbox": {"xmin": 72.57, "xmax": 72.57, "ymin": 23.03, "ymax": 23.03},
                "websites": ["https://sabarmatiriverfront.com"],
                "addresses": [{"freeform": "Ashram Road", "locality": "Ahmedabad"}],
                "sources": [{"dataset": "Foursquare", "license": "Apache-2.0"}],
                "brand": None,
            }
            rec = col.row_to_record(base_row, release="2026-12-16.0", collected_at="2026-12-27T00:00:00+00:00")
            self.assertIsNotNone(rec)
            self.assertEqual(rec["district"], "Ahmedabad")
            self.assertEqual(rec["division"], "Central Gujarat")
            self.assertEqual(rec["name_gu"], "સાબરમતી રિવરફ્રન્ટ")
            self.assertEqual(rec["data_license"], "Apache-2.0")
            self.assertEqual(rec["verification_status"], "GEOGRAPHICALLY_VALIDATED")
            clean_ok, findings = scan_and_filter_privacy(rec)
            self.assertTrue(clean_ok, f"Unexpected privacy findings: {findings}")
            schema = load_schema(AI_ROOT.parent / "AI Data" / "Schemas" / "regional_destination.schema.json")
            self.assertEqual(validate_record(rec, schema), [])

            # Closed place -> skipped
            self.assertIsNone(col.row_to_record({**base_row, "operating_status": "permanently_closed"}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))
            # Low confidence -> skipped
            self.assertIsNone(col.row_to_record({**base_row, "confidence": 0.15}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))
            # Outside polygon -> skipped
            self.assertIsNone(col.row_to_record({**base_row, "bbox": {"xmin": 71.0, "xmax": 71.0, "ymin": 21.0, "ymax": 21.0}}, "2026-12-16.0", "2026-12-27T00:00:00+00:00"))

    def test_verifier_name_matching_heritage_filter_scripts_and_ring_stitching(self) -> None:
        from Processing.regional_verifier import (
            check_category_reclassification,
            extract_embedded_scripts,
            haversine_km,
            is_false_overture_heritage,
            is_generic_name,
            name_similarity,
            stitch_osm_relation_rings,
        )

        # Conservative fuzzy matching & generic guard
        self.assertGreaterEqual(name_similarity("Shree Somnath Temple", "Somnath Temple"), 0.85)
        self.assertGreaterEqual(name_similarity("Sasan Gir", "Sasan Gir National Park"), 0.85)
        self.assertLess(name_similarity("Taj Hotel", "Grand Bhagwati"), 0.3)
        self.assertTrue(is_generic_name("Hanuman Temple"))
        self.assertTrue(is_generic_name("Fuel"))
        self.assertFalse(is_generic_name("Adalaj Stepwell"))
        self.assertFalse(is_generic_name("પાતાળેશ્વર મહાદેવ, પાલનપુર"))
        self.assertAlmostEqual(haversine_km(23.0, 72.0, 23.0, 72.0), 0.0, places=3)

        # Overture false historic_site residential filter
        self.assertTrue(is_false_overture_heritage({"id": "ov_1", "category": "heritage_site", "name": "Ozone Residency"}))
        self.assertTrue(is_false_overture_heritage({"id": "ov_2", "category": "heritage_site", "name": "Devdeep Apartment"}))
        self.assertFalse(is_false_overture_heritage({"id": "ov_3", "category": "heritage_site", "name": "Adalaj Stepwell"}))
        self.assertFalse(is_false_overture_heritage({"id": "ov_4", "category": "heritage_site", "name": "Surat Fort"}))
        self.assertFalse(is_false_overture_heritage({"id": "wd_1", "category": "heritage_site", "name": "Old Residency Museum"}))

        # Category reclassification
        self.assertEqual(check_category_reclassification({"category": "national_park", "name": "Nal Sarovar Bird Sanctuary"})[0], "wildlife_sanctuary")
        self.assertEqual(check_category_reclassification({"category": "national_park", "name": "Bhestan Garden"})[0], "garden_park")
        self.assertEqual(check_category_reclassification({"category": "national_park", "name": "Marine National Park Museum"})[0], "museum")
        self.assertEqual(check_category_reclassification({"category": "fort", "name": "Lake Palace Halvad"})[0], "monument")

        # Embedded script extraction
        rec = {"name": "Blackbuck National Park કાળીયાર રાષ્ટ્રીય ઉદ્યાન", "alternative_names": [], "name_gu": None, "name_hi": None}
        got_gu, got_hi = extract_embedded_scripts(rec)
        self.assertTrue(got_gu)
        self.assertFalse(got_hi)
        self.assertEqual(rec["name_gu"], "કાળીયાર રાષ્ટ્રીય ઉદ્યાન")

        # OSM relation ring stitching (handles reversed segment)
        rel = {
            "members": [
                {"type": "way", "role": "outer", "geometry": [{"lon": 71.0, "lat": 24.0}, {"lon": 72.0, "lat": 24.0}]},
                {"type": "way", "role": "outer", "geometry": [{"lon": 72.0, "lat": 25.0}, {"lon": 72.0, "lat": 24.0}]},
                {"type": "way", "role": "outer", "geometry": [{"lon": 72.0, "lat": 25.0}, {"lon": 71.0, "lat": 24.0}]},
            ]
        }
        polys = stitch_osm_relation_rings(rel)
        self.assertEqual(len(polys), 1)
        self.assertEqual(polys[0][0][0], polys[0][0][-1])
        self.assertGreaterEqual(len(polys[0][0]), 4)

        # Privacy filter exempts machine-generated OSM IDs in verification_evidence URL/ref_id only
        ok_ev, _ = scan_and_filter_privacy({
            "id": "wd_Q1",
            "verification_evidence": [{"url": "https://www.openstreetmap.org/node/1234567890", "ref_id": "1234567890"}],
        })
        self.assertTrue(ok_ev)
        bad_ev, _ = scan_and_filter_privacy({
            "id": "wd_Q1",
            "verification_evidence": [{"details": "Call 9876543210"}],
        })
        self.assertFalse(bad_ev)

    def test_group_aware_splitter_prevents_near_duplicate_cross_split_leakage(self) -> None:
        # Two near-duplicate tanks ~10m apart MUST land in the same split regardless of order.
        recs = [
            {"doc_id": f"gn_{i}", "title": f"Unique Place {i}", "category": "lake_river", "coordinates": {"lat": 22.0 + i * 0.05, "lon": 72.0}}
            for i in range(30)
        ]
        recs.append({"doc_id": "wd_dup_a", "title": "Nabhelu Tank", "category": "lake_river", "coordinates": {"lat": 23.1000, "lon": 72.5000}})
        recs.append({"doc_id": "gn_dup_b", "title": "Nabhelu Tank", "category": "lake_river", "coordinates": {"lat": 23.1001, "lon": 72.5000}})
        recs.append({"doc_id": "hi_dup_a", "title": "जय मां ब्रह्माणी", "category": "religious", "coordinates": {"lat": 26.2000, "lon": 73.1000}})
        recs.append({"doc_id": "hi_dup_b", "title": "जय मां ब्रह्माणी", "category": "religious", "coordinates": {"lat": 26.2015, "lon": 73.1000}})

        splits_1 = split_dataset(recs, group_near_duplicates=True, near_dup_radius_km=0.30)
        splits_2 = split_dataset(list(reversed(recs)), group_near_duplicates=True, near_dup_radius_km=0.30)

        loc_1 = {r["doc_id"]: k for k, v in splits_1.items() for r in v}
        loc_2 = {r["doc_id"]: k for k, v in splits_2.items() for r in v}
        self.assertEqual(loc_1["wd_dup_a"], loc_1["gn_dup_b"])
        self.assertEqual(loc_1["hi_dup_a"], loc_1["hi_dup_b"])
        self.assertEqual(loc_1, loc_2)

    def test_residential_lodging_noise_filter(self) -> None:
        from Scripts.finalize_gujarat import is_residential_lodging_noise

        self.assertTrue(is_residential_lodging_noise({"id": "ov_1", "category": "accommodation", "subcategory": "lodging", "name": "Karmabhumi Housing Society"}))
        self.assertTrue(is_residential_lodging_noise({"id": "ov_2", "category": "accommodation", "subcategory": "lodging", "name": "Niharika Flats"}))
        self.assertFalse(is_residential_lodging_noise({"id": "ov_3", "category": "accommodation", "subcategory": "lodging", "name": "Hotel Grand Bhagwati"}))
        self.assertFalse(is_residential_lodging_noise({"id": "ov_4", "category": "accommodation", "subcategory": "lodging", "name": "Heritage Palace Resort"}))
        self.assertFalse(is_residential_lodging_noise({"id": "osm_n1", "category": "accommodation", "subcategory": "lodging", "name": "Demo Society"}))


if __name__ == "__main__":
    unittest.main()
