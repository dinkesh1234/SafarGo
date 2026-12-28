"""Region-specific factual verification rules (out-of-state pins, NEEDS_REVIEW, category fixes).

Separates state-specific empirically confirmed audit findings from the reusable
`Processing/regional_verifier.py` engine so adding a new state never bloats core logic.
"""

from __future__ import annotations

from typing import Any

# Rajasthan empirically confirmed Step 2 findings (Dec 2026 audit)
RAJASTHAN_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1260346",     # Parbati Nadi point in Agra, UP
    "gn_1264670",     # Luni River mouth in Kutch, Gujarat
    "gn_1266906",     # Khari Nadi point in Agra, UP
    "gn_1267230",     # Kesarpura in Neemuch, MP
    "gn_1271713",     # Gandhi Sagar in Mandsaur, MP
    "gn_8440753",     # Bhiwani, Haryana
    "gn_8440755",     # Hindon Airport, Ghaziabad, UP
    "gn_8440935",     # GeoNames mislabel in Mahendragarh, Haryana
    "gn_8441115",     # Nimach, MP
    "gn_8993350",     # Neemuch, MP
    "osm_r17846772",  # Cholistan Wildlife Sanctuary, Pakistan
    "osm_r8974910",   # Kadana Reservoir, Mahisagar, Gujarat
    "osm_r9308456",   # Jessore WLS, Banaskantha, Gujarat
    "osm_r9309950",   # Gandhi Sagar WLS, Mandsaur, MP
    "osm_r9397372",   # National Chambal WLS point in Sheopur, MP
    "osm_w335534876", # Sri Giriraja Govardhan, Mathura, UP
    "osm_w677299023", # Balaram Ambaji WLS, Banaskantha, Gujarat
})

# Border streams verified inside Rajasthan ADM2 polygons where simplified OSM relation edge omits them.
RAJASTHAN_BORDER_STREAMS: dict[str, tuple[str, str]] = {
    "gn_10248377": ("Sawai Madhopur", "Bharatpur Division"),
    "gn_10251297": ("Kota", "Kota Division"),
    "gn_10251313": ("Kota", "Kota Division"),
    "gn_10251334": ("Kota", "Kota Division"),
    "gn_10303958": ("Udaipur", "Udaipur Division"),
    "gn_10473240": ("Sawai Madhopur", "Bharatpur Division"),
    "gn_1256108": ("Sawai Madhopur", "Bharatpur Division"),
    "gn_1259185": ("Baran", "Kota Division"),
}

# Verified NEEDS_REVIEW resolutions from Wikipedia REST API vs Wikidata / multi-source evidence.
RAJASTHAN_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q141548782": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_article_subject_mismatch",
        "details": "enwiki Sree_Baba_Ramdev_Temple resolves to Ramdevra village (Q7289326); retained temple honestly without invalid Wikipedia match.",
    },
    "wd_Q24935873": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_article_subject_mismatch",
        "details": "enwiki link resolves to Sopra village (Q15278569); retained temple honestly without invalid Wikipedia match.",
    },
    "wd_Q97459466": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_article_subject_mismatch",
        "details": "enwiki Kanswa_Temple links to unrelated UP village Q6365279; retained Kota temple (25.145, 75.883) honestly.",
    },
    "wd_Q3058213": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; 3,162 km2 Desert National Park (Wikipedia rounded 26.0, 70.5 vs Wikidata 26.317, 70.517).",
    },
    "wd_Q626690": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; 670 km Aravalli Range spans 4 states (Wikipedia 25.0, 73.5 vs Wikidata 24.593, 74.708).",
    },
}

