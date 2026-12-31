"""Regression tests for SafarGo Master Dataset Audit v3.0.0 schema, licensing, dedup, and guards."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Processing.multilingual_schema import (
    build_localized_names,
    compute_canonical_id,
    compute_field_verification_and_uncertainty,
    compute_legal_eligibility,
    merge_licenses,
)
from Processing.regional_pipeline import score_regional_quality
from Processing.schema_validator import load_schema, validate_record
from Scripts.run_master_audit import (
    CLEAR_MISMATCHED_QID_RECORDS,
    CONFIRMED_FIXES,
    check_noise_or_spam,
    extract_address_key,
    fix_obvious_category_mismatch,
    has_independent_verification,
    is_safe_name_match,
    merge_record_into,
    nationwide_leakage_free_split,
)


class MasterAuditTests(unittest.TestCase):
    def test_v3_schema_accepts_enriched_record(self) -> None:
        schema_v3 = load_schema(AI_ROOT.parent / "AI Data" / "Schemas" / "regional_destination.v3.schema.json")
        rec = {
            "id": "wd_Q28173156",
            "name": "Dzuluk",
            "name_en": "Dzuluk",
            "name_mr": None,
            "name_gu": None,
            "name_hi": "ज़ुलुक",
            "alternative_names": ["Zuluk", "གཟུ་ལུག"],
            "country": "India",
            "state": "Sikkim",
            "district": "Pakyong",
            "category": "tourist_attraction",
            "latitude": 27.250991,
            "longitude": 88.775019,
            "elevation_m": 3048.0,
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata", "geonames"],
            "source_identifiers": {"wikidata_qid": "Q28173156"},
            "source_urls": ["https://www.wikidata.org/wiki/Q28173156"],
            "data_license": "CC0-1.0",
            "collection_timestamp": "2026-12-30T00:00:00+00:00",
            "data_quality_score": 78,
            "verification_status": "CROSS_SOURCE_VERIFIED",
            "schema_version": "3.0.0",
        }
        rec["canonical_id"] = compute_canonical_id(rec)
        rec["localized_names"], rec["localized_names_provenance"] = build_localized_names(rec)
        rec["legal_eligibility"] = compute_legal_eligibility(rec)
        rec["field_verification"], rec["uncertainty_flags"], rec["verification_confidence"] = compute_field_verification_and_uncertainty(rec)
        self.assertEqual(validate_record(rec, schema_v3), [])
        self.assertEqual(rec["localized_names"]["hi"], "ज़ुलुक")
        self.assertEqual(rec["localized_names"]["bo"], "གཟུ་ལུག")
        self.assertTrue(rec["legal_eligibility"]["ml_training_eligible"])

    def test_legal_eligibility_excludes_odbl_alltheplaces_and_unknown(self) -> None:
        odbl = compute_legal_eligibility({"data_license": "ODbL-1.0", "verification_status": "CROSS_SOURCE_VERIFIED"})
        self.assertFalse(odbl["ml_training_eligible"])
        self.assertTrue(odbl["odbl_sharealike_applies"])
        self.assertTrue(odbl["rag_eligible"])

        atp = compute_legal_eligibility({
            "data_license": "CC0-1.0+CDLA-Permissive-2.0",
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
            "source_identifiers": {"overture_datasets": ["AllThePlaces", "Overture"]},
        })
        self.assertFalse(atp["ml_training_eligible"])
        self.assertEqual(atp["license_review_flag"], "ALLTHEPLACES_UPSTREAM_CRAWL_LEGAL_REVIEW_REQUIRED")

        unk = compute_legal_eligibility({"data_license": "UNKNOWN", "verification_status": "GEOGRAPHICALLY_VALIDATED"})
        self.assertFalse(unk["rag_eligible"])
        self.assertFalse(unk["commercial_eligible"])
        self.assertFalse(unk["ml_training_eligible"])

    def test_confirmed_elevation_and_airport_fixes(self) -> None:
        self.assertEqual(CONFIRMED_FIXES["wd_Q28173156"]["elevation_m"], 3048.0)
        self.assertEqual(CONFIRMED_FIXES["wd_Q18126101"]["elevation_m"], 100.0)
        self.assertEqual(CONFIRMED_FIXES["wd_Q7142134"]["elevation_m"], 145.4)

    def test_noise_filter_distinguishes_junk_from_genuine_places(self) -> None:
        self.assertTrue(check_noise_or_spam({"name": "NA", "category": "food_culture"}, "Bihar")[0])
        self.assertTrue(check_noise_or_spam({"name": "TEMP REF", "category": "mountain_trek"}, "Gujarat")[0])
        self.assertTrue(check_noise_or_spam({"name": "Clove Dental Clinic", "category": "accommodation"}, "Haryana")[0])
        self.assertTrue(check_noise_or_spam({"name": "Ladies Hostel AU", "category": "accommodation"}, "Andhra Pradesh")[0])
        self.assertTrue(check_noise_or_spam({"name": "泰姬陵", "category": "heritage_site"}, "Uttar Pradesh")[0])
        # Must PRESERVE genuine Assamese "Na" names, temple/hotel mills, Japanese restaurants, and Himalayan border peaks!
        self.assertFalse(check_noise_or_spam({"name": "Na Khuwa Restaurant", "category": "food_culture"}, "Assam")[0])
        self.assertFalse(check_noise_or_spam({"name": "Saw Mill Masjid", "category": "religious"}, "Kerala")[0])
        self.assertFalse(check_noise_or_spam({"name": "Warehouse Suites & Loft", "category": "accommodation"}, "Himachal Pradesh")[0])
        self.assertFalse(check_noise_or_spam({"name": "Japanese Restaurant 京都", "category": "food_culture"}, "Haryana")[0])
        self.assertFalse(check_noise_or_spam({"name": "Kangto Glacier", "category": "mountain_trek"}, "Arunachal Pradesh")[0])
        self.assertFalse(check_noise_or_spam({"name": "打章拉 - Kharsang La", "category": "mountain_trek"}, "Arunachal Pradesh")[0])
        self.assertFalse(check_noise_or_spam({"name": "Mana Pamarru ツ", "category": "tourist_attraction"}, "Andhra Pradesh")[0])

    def test_source_independence_rejects_overture_only_without_second_provider(self) -> None:
        self.assertFalse(has_independent_verification({
            "primary_source": "overturemaps",
            "contributing_sources": ["overturemaps"],
            "source_identifiers": {"overture_datasets": ["meta", "Overture"]},
            "verification_evidence": [],
        }))
        self.assertTrue(has_independent_verification({
            "primary_source": "overturemaps",
            "contributing_sources": ["overturemaps"],
            "source_identifiers": {"overture_datasets": ["meta", "Foursquare", "Overture"]},
            "verification_evidence": [],
        }))

    def test_source_independence_bulk_cross_match_and_wikimedia_rules(self) -> None:
        # Genuine bulk_cross_source_match from independent provider MUST pass
        bulk_ok = {
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata"],
            "verification_status": "CROSS_SOURCE_VERIFIED",
            "verification_evidence": [{
                "type": "bulk_cross_source_match",
                "source": "geonames_full",
                "provider": "geonames",
                "ref_id": "1262463",
                "distance_m": 312.0,
            }],
        }
        self.assertTrue(has_independent_verification(bulk_ok))
        fv, uflags, _ = compute_field_verification_and_uncertainty(bulk_ok)
        self.assertEqual(fv["coordinates"], "cross_source_corroborated")
        self.assertEqual(fv["name"], "multi_source_corroborated")
        self.assertNotIn("uncorroborated_single_source", uflags)

        # Self-match bulk_cross_source_match (same provider) MUST fail
        self.assertFalse(has_independent_verification({
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata"],
            "verification_evidence": [{
                "type": "bulk_cross_source_match",
                "source": "wikidata",
                "provider": "wikidata",
                "ref_id": "wd_Q31588913",
                "distance_m": 5.0,
            }],
        }))

        # Wikidata + Wikipedia REST summary alone MUST fail (Wikimedia sister projects)
        self.assertFalse(has_independent_verification({
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata"],
            "verification_evidence": [{
                "source": "wikipedia_en_rest_summary",
                "url": "https://en.wikipedia.org/api/rest_v1/page/summary/Bavikonda",
                "wikibase_item_match": True,
                "coordinate_check": "matched",
            }],
        }))

        # overture_multi_provider_corroboration with 2 distinct non-Overture providers passes
        self.assertTrue(has_independent_verification({
            "primary_source": "overturemaps",
            "contributing_sources": ["overturemaps"],
            "verification_evidence": [{
                "type": "overture_multi_provider_corroboration",
                "providers": ["PinMeTo", "meta"],
            }],
        }))
        # cross_source_match_restored from independent provider passes
        self.assertTrue(has_independent_verification({
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata"],
            "verification_evidence": [{
                "type": "cross_source_match_restored",
                "provider": "openstreetmap",
                "ref_id": "4906016087",
            }],
        }))

    def test_nationwide_splitter_prevents_cross_state_leakage(self) -> None:
        recs = [
            {"id": "a", "canonical_id": "sf_wd_Q1", "name": "Border Dam", "category": "lake_river", "latitude": 16.576, "longitude": 79.312},
            {"id": "b", "canonical_id": "sf_wd_Q2", "name": "Border Dam", "category": "lake_river", "latitude": 16.5765, "longitude": 79.3124},
            {"id": "c", "canonical_id": "sf_wd_Q3", "name": "Different Place", "category": "fort", "latitude": 19.0, "longitude": 73.0},
        ]
        splits = nationwide_leakage_free_split(recs)
        where = {r["id"]: sp for sp, lst in splits.items() for r in lst}
        self.assertEqual(where["a"], where["b"])

    def test_overture_self_match_rejected_and_elevation_fix_not_coord_corroborated(self) -> None:
        self.assertFalse(has_independent_verification({
            "primary_source": "overturemaps",
            "contributing_sources": ["overturemaps"],
            "source_identifiers": {"overture_datasets": ["meta", "Overture"]},
            "verification_evidence": [{
                "type": "bulk_cross_source_match",
                "provider": "overture:meta",
                "distance_m": 12.0,
            }],
        }))
        # Elevation-only master_audit_fix (Dzuluk) must NOT mark coordinates as cross-source corroborated!
        fv, _, _ = compute_field_verification_and_uncertainty({
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
            "district": "Pakyong",
            "elevation_m": 3048.0,
            "verification_evidence": [{
                "type": "master_audit_fix",
                "reason": "dzuluk_elevation_feet_to_meters_fix",
            }],
        })
        self.assertEqual(fv["coordinates"], "polygon_validated_single_source")

    def test_safe_name_match_blocks_conflicting_facility_headwords(self) -> None:
        self.assertFalse(is_safe_name_match("hotel taj", "taj mandir"))
        self.assertFalse(is_safe_name_match("taj resort", "taj railway station"))
        self.assertTrue(is_safe_name_match("taj mahal palace", "taj mahal palace"))
        self.assertTrue(is_safe_name_match("shri coringa wildlife sanctuary", "coringa wildlife sanctuary"))
        self.assertTrue(is_safe_name_match("coringa wildlife sanctuary", "coringa sanctuary", min_jaccard=0.65))

    def test_noise_and_category_regressions_preserve_real_places(self) -> None:
        # Preserve genuine Goa restaurant "1961", Hindu swastika temple, road names, vegan eatery
        self.assertFalse(check_noise_or_spam({"name": "1961", "category": "food_culture"}, "Goa")[0])
        self.assertFalse(check_noise_or_spam({"name": "Durga Temple. 卐 दुर्गा - मंदिर 卐", "category": "religious"}, "Chhattisgarh")[0])
        self.assertFalse(check_noise_or_spam({"name": "Slaughter House Vegan", "category": "food_culture"}, "Goa")[0])
        self.assertFalse(check_noise_or_spam({"name": "Advocate Paljee Bhai Boricha Chowk", "category": "transportation"}, "Maharashtra")[0])
        # Quarantine closed/disused, insurance agent, dental clinic, personal advocate, pincode, substation, real-estate spam
        self.assertTrue(check_noise_or_spam({"name": "TH Goa Permanently closed", "category": "accommodation"}, "Goa")[0])
        self.assertTrue(check_noise_or_spam({"name": "HDFC ERGO Insurance Agent: Sanjay", "category": "accommodation"}, "Haryana")[0])
        self.assertTrue(check_noise_or_spam({"name": "Zoi Dental Clinic", "category": "religious"}, "Kerala")[0])
        self.assertTrue(check_noise_or_spam({"name": "Advocate Hemchand Kumawat", "category": "religious"}, "Madhya Pradesh")[0])
        self.assertTrue(check_noise_or_spam({"name": "855113", "category": "food_culture"}, "Bihar")[0])
        self.assertTrue(check_noise_or_spam({"name": "Navsari 33KV Sub Station", "category": "monument"}, "Maharashtra")[0])
        self.assertTrue(check_noise_or_spam({"name": "Vijayawada Villas flats Plots", "category": "heritage_site"}, "Andhra Pradesh")[0])
        self.assertTrue(check_noise_or_spam({"name": "#__new__movies__", "category": "food_culture"}, "Punjab")[0])

        # Category correction for Overture lodges/cafes in parks/heritage, preserving heritage palaces
        rec_lodge = {"id": "ov_1", "primary_source": "overturemaps", "name": "Dhikala Forest Lodge - Jim Corbett", "category": "wildlife_sanctuary", "subcategory": "wildlife_sanctuary"}
        self.assertEqual(fix_obvious_category_mismatch(rec_lodge, "2026-12-31T00:00:00Z"), "wildlife_sanctuary->accommodation")
        rec_palace = {"id": "ov_2", "primary_source": "overturemaps", "name": "Vijay Vilas Palace (Family-run Heritage Hotel)", "category": "monument", "subcategory": "palace"}
        self.assertIsNone(fix_obvious_category_mismatch(rec_palace, "2026-12-31T00:00:00Z"))
        self.assertEqual(extract_address_key("1961 (restaurant) in North Goa, Goa, India. Address: Dando, Marquis Beach Resort."), "dando marquis beach resort")

    def test_merge_preserves_combined_licenses_and_overture_datasets(self) -> None:
        self.assertEqual(merge_licenses("CDLA-Permissive-2.0", "CC-BY-4.0"), "CC-BY-4.0+CDLA-Permissive-2.0")
        self.assertEqual(merge_licenses("CDLA-Permissive-2.0", "ODbL-1.0"), "MULTI_SOURCE_SEPARATED")
        self.assertEqual(merge_licenses("CC0-1.0", "Public-Domain"), "CC0-1.0")
        winner = {
            "id": "ov_w", "state": "Goa", "name": "Place", "category": "food_culture",
            "data_license": "CDLA-Permissive-2.0", "contributing_sources": ["overturemaps"],
            "source_identifiers": {"overture_datasets": ["Overture", "meta"]},
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
        }
        loser = {
            "id": "ov_l", "state": "Goa", "name": "Place", "category": "food_culture",
            "data_license": "CC0-1.0+CDLA-Permissive-2.0", "contributing_sources": ["overturemaps"],
            "source_identifiers": {"overture_datasets": ["AllThePlaces", "Overture"]},
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
        }
        merge_record_into(winner, loser)
        self.assertIn("AllThePlaces", winner["source_identifiers"]["overture_datasets"])
        self.assertFalse(compute_legal_eligibility(winner)["ml_training_eligible"])

    def test_osm_cache_lang_hints_apply_with_odbl_provenance(self) -> None:
        rec = {
            "id": "osm_n1", "name": "Shore Temple", "name_en": "Shore Temple",
            "primary_source": "openstreetmap", "data_license": "ODbL-1.0",
            "state": "Tamil Nadu", "country": "India", "category": "heritage_site",
            "latitude": 12.616, "longitude": 80.199,
        }
        loc, prov = build_localized_names(rec, {"ta": "கடற்கரைக் கோயில்", "hi": "तटीय मंदिर", "fr": "Template"})
        self.assertEqual(loc["ta"], "கடற்கரைக் கோயில்")
        self.assertEqual(loc["hi"], "तटीय मंदिर")
        self.assertNotIn("fr", loc)
        self.assertEqual(prov["ta"]["license"], "ODbL-1.0")
        self.assertEqual(prov["ta"]["method"], "raw_osm_cache_name_tag")

    def test_schema_validator_checks_additional_properties_and_non_finite_numbers(self) -> None:
        schema_v3 = load_schema(AI_ROOT.parent / "AI Data" / "Schemas" / "regional_destination.v3.schema.json")
        rec = {
            "id": "wd_Q1",
            "canonical_id": "sf_wd_Q1",
            "name": "Test Place",
            "country": "India",
            "state": "Goa",
            "category": "beach",
            "latitude": float("nan"),
            "longitude": 73.8,
            "official_website": "https://",
            "source_identifiers": {"wikidata_qid": "Q1"},
            "source_urls": ["https://www.wikidata.org/wiki/Q1"],
            "data_license": "CC0-1.0",
            "collection_timestamp": "2026-12-30T00:00:00+00:00",
            "data_quality_score": 50,
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
            "localized_names": {"en": ""},
            "localized_names_provenance": {"en": {"source": "wikidata"}},
            "legal_eligibility": {
                "rag_eligible": True,
                "commercial_eligible": True,
                "ml_training_eligible": True,
                "odbl_sharealike_applies": False,
                "attribution_required": False,
            },
            "schema_version": "3.0.0",
        }
        errs = validate_record(rec, schema_v3)
        self.assertTrue(any("non-finite" in e for e in errs))
        self.assertTrue(any("official_website" in e for e in errs))
        self.assertTrue(any("localized_names.en" in e for e in errs))
        self.assertTrue(any("localized_names_provenance.en.license" in e for e in errs))

    def test_native_script_name_never_placed_in_localized_en(self) -> None:
        rec = {
            "id": "wd_Q124195009",
            "name": "ચંદ્રાસર તળાવ",
            "name_en": None,
            "primary_source": "wikidata",
            "data_license": "CC0-1.0",
            "state": "Gujarat",
            "country": "India",
            "category": "lake_river",
            "latitude": 22.8551,
            "longitude": 71.6258,
        }
        loc, prov = build_localized_names(rec)
        self.assertNotIn("en", loc)
        self.assertEqual(loc["gu"], "ચંદ્રાસર તળાવ")
        self.assertEqual(prov["gu"]["method"], "canonical_native_script_detected")

    def test_bare_conflict_resolved_and_pinmeto_strictness(self) -> None:
        self.assertFalse(has_independent_verification({
            "primary_source": "wikidata",
            "contributing_sources": ["wikidata"],
            "verification_evidence": [{"type": "conflict_resolved", "details": "manual note"}],
        }))
        pinmeto = compute_legal_eligibility({
            "data_license": "CDLA-Permissive-2.0",
            "verification_status": "GEOGRAPHICALLY_VALIDATED",
            "source_identifiers": {"overture_datasets": ["Overture", "PinMeTo"]},
        })
        self.assertFalse(pinmeto["ml_training_eligible"])
        self.assertEqual(pinmeto["license_review_flag"], "PINMETO_RELEASE_NOTICE_REVIEW_REQUIRED")

    def test_confirmed_audit_fixes_and_multilingual_quality_bonus(self) -> None:
        self.assertEqual(CONFIRMED_FIXES["wd_Q6933740"]["district"], "Ernakulam")
        self.assertEqual(CONFIRMED_FIXES["wd_Q4849778"]["district"], "Kendrapara")
        self.assertEqual(CONFIRMED_FIXES["wd_Q7444210"]["category"], "garden_park")
        self.assertEqual(CONFIRMED_FIXES["oa_26571"]["district"], "Pathankot")
        self.assertEqual(CONFIRMED_FIXES["osm_w297287260"]["state"], "Punjab")
        self.assertIn("osm_w555716222", CLEAR_MISMATCHED_QID_RECORDS)
        self.assertIn("osm_w691012449", CLEAR_MISMATCHED_QID_RECORDS)
        self.assertTrue(check_noise_or_spam({"name": "[Duplicate] Gandhinagar Heliport", "category": "transportation"}, "Maharashtra")[0])
        sc_ta = score_regional_quality({"name_en": "Shore Temple", "localized_names": {"en": "Shore Temple", "ta": "கடற்கரைக் கோயில்"}})
        sc_mr = score_regional_quality({"name_en": "Raigad", "name_mr": "रायगड"})
        self.assertEqual(sc_ta, sc_mr)

    def test_native_script_in_name_en_never_copied_to_localized_en_and_no_cross_state_district_bleed(self) -> None:
        rec = {
            "id": "osm_n13476472650",
            "name": "డా. బీఆర్ అంబేడ్కర్ విగ్రహం",
            "name_en": "డా. బీఆర్ అంబేడ్కర్ విగ్రహం",
            "primary_source": "openstreetmap",
            "data_license": "ODbL-1.0",
            "state": "Andhra Pradesh",
            "country": "India",
            "category": "monument",
            "latitude": 16.5,
            "longitude": 80.6,
        }
        loc, _ = build_localized_names(rec)
        self.assertNotIn("en", loc)
        self.assertEqual(loc["te"], "డా. బీఆర్ అంబేడ్కర్ విగ్రహం")

        winner = {
            "id": "wd_Q1", "state": "Kerala", "district": None, "name": "Border Peak", "category": "mountain_trek",
            "data_license": "CC0-1.0", "contributing_sources": ["wikidata"], "verification_status": "CROSS_SOURCE_VERIFIED",
        }
        loser = {
            "id": "gn_2", "state": "Karnataka", "district": "Kodagu", "division": "Mysuru Division",
            "district_boundary_source": "osm", "name": "Border Peak", "category": "mountain_trek",
            "data_license": "CC-BY-4.0", "contributing_sources": ["geonames"], "verification_status": "GEOGRAPHICALLY_VALIDATED",
        }
        merge_record_into(winner, loser)
        self.assertEqual(winner["state"], "Karnataka")
        self.assertEqual(winner["district"], "Kodagu")
        self.assertEqual(winner["shared_states"], ["Karnataka", "Kerala"])

    def test_sinhala_script_detected_and_not_placed_in_localized_en(self) -> None:
        rec = {
            "id": "ov_0f7aefde-1342-47fa-9dc9-168fadd8a6ef",
            "name": "Sanchi Chethiyagiri Viharaya - සාංචි චේතියගිරි විහාරය",
            "name_en": None,
            "primary_source": "overturemaps",
            "data_license": "CDLA-Permissive-2.0",
            "state": "Madhya Pradesh",
            "country": "India",
            "category": "religious",
            "latitude": 23.48,
            "longitude": 77.74,
        }
        loc, _ = build_localized_names(rec)
        self.assertNotIn("en", loc)
        self.assertEqual(loc["si"], "Sanchi Chethiyagiri Viharaya - සාංචි චේතියගිරි විහාරය")