# Landlocked Rajasthan beach noise: 9 quarantined, 1 reclassified to food_culture.
RAJASTHAN_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_2aab01b7-a5ee-45f1-839b-6d6acce1ca1d",  # Minamar Beach, Goa
    "ov_4b5e1ecb-4b39-4be3-9647-cdb285b7ff93",  # Jain Kites shop
    "ov_65d2771a-396a-4b72-8ad6-b6dd3f92dd64",  # Baga Beach, Goa
    "ov_69029a74-477f-4651-951b-cb8b92b7689f",  # Philippine BEACH
    "ov_6a4291aa-4efe-4f72-9e8a-d31f0b4a8649",  # Anjuna Beach Goa
    "ov_7d443323-7475-42ba-93bf-dcc1faf8470e",  # Anjuna Beach Goa
    "ov_81363cad-77f6-4e52-a184-3626a2393557",  # Bagha Beach Goa
    "ov_d29963d4-46ed-41c0-a9e7-0b74611b6e7d",  # Green Beach (Sikar)
    "ov_e0488068-46a9-4bac-b28c-65095d3f238a",  # Bolkheda village
})

RAJASTHAN_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_14e9ee8c-dbef-42b7-aa5e-8902c6e1889b",  # Slovak duplicate Národný park Kévaládév
    "ov_34c98ed6-51e1-404e-9bd3-2744b5ad0653",  # Rathambore mislocated in Khairthal-Tijara
    "ov_4661bb1d-2858-42cd-92c6-b1ad700c2d61",  # Gaushala (cow shelter)
    "ov_538bc088-ead2-4f2d-b8eb-93ce5570203b",  # Ranthambore Safari mislocated in Jaipur
    "ov_58cf8bde-2fd2-45f8-938a-f885c952ef48",  # Jawahar Circle Jaipur traffic circle
    "ov_72450385-21a4-4ec0-a7a4-001d5bac5571",  # Thar Desert mislocated in Jaipur
    "ov_7f247113-54f7-429f-9221-feccf7f78985",  # Private tour operator Wild Tracks with Arwaz
    "ov_7f899cd6-4401-4843-a156-4f88a5f8cc47",  # Village Kumariya Khera
    "ov_8268c9b3-be93-4606-b5f5-8281fb7e1fe4",  # Sariska mislocated in Jaipur
    "ov_850312d5-d8f6-4f31-8673-df73e059de4c",  # Private tour operator Wild Territory by Arwaz
    "ov_9cf575f3-7c22-4724-8732-7a5bead079df",  # Private tour operator Wild Territory by Arwaz
    "ov_9e9783eb-8ab5-4c83-a50f-0183b96de38b",  # Ranthambore mislocated in Jaipur
    "ov_b037f84a-f2ca-43b1-b08f-2b1dc5365ce4",  # Ranthambore mislocated in Jaipur
    "ov_da47057c-a0de-4748-b011-b1a6214c0564",  # Ranthambore mislocated in Jaipur
    "ov_e578bac7-b967-4246-a783-adc3ff515656",  # Private residence Bijapur Family Home
    "ov_f88122dc-5e18-4506-8083-f935abf757c8",  # Generic "Park"
})

RAJASTHAN_EXTRA_HERITAGE_NOISE_TOKENS: tuple[str, ...] = (
    " circle", "circle ", "chauraha", " chowk", "chowk ", "colony",
    " road", " marg", " gali", " street", " lane", "aburoad",
)


def rajasthan_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    nl = (rec.get("name") or "").lower()
    cat = rec.get("category")

    if rid == "ov_5a385f0d-4aad-4aa6-9917-e2d03a9feb5b":
        return "food_culture", "chopati_street_food_promenade_not_beach"
    if cat == "national_park":
        if "forest lodge" in nl:
            return "accommodation", "heritage_forest_lodge_not_national_park"
        if "badal mahal" in nl:
            return "monument", "palace_monument_not_national_park"
        if any(k in nl for k in ("leopard reserve", "forest reserve", "jawai safari", "biological park", "bird sanctuary")):
            return "wildlife_sanctuary", "reserve_or_sanctuary_not_national_park"
    return None, None
