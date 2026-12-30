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



# Madhya Pradesh empirically confirmed Step 2 findings (Dec 2026 audit)
MADHYA_PRADESH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_7668580",      # Swami Vivekananda Airport, Raipur, Chhattisgarh
    "gn_1263809",      # Manendragarh, Chhattisgarh
    "gn_1268393",      # Kalinjar Fort, Banda, UP
    "osm_w1098858972", # Madfa Fort, Chitrakoot, UP
    "gn_1261871",      # Naraini, Banda, UP
    "gn_1263497",      # Markundi, Chitrakoot, UP
    "gn_1254528",      # Tikaria, Chitrakoot, UP
    "gn_1267158",      # Khajraha, Jhansi, UP
    "gn_1270093",      # Hinaota, Lalitpur, UP
    "gn_1276025",      # Bhawani Mandi, Jhalawar, Rajasthan
    "gn_1260889",      # Pagaria, Jhalawar, Rajasthan
    "gn_1278661",      # Anas Station, Dahod, Gujarat
    "gn_1272829",      # Dharni, Amravati, Maharashtra
    "gn_1275493",      # Birsola Railroad Station, Gondia, Maharashtra
    "osm_r15662178",   # Bhoramdev WLS, Kabirdham, Chhattisgarh
    "osm_r21376802",   # Dhaulpur-Karauli Tiger Reserve, Rajasthan
    "osm_w666529511",  # Bassi WLS, Chittorgarh, Rajasthan
    "osm_w666683432",  # Guru Ghasidas National Park, Chhattisgarh
    "osm_w668643371",  # Kaimur WLS, Mirzapur/Sonbhadra, UP
    "osm_w669213621",  # Ratanmahal WLS, Dahod, Gujarat
    "osm_w669648404",  # Achanakmar WLS/Tiger Reserve, Mungeli, Chhattisgarh
    "osm_w677938771",  # Amba Barwa WLS, Buldhana, Maharashtra
    "osm_w678195199",  # Melghat WLS, Amravati, Maharashtra
    "osm_w679320215",  # Yawal WLS, Jalgaon, Maharashtra
    "osm_w682767837",  # Melghat Tiger Reserve, Amravati, Maharashtra
})

MADHYA_PRADESH_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q1023674": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_dms_decimal_typo_overridden_by_wikidata",
        "details": "wikibase_item_match=True; enwiki summary stores DMS 22°11'N 75°35'E mistakenly as decimal (22.11, 75.35); true decimal is (22.1833, 75.5833) matching Wikidata (22.176944, 75.585556).",
    },
    "wd_Q1145416": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Satpura Range spans ~900 km across Gujarat, Maharashtra, and Madhya Pradesh.",
    },
    "wd_Q271435": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Vindhya Range spans >1,000 km across Central India.",
    },
    "wd_Q3092341": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Sanjay National Park covers ~466 km2 in Sidhi/Singrauli.",
    },
    "wd_Q3364416": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki summary returned wikibase_item_match=False despite matching coordinates; retained honestly as GEOGRAPHICALLY_VALIDATED without invalid Wikipedia verification claim.",
    },
    "wd_Q5641066": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Halali Reservoir is a large water body spanning Bhopal/Vidisha/Raisen.",
    },
}

MADHYA_PRADESH_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_2389a6db-82e4-4d32-a971-47091d8a9465",  # Porwal plaza (Mandsaur)
    "ov_42901f63-50e1-49c0-add6-f53447778b42",  # Bhaga Beach Goa (mislocated in Indore)
    "ov_b5e57c83-4d67-4a43-bd36-b5d0eb5ed439",  # Juhu Beach Mumbai (mislocated in Bhopal)
})

MADHYA_PRADESH_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_d645270c-9647-4a41-9fbb-6db45787da9f",  # Jim Corbett NP (Uttarakhand, mislocated in Chhindwara)
    "ov_be9bd53b-f2cf-455a-aaf0-26b8cba91d73",  # Kahna NP (mislocated in Bhopal; real park is Mandla/Balaghat)
    "ov_d6487ea8-2844-42d1-938d-327d48183064",  # Mp forest department (government office, Shahdol)
    "ov_40868e22-4fbe-4196-9c49-3c1136e3fc33",  # Indian jungle Army (tour operator, Seoni)
    "ov_8f5ceb48-a813-4324-922e-91a8987e6178",  # Indian jungle Army (tour operator, Seoni)
})


def madhya_pradesh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    cat = rec.get("category")

    if rid == "gn_10507698":
        return "lake_river", "river_island_t_isl_not_coastal_beach"
    if rid == "ov_73abd679-b8a2-4ef1-a610-743dbf191297":
        return "food_culture", "bistro_resort_not_coastal_beach"
    if rid == "ov_391a186d-392a-4a60-8ee5-c2d91e532cdd":
        return "accommodation", "luxury_safari_lodge_not_national_park"
    if cat == "national_park":
        if rid in (
            "ov_30db9208-391b-471a-8dfc-d08ef97eb555",  # National Chambal Sanctuary
            "ov_6be01425-29bf-49c2-ad38-afcdf3db65f9",  # Pachmarhi Biosphere Reserve
            "ov_9cba84bb-7be8-44c0-82e1-a2e0d92d23a0",  # Durgavatitigerreserve
            "ov_c0a5f206-8c85-4665-8e56-ed5b4d5dd62b",  # Dumna Nature Reserve Jabalpur
            "ov_eb7e45d6-e788-4152-b1f7-4e873af0fa68",  # Khawasa Buffer Zone
        ):
            return "wildlife_sanctuary", "sanctuary_reserve_or_buffer_not_national_park"
    return None, None



# Uttar Pradesh empirically confirmed Step 2 findings (Dec 2026 audit)
UTTAR_PRADESH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1258261",       # Red Fort, Delhi
    "gn_6482658",       # Maidens Hotel, Delhi
    "gn_6489440",       # Astoria, Delhi
    "gn_6619403",       # Bus Terminal, Delhi
    "gn_6690331",       # Akshardham, Delhi
    "gn_7732851",       # Akshardham, Delhi
    "osm_n6512751619",  # Seemapuri Depot, Delhi
    "oa_26573",         # Pantnagar Airport, Uttarakhand
    "gn_6508256",       # Hotel Great Value, Dehradun, Uttarakhand
    "gn_6511952",       # Quality Inn Corbett Jungle Resort, Uttarakhand
    "gn_6942188",       # Bhairav Kund, Uttarakhand
    "gn_7117985",       # Banbasa, Uttarakhand
    "gn_7668603",       # Jolly Grant Airport, Dehradun, Uttarakhand
    "osm_n12506127975", # Kathpulia Forest Chowki, Uttarakhand
    "osm_n12506308092", # FRH Dhela, Corbett, Uttarakhand
    "osm_r8815465",     # Rajaji National Park/Tiger Reserve, Uttarakhand
    "osm_w678758041",   # Sonanadi WLS, Uttarakhand
    "osm_w682980216",   # Corbett Tiger Reserve, Uttarakhand
    "osm_r9435774",     # Bandh Baretha WLS, Rajasthan
    "osm_w669367044",   # Bagdara WLS, Sidhi, MP
    "osm_w668769113",   # Kaimur WLS, Bihar
})

UTTAR_PRADESH_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q105710358": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Purani_Mosque returned wikibase_item_match=False; retained Dewaitha mosque honestly as GEOGRAPHICALLY_VALIDATED without invalid Wikipedia verification claim.",
    },
    "wd_Q271435": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Vindhya Range spans >1,000 km across Central India.",
    },
    "wd_Q6375178": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Katarniaghat Wildlife Sanctuary covers ~400 km2 in Bahraich.",
    },
}

UTTAR_PRADESH_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_16540914-c072-4c9b-83a9-782203b6f3ef",  # Anjuman Beach Goa (Gorakhpur)
    "ov_1beb3938-c48d-4851-ad9a-5092d212d523",  # Varkala Beach, Kerala (Hardoi)
    "ov_347eb749-3f02-4311-86ae-649076752112",  # Jumera Beach Dubai (Lucknow)
    "ov_3773d399-1e10-46e0-b6df-c411f13c040b",  # Madgaon East Beach, Goa (Mathura)
    "ov_439b3e57-f527-4855-9013-8b35972391a7",  # Goa Vasko (Fatehpur)
    "ov_c6431653-6dcd-49e7-be2b-ad39277b6a83",  # Meera Mar Beach, Goa (Gautam Buddh Nagar)
    "ov_a83b9ed5-3e18-43f0-abd5-21781e51f16d",  # Koko beach (Lucknow, invalid coastal beach)
    "ov_c675c030-d118-4ca6-890a-6ec333ac5fa2",  # Dubbi beach (Lucknow, invalid coastal beach)
})

UTTAR_PRADESH_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_0387e2b5-0b6b-4a1b-bf71-e11bb3ed85e0",  # Bandhavgarh NP (MP, mislocated in Gautam Buddh Nagar)
    "ov_1dab4973-5313-47c3-b8f7-9095e4bffd7d",  # Jim Korbett NP (Uttarakhand, mislocated in Bijnor)
    "ov_62ecd601-6ba7-4434-a309-2c155897f541",  # Dhudhva NP (mislocated in Lucknow; real park in Lakhimpur Kheri)
})


def uttar_pradesh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    cat = rec.get("category")

    if rid in (
        "gn_10504642",                              # Sapt Maharaj (T.ISL)
        "ov_041636c0-188d-478e-9257-c62b6d860f09",  # River Ganges Island
        "ov_244eb7bf-f6a9-4260-a64b-c82eea3d87bd",  # Chuka Beach (Pilibhit reservoir shore)
        "ov_42d91a8c-3a93-4f28-966c-731899cfe73d",  # Chuka Beach (Pilibhit reservoir shore)
        "ov_2bea71d3-d7af-404a-817e-3732cdfb914c",  # Baruasagar Kolwa
        "ov_e423f7d8-6b56-4c95-bdbc-eb5ac14dce4b",  # Laxmi Talab, Jhansi
    ):
        return "lake_river", "river_lake_or_reservoir_shore_not_coastal_beach"
    if rid in (
        "ov_6e9bd2f3-7e25-4c34-afbe-0fc6acaadd25",  # Rajghat
        "ov_83a5ef64-ea3e-4d2a-91ba-1183c3f757a3",  # Sangam, Prayagraj
        "osm_n11697211347",                         # Dashashwamedh Ghat, Prayagraj
        "osm_n14524871209",                         # Sandeepan Ghat, Kaushambi
        "osm_n3078451545",                          # Balkeshwar Ghat, Agra
    ):
        return "religious", "sacred_river_ghat_not_coastal_beach"
    if rid == "ov_12db2482-8e6a-4162-8981-e1acfbbbe3dd":
        return "garden_park", "garden_not_national_park"
    if cat == "national_park" and rid in (
        "ov_3143d4f9-1893-4aec-bfd3-77a61423172d",  # Amangarh Tiger Reserve
        "ov_565ff059-69cc-460e-892a-b063bd60968e",  # Kishanpur Wildlife Sanctuary
        "ov_9f10672b-3039-4451-a006-68dbd4e6c019",  # Surajpur Bird Sanctuary
        "ov_609dc674-506b-4fea-a834-111f3224797c",  # Chuka Spot, Pilibhit
    ):
        return "wildlife_sanctuary", "sanctuary_or_reserve_not_national_park"
    return None, None



# Bihar empirically confirmed Step 2 findings (Dec 2026 audit)
BIHAR_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1277237",       # Bansdih Road Railroad Station, Ballia, UP
    "osm_r1765042",     # Sohagibarwa WLS, Maharajganj, UP
    "osm_w669561156",   # Koderma WLS, Jharkhand
    "gn_10838937",      # Banka hill point, Chatra, Jharkhand
    "gn_10835379",      # Thanda, Palamu, Jharkhand
    "osm_n6210021857",  # Jogia, Palamu, Jharkhand
    "osm_n9456380439",  # Dilwa, Koderma, Jharkhand
})

BIHAR_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q19595682": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_coordinate_error_retained_wikidata",
        "details": "wikibase_item_match=True; enwiki summary reports (25.0122, 85.7458) which is ~30 km east of Rajgir; Wikidata (25.0045, 85.44459) correctly locates the stupa in Nalanda.",
    },
    "wd_Q2428291": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Valmiki National Park / Tiger Reserve covers ~335-899 km2 across northern West Champaran.",
    },
}

BIHAR_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_77c9b74a-e9e2-44a8-95e1-9df7e202b3aa",  # See Beach Puri (Odisha, mislocated in Bhojpur)
    "ov_7ec39a4d-1c26-4fa3-8abe-82b4f964ace9",  # Beach Post (Aurangabad)
    "ov_8af3423b-d37d-495a-8ccb-fa231be0478c",  # Ankit baiyanpa (personal name, West Champaran)
})

BIHAR_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_233a6ed4-fd50-4b12-b35b-976dd24b2756",  # 3 No Bus Stand Chowk (Nawada junction)
    "ov_f637f7ed-f59d-4068-9dee-995e3dddd73f",  # Sonarpatti (neighborhood in Saran)
})


def bihar_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_44962428-16d1-4149-9664-dc572ffb1082",  # Ganga Beach Patna
        "ov_85a1de4c-1320-446f-b1ca-5fd7977750ad",  # Ganga Diara, Patna
    ):
        return "lake_river", "river_bank_or_diara_not_coastal_beach"
    if rid in (
        "ov_b8d31430-71b4-4e90-a262-504ee503b4e2",  # Gai Ghat, Patna
        "osm_n12595618304",                         # chhath ghat, Saran
        "osm_n7077037109",                          # Chhath Ghaat, Bhojpur
    ):
        return "religious", "sacred_river_ghat_not_coastal_beach"
    if rid == "ov_237910d9-455d-4a7b-b263-18c3316a85b32":
        return "religious", "chhath_puja_ghat_committee_not_wildlife_sanctuary"
    if rid == "ov_84592e03-5a44-4bd0-a9fc-28be4b964ca5":
        return "wildlife_sanctuary", "bird_sanctuary_not_national_park"
    if rid == "ov_f1684476-36dd-43ef-966b-a301335c232b":
        return "garden_park", "eco_park_not_national_park"
    return None, None



# Jharkhand empirically confirmed Step 2 findings (Dec 2026 audit)
JHARKHAND_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "osm_n13652486932",  # Merughati (natural.bay, outside JH polygon)
    "gn_1254291",        # Tiura Pipardih, Bihar (24.55, 83.8)
})

JHARKHAND_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_40a2071b-5aaa-471a-b068-2e2349004d06",  # Vagatur Beach (Goa, mislocated in Latehar)
    "ov_5a8e673e-dbd1-4595-8b43-6b44ccab7410",  # Digha Beach West Bengal (mislocated in Ranchi)
})

JHARKHAND_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_aa4f7e43-fe57-4dba-bc9a-3fa4aa73ab7d",  # Betla NP mislocated in Ranchi (real park is Latehar)
})


def jharkhand_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_8f809928-b8e7-45ac-bb4d-61c8f30d4b72":
        return "wildlife_sanctuary", "hazaribagh_is_wildlife_sanctuary_not_national_park"
    return None, None



# Chhattisgarh empirically confirmed Step 2 findings (Dec 2026 audit)
CHHATTISGARH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1253860",       # Umarkot, Odisha
    "gn_1259003",       # Raighar, Odisha
    "gn_1260414",       # Paparhahandi, Odisha
    "gn_1266029",       # Kotaparh, Odisha
    "gn_1266923",       # Kharhial Road, Odisha
    "gn_1268772",       # Junagarh, Odisha
    "gn_1275254",       # Borigumma, Odisha
    "osm_r1931146",     # Hirakud Reservoir, Odisha
    "osm_w669785084",   # Sunabeda WLS, Odisha
    "osm_w667664511",   # Betla National Park, Jharkhand
    "osm_r9285173",     # Mahauadanr WLS, Jharkhand
    "osm_w667675149",   # Palamau WLS/Tiger Reserve, Jharkhand
    "gn_8446633",       # Kanaha, Madhya Pradesh
    "osm_r15588876",    # Kanha National Park, Madhya Pradesh
    "osm_r9268491",     # Sanjay National Park/Tiger Reserve, Madhya Pradesh
    "osm_r9312342",     # Sanjay Dubri WLS/Tiger Reserve, Madhya Pradesh
    "osm_w670217758",   # Bhamragarh WLS, Maharashtra
    "osm_r1714201",     # Govind Ballabh Pant Sagar, Uttar Pradesh
})

CHHATTISGARH_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q4853389": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (21.179444, 80.7525),
        "details": "Wikidata stored Raipur (21.237778, 81.607778, ~89 km east); corrected to Wikipedia + Overture Dongargarh temple consensus (21.179444, 80.7525, Rajnandgaon).",
    },
    "wd_Q5221212": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (18.8966, 81.345),
        "details": "Wikidata stored (19.136195, 81.378056, ~26 km north); corrected to 4-source Dantewada consensus (Wikipedia, wd_Q143221820, gn_10781327, Overture ov_1d85ba31).",
    },
    "wd_Q6733045": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (22.2884, 82.1599),
        "details": "Wikidata stored Korba (22.883, 82.159, ~66 km north); corrected to Wikipedia + Overture Ratanpur temple consensus (22.2884, 82.1599, Bilaspur).",
    },
}

CHHATTISGARH_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset()
CHHATTISGARH_NP_QUARANTINE_IDS: frozenset[str] = frozenset()


def chhattisgarh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_84429c00-a0bb-4598-befb-f5a9f87c12c4":
        return "lake_river", "gangrel_dam_reservoir_not_coastal_beach"
    if rid == "ov_b8f20e1a-a2dd-43d8-86a6-0b39c88d1530":
        return "cave", "kailash_kotumsar_cave_not_national_park"
    return None, None



# Jharkhand Hundru Falls 4-source consensus fix (Wikidata rounded 0.05 deg vs GeoNames+OSM+Overture within 80 m)
JHARKHAND_CONFLICT_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q3694612": {
        "fix_coords": (23.450583, 85.666114),
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_exact_waterfall_consensus",
        "details": "Updated rounded Wikidata coord (23.45, 85.65) to 3-source consensus: OSM osm_n2827211755 (23.450583, 85.666114), GeoNames gn_11627646 (23.45059, 85.66612), Overture ov_943d50a3 (23.450136, 85.666771).",
    },
}

# Odisha empirically confirmed Step 2 findings (Dec 2026 audit)
ODISHA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_10128963",       # Iberostar Tucan All Inclusive (Playa del Carmen, MEXICO; inverted lon)
    "gn_10243942",       # Hotel Carmen Inn (Playa del Carmen, MEXICO; inverted lon)
    "gn_9887435",        # Maya Villa Condo Hotel (Playa del Carmen, MEXICO; inverted lon)
    "osm_w669642430",    # Udanti-Sitanadi Tiger Reserve, Chhattisgarh
    "osm_w680051181",    # Kanger Valley (Ghati) National Park, Chhattisgarh
    "osm_w682114502",    # Sitanadi WLS, Chhattisgarh
    "gn_1277109",        # Bara Jamda, Jharkhand
})

ODISHA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q19573128": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Museum_of_Tribal_Arts_and_Artifacts returned wikibase_item_match=False; retained honestly as GEOGRAPHICALLY_VALIDATED.",
    },
    "wd_Q465055": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Eastern Ghats span ~1,750 km along eastern India.",
    },
    "wd_Q7915407": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (20.858389, 86.335556),
        "details": "wikibase_item_match=True; Wikidata longitude 86.0856 placed Varahanatha Temple ~26 km west of Jajpur town; corrected to Wikipedia (20.858389, 86.335556) on Baitarani river in Jajpur.",
    },
}

ODISHA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset()

ODISHA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_e59c22b5-b886-42b3-a669-20d5e1ea88f3",  # SMFG India Credit Co. finance branch
    "ov_1212060d-d347-4782-8f49-0d6316e0d464",  # Kanger Ghati NP (Chhattisgarh, in Koraput)
    "ov_25c2f720-9345-4b94-8e7b-9620f963a5df",  # Bhitarkanika NP mislocated in Khordha
    "ov_cda4aad6-d0c2-4d63-a669-f73ddc3eb15c",  # Simlipal NP mislocated in Kalahandi
})


def odisha_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_162e9294-ccb6-4fe3-8f56-18e80523a400":
        return "accommodation", "jungle_resort_not_national_park"
    if rid == "ov_3343e532-5844-4efa-93b3-42b2b9301132":
        return "wildlife_sanctuary", "tiger_reserve_not_national_park"
    return None, None



# West Bengal empirically confirmed Step 2 findings (Dec 2026 audit)
WEST_BENGAL_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_11629515",       # Tiradih Railway Station, Jharkhand
    "gn_1262429",        # Muri, Jharkhand
    "osm_n9214916475",   # Illoo, Jharkhand
    "gn_1268720",        # Kachna, Bihar
    "gn_10419305",       # Soreng Reserved Forest, Sikkim
    "osm_r9284290",      # Barsey Rhododendron WLS, Sikkim
    "osm_r14937802",     # Sundarbans polygon centroid in Bangladesh
    "osm_r7099949",      # Altadighi National Park, Bangladesh
    "osm_w1012210565",   # Altadighi National Park, Bangladesh
})

WEST_BENGAL_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q463874": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_linear_heritage_endpoint_variance",
        "details": "wikibase_item_match=True; Darjeeling Himalayan Railway spans ~88 km from New Jalpaiguri (Wikipedia 26.684, 88.444) to Darjeeling (Wikidata 27.045, 88.267).",
    },
    "wd_Q7395916": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Sabarna_Sangrahashala returned wikibase_item_match=False and no coordinates; retained honestly as GEOGRAPHICALLY_VALIDATED.",
    },
}

WEST_BENGAL_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset()

WEST_BENGAL_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_4f997017-b7a6-414b-a551-507c42b12f4a",  # Pin Valley NP (Himachal, in Hooghly)
    "ov_7cc72c0e-fa1c-4d29-ab94-e52f2fd14f79",  # Betla NP (Jharkhand, in Kolkata)
    "ov_aa18f03e-ebe1-417b-9d94-c69cce0681f8",  # Simlipal NP (Odisha, in Howrah)
    "ov_240c9606-7cd0-4902-88e0-f580980bef69",  # Sunderbans mislocated in Kalimpong (Himalayas)
    "ov_05069523-507c-4d06-a1e2-e772988fdbb5",  # Lataguri Forest mislocated in Kolkata
    "ov_babf366a-4faf-4146-ac5e-9cc65f4ff305",  # Sundarbans mislocated in Kolkata
    "ov_13b79bb1-05a5-4d5e-9f46-afb7784f576f",  # Rajbari NP (Tripura, in Cooch Behar)
    "ov_c9610018-dd2f-445a-86a1-8d90cb9b24e9",  # Generic "Picnic Spots"
})


def west_bengal_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_83726b5c-094e-435a-a6b5-f35a7d19a2c1",  # New Town Eco Park
        "ov_988ed36c-c951-4e01-a780-cfc5558d9d08",  # Lalgarh Eco Park
        "ov_b1c9eaaf-1aed-4d81-885e-048a314fe2f7",  # Neeldeep Garden
        "ov_f70051d2-357a-47a4-94a7-d5f2866e9d1a",  # Ecological park in khairbari forest
    ):
        return "garden_park", "urban_or_eco_park_not_national_park"
    if rid == "ov_6e889637-d9ba-45e4-87c1-a30c24a52be3":
        return "accommodation", "jungle_camp_not_national_park"
    return None, None



# Telangana empirically confirmed Step 2 findings (Dec 2026 audit)
TELANGANA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "osm_w669572140",  # Pamed Wild Buffalo WLS, Bijapur, Chhattisgarh
    "osm_w670872941",  # Chincholi WLS, Kalaburagi, Karnataka
})

# Border / interstate dams just outside simplified OSM edge (<= 1.5 km) snapped with explicit tag.
TELANGANA_BORDER_DAMS: dict[str, tuple[str, str, str]] = {
    "osm_w1373886453": ("Mancherial", "Telangana State", "osm_border_snap_0.05km"),
    "osm_w646244304": ("Jogulamba Gadwal", "Telangana State", "interstate_border_dam_ap_tg_0.39km"),
    "osm_w135953153": ("Nagarkurnool", "Telangana State", "interstate_border_dam_ap_tg_1.45km"),
    "osm_w739010475": ("Nalgonda", "Telangana State", "interstate_border_dam_ap_tg_1.04km"),
}

TELANGANA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q104533648": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_coordinate_error_retained_wikidata",
        "details": "Wikidata (17.487483, 78.530963) correctly locates Hyderabad Kalibari in Vivekanandapuram/Sainikpuri (Medchal-Malkajgiri); enwiki summary (17.2915, 78.3151) is ~28 km SW near Shamshabad.",
    },
    "wd_Q127499823": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Amrabad Tiger Reserve covers ~2,611 km2 in Nagarkurnool/Nalgonda.",
    },
    "wd_Q1579454": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Nallamala Hills span across Telangana and Andhra Pradesh.",
    },
    "wd_Q3092314": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (17.34, 78.585833) and OSM osm_w1025484565 (17.340811, 78.584884) agree within 135 m at Vanasthalipuram (Ranga Reddy); enwiki (17.6, 78.7833) is ~35 km NE.",
    },
    "wd_Q38303": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (19.285, 78.503),
        "details": "Wikidata (19.133333, 78.066666) was ~49 km SW in Nirmal; corrected to Wikipedia + Overture ov_7150f2e1 (19.283966, 78.501472) consensus (within 195 m) in Adilabad.",
    },
    "wd_Q3895706": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Nagarjunsagar-Srisailam Tiger Reserve spans ~3,728 km2 across Telangana and Andhra Pradesh.",
    },
    "wd_Q5686078": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (17.32615, 78.59901),
        "details": "Wikidata Q5686078 pointed to Tomb of Begum Hayat Bakshi at Qutb Shahi complex (17.395, 78.396111); corrected to Hayat Bakshi Mosque, Hayathnagar consensus matching Wikipedia Q5686078 and wd_Q130552377 (17.32615, 78.59901, Ranga Reddy).",
    },
    "wd_Q7361521": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Sriram_Sagar_Reservoir resolves to Q7586496 (Sriram Sagar Project dam at 18.9675, 78.3431); Wikidata reservoir point (19.0081, 78.2062) retained honestly as GEOGRAPHICALLY_VALIDATED.",
    },
}

TELANGANA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_0228f4e1-8d64-49ab-9a7f-dae6a4ef5fad",  # Ramapuram Beach, Chirala (AP)
    "ov_508c64b2-896c-4a37-b8e2-da3634cc5a40",  # Chennai Merina Beach (TN)
    "ov_837aab62-e35b-46ef-b03f-1c9bed44f0b5",  # Marina Beach Chennai (TN)
    "ov_c5a46305-e4bc-448b-a580-23f273245abf",  # Perupalem Beach (AP)
    "ov_d0da4a33-4342-4c66-8caa-ca8410b5f626",  # Baga Beach, Goa
    "ov_d3ccbb6a-0d77-4da7-911f-6a0ba7d4ad4e",  # Bheemili Beach Vizag (AP)
    "ov_e3d9e732-cf14-4807-bdf4-d47e8d5f0f78",  # Goa Calangute Beach
    "ov_e70f96b2-e91d-4192-a881-b04035f3b578",  # Goa Beaches
    "ov_e95005fc-d19b-4ad7-bdf3-bf7fc3fc92f1",  # Alacriti demo biller one (IT test artifact)
})

TELANGANA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_a1e5590d-d062-41f7-b584-cfa8a162fa45",  # Kammaripeta village/locality noise in Jagtial
})


def telangana_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_6fb6937b-c1e4-4cb2-804d-2f87fbb0448c":
        return "mountain_trek", "gutta_hill_not_coastal_beach"
    if rid == "osm_n3538232422":
        return "lake_river", "anakatta_check_dam_not_coastal_beach"
    if rid == "osm_w1133285408":
        return "transportation", "bus_bay_not_coastal_beach"
    if rid == "ov_86217a2c-1405-40e5-90c1-56f6923e6a54":
        return "tourist_attraction", "viewpoint_not_national_park"
    return None, None



# Andhra Pradesh empirically confirmed Step 2 findings (Dec 2026 audit)
# Note: Pre-2014 undivided-AP records inside Telangana's 33-district OSM polygons (392 unmapped + 9 mapped)
# and Yanam enclave (Puducherry UT, relation/10088316) are additionally detected via exact polygon lookup.
ANDHRA_PRADESH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_10337549",   # Madlu Vagu, Gadchiroli, Maharashtra
    "gn_10450220",   # Haldi Nala, Nizamabad, Telangana
    "gn_10459509",   # Sangamnath Temple, Yadgir, Karnataka
    "gn_10466069",   # Dattatreyaswamy Temple, Raichur, Karnataka
    "gn_10790518",   # Thangamuthu Kulam, Thiruvallur, Tamil Nadu
    "gn_10973090",   # Sali Vagu, Peddapalli, Telangana
    "gn_1252795",    # Yanam, Puducherry UT enclave
    "gn_1260067",    # Patrapur, Ganjam, Odisha
    "gn_1274123",    # Chinta River, Bhadradri, Telangana
    "gn_1275398",    # Bodagiri, Ganjam, Odisha
    "gn_1275477",    # Bisanattam Railroad Station, Kolar, Karnataka
    "gn_1275952",    # Bhima River, Yadgir, Karnataka
    "gn_8440103",    # Muran Nadi, Koraput, Odisha
    "gn_8440124",    # Telengiri Nadi, Koraput, Odisha
    "gn_8440132",    # Jagdalpur, Bastar, Chhattisgarh
    "gn_10603334",   # Godavari Island, Telangana
})

# Interstate water body retained in AP despite centroid falling on TG side of border.
ANDHRA_PRADESH_INTERSTATE_KEEP_IDS: frozenset[str] = frozenset({
    "wd_Q34911844",  # Nagarjuna Sagar reservoir (shared AP/TG border)
})

ANDHRA_PRADESH_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q15698025": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (16.203136, 80.393572) matches OSM osm_n5375826774 (16.203136, 80.3935718, Garapadu / గారపాడు) to 6 decimal places in Vatticherukuru mandal, Guntur; enwiki (16.21, 80.19) is ~22 km west.",
    },
    "wd_Q1579454": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Nallamala Hills span across Andhra Pradesh and Telangana.",
    },
    "wd_Q17986881": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (15.373768, 78.279965) matches Overture ov_224c6531 (15.3747, 78.27919, Nandavaram Sri Chowdeshwari Temple, Nandyal) within 133 m; enwiki (13.2783, 76.4779) points to a different temple in Tumakuru, Karnataka.",
    },
    "wd_Q3895706": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Nagarjunsagar-Srisailam Tiger Reserve spans ~3,728 km2 across Andhra Pradesh and Telangana.",
    },
    "wd_Q465055": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Eastern Ghats span ~1,750 km along eastern India.",
    },
}

ANDHRA_PRADESH_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_23e704d6-4b9b-41b5-a3d6-5f7d98911044",  # Calengute, Goa (NTR)
    "ov_8b0f2e0c-9031-49f7-b6c9-bd04f7088e9d",  # Covelong Beach, Chennai (SPSR Nellore)
})

ANDHRA_PRADESH_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_4eff959d-f5bf-4569-9e6a-12d4c0ac863c",  # Generic "Reserve Forest of India" noise
})

ANDHRA_PRADESH_CONFLICT_CONSENSUS_IDS: dict[str, dict[str, Any]] = {
    "wd_Q7796914": {
        "reason": "multi_source_consensus_kept_wikidata",
        "details": "Thotlakonda Wikidata (17.8264, 83.4094) agrees with Overture ov_310c92a5 (17.828513, 83.409184, 236 m) and OSM osm_n7082431085 (17.822167, 83.414266, 695 m); rejected 9 km alternate OSM centroid.",
    },
}


def andhra_pradesh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_81dd38fc-7909-4805-8661-8bbc7b06c8fa":
        return "lake_river", "inland_river_bank_not_coastal_beach"
    if rid == "gn_1262250":
        return "lake_river", "godavari_delta_river_island_not_beach"
    if rid in (
        "ov_0330fbf4-152e-4de8-a5a6-f1279e0e3b6d",  # Pulicat Lake Bird Sanctuary
        "ov_7ebd9225-f0e8-4771-a8f5-8e3fd6580605",  # Kolleru Bird Sanctuary
        "ov_a97d3db1-a832-4b19-ab3c-eb2354ee8c0e",  # Kambalakonda Wildlife Sanctuary
        "ov_d18a1e57-d235-415b-b564-52c10ad8d232",  # Uppalapadu Bird Sanctuary
    ):
        return "wildlife_sanctuary", "bird_or_wildlife_sanctuary_not_national_park"
    return None, None



# Karnataka empirically confirmed Step 2 findings (Dec 2026 audit)
KARNATAKA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_11460034",     # Pundankerigudde, The Nilgiris, TN
    "gn_11460035",     # Ambur Halla, The Nilgiris, TN
    "gn_11460113",     # Sigur River, The Nilgiris, TN
    "gn_8441618",      # Yerla, Sangli, MH
    "gn_8441619",      # Chandni Nadi, Sangli, MH
    "osm_r1606895",    # Jurala Reservoir, Narayanpet, TG
    "osm_r21656428",   # Aralam WLS, Kannur, KL
    "osm_r4192204",    # Sathyamangalam WLS/Tiger Reserve, Erode, TN
    "osm_r7822700",    # Stanley Reservoir, Salem, TN
    "osm_r9420649",    # Cauvery North WLS, Krishnagiri, TN
    "osm_w159049306",  # Mudumalai National Park, The Nilgiris, TN
    "osm_w994985944",  # Pazhassi Raja Landscape Museum, Wayanad, KL
})

KARNATAKA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_05bc7510-c87f-409f-9e44-ed20059159c3",  # Kollam, Kerala (Bengaluru)
    "ov_0a380cce-1b93-477f-b547-278260c9893a",  # Goa Colangute (Bengaluru)
    "ov_1102ee9d-eb2c-48a1-8ac9-c4f4976dd559",  # Paradise Beach, Pondicherry (Bengaluru)
    "ov_153d3f89-bad6-41dd-85ff-0627f3dbd455",  # Calangute Beach, Goa (Bengaluru)
    "ov_16bcf7a4-faf6-4749-9488-ed0a99948f93",  # Calangute Beach, Goa (Bengaluru)
    "ov_24c2650b-8833-4376-b94b-7edd615e0c75",  # Honnavar Beach mislocated in Bengaluru
    "ov_26e66edd-aefa-4c44-96b2-678f1ba5b8d3",  # Marine Drive, Mumbai (Bengaluru)
    "ov_28cbd5d1-181c-4876-b4d8-c858938211fd",  # Smokey beach shesha lounge (Bengaluru)
    "ov_2a3ee31f-c8a3-4e0a-8f95-94a610916fe1",  # Purva Palm Beach apartments (Bengaluru)
    "ov_2eac27e7-4170-44bd-b170-dec4e359bd44",  # Kudle Beach, Gokarna mislocated in Bengaluru
    "ov_35489cc2-a5e0-4728-a974-a58f0c428d23",  # Jhu Beach Bombay (Bengaluru)
    "ov_38ff6263-472d-4544-89ad-9c28810693c4",  # Goa, Anjuna Beach (Bengaluru)
    "ov_3f84f476-dddb-4958-80e1-c679b7a64a76",  # Goa Baga Beach (Bengaluru)
    "ov_537b2dd1-51fd-4e3d-acc1-01d3b1a25568",  # Serenity Beach, Pondicherry (Bengaluru)
    "ov_581721bb-163f-487b-9fa3-3e65f1b3a1f4",  # Malpe Beach Udupi mislocated in Bengaluru
    "ov_6512181e-2efd-4070-8814-e415ee948858",  # Gokarna Om Beach mislocated in Bengaluru
    "ov_691da1db-83ad-4dbf-a098-8f5df57d77c0",  # Ullal Beach Mangalore mislocated in Bengaluru
    "ov_838f17e4-69b2-4845-9458-7f9748b2cd84",  # Goa Vegetor Beach (Bengaluru)
    "ov_89d8a968-e996-44ec-9985-86fb21053b94",  # BAADA BEACH Karnataka mislocated in Bengaluru
    "ov_9342cf32-9818-42e3-84fe-79852265661e",  # Rameshwaram Beach (Bengaluru)
    "ov_9b1cbbe6-c48c-41c5-aecc-aaebbb881606",  # Allepy Kerala (Bengaluru)
    "ov_a6df40cc-4be9-450a-858f-89dc1ede1397",  # Mannalamkunnu beach Kerala (Chamarajanagar)
    "ov_a8cb31de-d12c-4b11-9a91-efd86cf1759a",  # Generic "The Beach" (Bengaluru)
    "ov_a90bd958-7f40-4886-b171-b18ec89bac81",  # "Beach pleas" noise (Bengaluru)
    "ov_a9a1b8f7-0b30-497a-bf13-90175c11845e",  # Palolem Beach, South Goa (Bengaluru)
    "ov_b0ff6b6b-a980-4f8b-97ef-ae90e27037e6",  # Marina Beach, Chennai (Bengaluru)
    "ov_b1b35ca6-b985-406e-9345-4355622d629f",  # Anjuna Beach, Goa (Bengaluru)
    "ov_bc374005-b70f-46e7-b428-76f194eddc85",  # Mangalore Beach mislocated in Bengaluru
    "ov_c523123b-70a8-47b3-8cb5-9866f6a362fc",  # Marvanthe Beach mislocated in Bengaluru
    "ov_c546b2e8-ad18-44b4-a146-eed991e494d0",  # Mumbai - Juhu Beach (Bengaluru)
    "ov_ceb38c1f-c741-4f08-a555-786477285d2e",  # Marina Beach, Chennai (Bengaluru)
    "ov_d62ea844-f609-4d0d-8a23-4529ca9cc85d",  # Om Beach, Gokarna mislocated in Mysuru
    "ov_eca15124-5fb1-4499-a7ea-63af5a04f5ec",  # Muzappilangad Beach Kerala (Bengaluru)
    "ov_ee05c328-fe3e-4636-8854-104b3c4a8796",  # Marine Drive, Mumbai (Bengaluru)
    "ov_f0508d36-c5f3-498f-8297-bb1121a0a48b",  # Goa Beaches (Bengaluru)
    "ov_fc20d201-0390-4f5b-968e-eb6e6ff6a81c",  # Serenity Beach, Pondicherry (Bengaluru)
})

KARNATAKA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_bf386e90-dfc2-4b66-a34b-d5fd861bfba4",  # Stonehenge, United Kingdom (Bengaluru)
    "ov_017c5ae2-3a44-4305-bed4-eee00ced392e",  # Wayanad - Kerala Forest (Bengaluru)
    "ov_8fb6cf75-bcac-4af7-b132-b98005433b2a",  # Wayanad - Kerala Forest (Bengaluru)
    "ov_a22f03bf-8c2b-4ac0-a4c3-603b300e8345",  # Mudumalai Forest TN (Bengaluru)
    "ov_fc5ce427-b486-46ca-a808-bf864faa5552",  # Masinagudi, Ooty, TN (Bengaluru)
    "ov_3254e517-b25f-4ad7-ae08-b418eba2a474",  # Bhadra Tiger Reserve mislocated in Bengaluru
    "ov_f696156e-2fe2-45ba-ad05-be6b379a5eff",  # Bhadra Tiger Reserve mislocated in Bengaluru
    "ov_dd8eea12-76b7-4a80-9bcb-69669a14778f",  # Madhumalai Forest TN (Chamarajanagar)
    "ov_84d9ab99-cbcb-45ae-9c70-ba6809d5e2fc",  # Generic "Western Ghats, karnataka" (Bengaluru)
    "ov_ab713294-bb17-4b2f-8965-e802ec7574ea",  # Bannerghatta NP Office (gov office)
    "ov_51887b6a-a926-420b-a5ba-7c9409c7f832",  # Bandipur Forest mislocated in Mandya
    "ov_1cffe51d-c22f-49c1-b20e-c87dc7b56f85",  # Bandipur Tiger Reserve mislocated in Mysuru
})

KARNATAKA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q106416239": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Begur_Lake resolves to Begur town (Q6478987) with no coordinates; retained Wikidata lake item honestly.",
    },
    "wd_Q106416269": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Varthur_Lake resolves to Varthur neighborhood (Q7916202); retained lake item honestly with Overture ov_8d47a27d nearby (280 m).",
    },
    "wd_Q123439915": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_hemisphere_sign_error_overridden_by_multi_source_consensus",
        "details": "enwiki Kudremukh_National_Park stored lon=-75.2 (Western Hemisphere typo); Wikidata (13.25, 75.2) matches OSM (13.254315, 75.211774) within 1.36 km.",
    },
    "wd_Q16894365": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_waterfall_consensus",
        "details": "enwiki redirects to combined Shivanasamudra Falls (Q38397); Wikidata (12.293889, 77.168611) matches Overture ov_9c740b9d within 170 m and OSM watch tower within 250 m.",
    },
    "wd_Q20313278": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (14.744164, 75.896297) matches Overture ov_c5fc258c (Nilagunda Bhimeshvara Temple, Harapanahalli, Vijayanagara) within 50 m; enwiki (14.2833, 76.0833) is ~55 km south in Davanagere.",
    },
}

KARNATAKA_CONFLICT_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q19898480": {
        "fix_coords": (12.981874, 77.605112),
        "reason": "multi_source_exact_church_consensus",
        "details": "Updated rounded Bengaluru city-center Wikidata coord (12.9716, 77.5946) to OSM + Overture ov_fc161e91 (CSI St. Paul's Church, 12.981897, 77.60463, within 52 m).",
    },
}


def karnataka_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "gn_10850864",                              # Kuruva Island (river island)
        "ov_049ce0dd-5139-425b-abaf-0b14ea0a20be",  # Sanapur Lake beach (inland lake shore)
        "osm_n4434359809",                          # Padukere River Estuary
    ):
        return "lake_river", "river_island_estuary_or_lake_shore_not_coastal_beach"
    if rid in (
        "ov_2393e263-baf0-43a9-b9f3-eac98a2c66a7",  # Ragihalli State Forest
        "ov_39b84908-6332-4b15-8aac-07285c2ceb14",  # Berambadi State Forest
        "ov_534bae94-8ec5-4cd9-8b87-a4239b4cfe70",  # Muthodi Forest
        "ov_af4fe58b-70f0-4c33-94a0-971d3392eb56",  # Kali Tiger Reserve
        "ov_b67bdb5f-d1f4-453a-8ec3-abf34cb69d49",  # Daroji Sloth Bear Sanctuary
        "ov_eb782270-4638-43b3-9588-83c0b2a57c64",  # Orchidarium, Kali Tiger Reserve
    ):
        return "wildlife_sanctuary", "forest_sanctuary_or_reserve_not_national_park"
    if rid == "ov_a16384f8-aa56-4b3b-89dc-bb82b6384c56":
        return "garden_park", "zoological_park_not_national_park"
    if rid == "ov_fff6ea9f-94a9-4d90-841d-585db8ac2b64":
        return "accommodation", "river_resort_not_national_park"
    if rid in (
        "ov_0801547a-a539-44be-aa83-26bbd48edb34",  # Kurinjaala Betta
        "ov_59ab827e-1be1-441d-8e39-62a2e960fb0a",  # Kudremukh Peak
    ):
        return "mountain_trek", "mountain_peak_not_national_park"
    return None, None



# Tamil Nadu empirically confirmed Step 2 findings (Dec 2026 audit)
# Note: Puducherry & Karaikal UT enclave records (78) are dynamically detected via osm_puducherry_enclaves.json.
TAMIL_NADU_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1260363",      # Parassala, Thiruvananthapuram, Kerala
    "gn_7730221",      # Pondicherry Airport, Puducherry UT
    "gn_11678801",     # Usteri Tank, Puducherry UT
    "osm_r21656429",   # Periyar National Park, Kerala
    "osm_r7903591",    # Lower Sholayar Reservoir, Kerala
    "osm_r8124064",    # Bannerghatta National Park, Karnataka
    "osm_r8503675",    # Parambikulam Reservoir, Kerala
    "osm_r9329112",    # Cauvery WLS, Karnataka
    "osm_r9329557",    # Malai Mahadeshwara WLS, Karnataka
    "osm_w117698716",  # Bahour Lake, Puducherry UT
    "osm_w1177236426", # Puducherry Airport, Puducherry UT
    "osm_w156785634",  # Usteri Lake, Puducherry UT
    "osm_w159049291",  # Bandipur National Park, Karnataka
    "osm_w666719511",  # Mathikettan Shola National Park, Kerala
})

TAMIL_NADU_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_a0eba0a0-0690-41bd-89be-dce1f6600fbf",  # Juhu Beach (Mumbai, mislocated in Chennai)
    "ov_3771785d-a9d7-4894-8627-0cf1e6d715dc",  # Beach Road Junction (road junction)
    "ov_d44a275c-d3a8-476c-a82d-afb9df18d256",  # Cuddalore Beach Road (road)
    "ov_e50b818d-d4b7-4a77-a2a5-1e8a7be1c6cd",  # Mylapore beach road (road)
    "ov_c1a20111-2aef-4e88-a414-ad94f0f14ea9",  # Pondicherry Ocean Spary (Thiruvallur)
    "ov_34d63f74-e358-4902-9a68-1dc23e37457d",  # Aroville, Pondicherry town label
})

TAMIL_NADU_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_c54dc4f7-e7f5-4f4d-933f-55672ba6ec40",  # Bandipur Forest Reserve (KA, in Chennai)
    "ov_f90ba86a-d804-4318-bbe1-b7eab32d1570",  # Bannerghatta NP Bangalore (KA, in Coimbatore)
    "ov_c4f824af-e058-4988-8dfa-e6a77ede5bc8",  # Bandipur Tiger Reserve (KA, in Nilgiris)
    "ov_816a68d2-c820-4271-9604-6e72248a7047",  # Parambikulam Tiger Reserve (KL, in Coimbatore)
    "ov_7c54f6aa-8e69-43e9-9185-25c5088f413d",  # Gulf of Mannar mislocated inland in Sivagangai
    "ov_9b929e1a-c24e-47bf-b2a2-cd84b484153a",  # 36 Hairpin Bend (road)
    "ov_de883822-52dc-4342-95b4-47d30a56c36f",  # Bison Valley View (viewpoint)
    "ov_1906e99d-9d9e-4054-8fb5-dd7ae8fcbe70",  # Godumalai (hill/town)
})

TAMIL_NADU_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q15040922": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Cave_Temples_of_Mahabalipuram resolves to Q3522747 at identical coords (12.6167, 80.1917); retained honestly.",
    },
    "wd_Q24895645": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki resolves to different St. Anne's Church, Chennai (Q24942442) with no coords; retained honestly.",
    },
    "wd_Q24937257": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (12.615255, 79.758267) matches Overture ov_9b562307 (Uthiramerur Temple, Kanchipuram) within 830 m; enwiki (12.8803, 79.7125) is ~30 km north.",
    },
    "wd_Q2824397": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (8.626145, 77.868073),
        "details": "Wikidata (8.73, 77.7) was ~22 km NW in Tirunelveli; corrected to OSM osm_w353396285 (8.626145, 77.868073) matching Wikipedia Q2824397 (8.6279, 77.8732) in Thoothukudi.",
    },
    "wd_Q30307003": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Mizpah_church resolves to unrelated item Q16206044 with no coords; retained honestly.",
    },
    "wd_Q463735": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_linear_heritage_endpoint_variance",
        "details": "wikibase_item_match=True; Nilgiri Mountain Railway UNESCO line spans ~46 km between Mettupalayam and Ooty.",
    },
    "wd_Q6381064": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (11.240556, 79.731389),
        "details": "Wikidata (11.11, 79.43) was ~36 km west in Thanjavur; corrected to Wikipedia Q6381064 (11.240556, 79.731389) in Sirkazhi, Mayiladuthurai.",
    },
    "wd_Q6783268": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (11.038604, 79.521632),
        "details": "Wikidata (10.483333, 78.683333) was ~110 km SW in Pudukkottai; corrected to Wikipedia Q6783268 (11.038604, 79.521632) in Thiruvaduthurai, Mayiladuthurai.",
    },
    "wd_Q6933101": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Muhyuddin_Andavar_Mosque resolves to Q594142; retained honestly.",
    },
    "wd_Q7285614": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "enwiki redirects to parent Gingee Fort complex (Q3536493) matching within 1.1 km; Overture ov_314ff57d matches exactly.",
    },
    "wd_Q7902694": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (10.877161, 78.703141),
        "details": "Wikidata (10.49, 78.41) was ~54 km SW; corrected to Wikipedia Q7902694 (10.877161, 78.703141) matching Overture ov_6592bb02 (Arulmigu Uthamar Kovil, Tiruchirappalli) within 23 m.",
    },
}

TAMIL_NADU_CONFLICT_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q5116974": {
        "fix_coords": (13.038191, 80.262385),
        "reason": "multi_source_exact_church_consensus",
        "details": "Updated rounded Wikidata coord (13.033333, 80.25) to OSM + Overture ov_95b094f4 / ov_bbf7efc8 (Luz Church, Mylapore, Chennai, within 15 m).",
    },
    "wd_Q25551381": {
        "reason": "multi_source_consensus_kept_wikidata",
        "details": "Keeladi Wikidata (9.863073, 78.182093) matches Overture ov_ba5c14c2 (0.5 m) and OSM osm_n3720959173 (688 m).",
    },
}


def tamil_nadu_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_b7f4e165-c5c4-4dac-8547-8389bab93cbd",  # INDeco Resorts
        "ov_d379a355-4046-48e1-95eb-c981d45819b0",  # Tango Beach Resort
    ):
        return "accommodation", "resort_not_beach"
    if rid == "ov_d3897189-7f1f-4163-8f4d-bc6630b6ebce":
        return "lake_river", "lake_not_coastal_beach"
    if rid in (
        "osm_w1304815070",                          # Nagapattinam Harbour
        "ov_238961ef-edfc-48e6-b38b-80482533097a",  # Colachel Port
        "ov_ee83b5f1-ce18-438e-b5cf-55050e7dd209",  # Colachel Port
    ):
        return "transportation", "harbour_or_port_not_beach_or_mountain"
    if rid == "ov_ea73b7b9-7fd7-448d-b351-ee3d57e3fc7b":
        return "tourist_attraction", "sunset_viewpoint_not_beach"
    if rid == "wd_Q7426133":
        return "heritage_site", "geological_fossil_monument_not_national_park"
    if rid == "ov_ec2ed5b2-ebbf-4c3c-b2f4-291e481a9511":
        return "waterfall", "waterfall_not_national_park"
    if rid in (
        "ov_16184360-7aa0-425a-a280-ef37c8790c21",  # Nanmangalam Reserve Forest
        "ov_1f2f2583-b992-4e55-bee1-d898a21e4641",  # Nilgiri Biosphere Reserve
        "ov_68949169-6df4-4d92-8f7a-0c34f4100491",  # Chitrangudi Bird Sanctuary
        "ov_689a7100-7748-44a0-ba86-10c20324d6c9",  # Agasthyamala Biosphere Reserve
        "ov_7a846100-5dae-4641-a70a-a2a2cf8ebf46",  # Palani Hills WLS
        "ov_7ce71da0-9e98-4a71-a6c9-4026bbe01ba7",  # Karaivetti Bird Sanctuary
        "ov_ce1940b5-5dd8-4e07-be39-1a5c890c7e87",  # Valparai Forest Range
        "ov_db331ddb-9491-4273-b8c5-73e36eef0624",  # Palani Hills WLS
        "ov_e08ddf31-1079-4464-b5be-d6b6eb6e9d65",  # Kanjirankulam Bird Sanctuary
        "ov_e36cf95e-6a9f-4fff-b813-539e342f21b1",  # Tiruvidaimarudur Conservation Reserve
        "ov_ffd9482b-18a7-420c-accc-c9c801b1d2c0",  # Koonthankulam Bird Sanctuary
    ):
        return "wildlife_sanctuary", "bird_sanctuary_biosphere_or_reserve_not_national_park"
    return None, None



# Kerala empirically confirmed Step 2 findings (Dec 2026 audit)
# Note: Mahé (Puducherry UT enclave, rel/10088317) records are dynamically detected via osm_mahe_enclave.json.
KERALA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1264403",      # Mahē, Puducherry UT enclave
    "osm_w159049291",  # Bandipur National Park, Karnataka (14.55 km outside KL)
    "osm_w159049306",  # Mudumalai National Park, Tamil Nadu (12.93 km outside KL)
    "osm_r12154449",   # Nagarhole National Park, Karnataka (10.25 km outside KL)
    "osm_r21656433",   # Brahmagiri Wildlife Sanctuary, Karnataka (8.51 km outside KL)
    "osm_r17746133",   # Nellai WLS, Tamil Nadu (2.83 km outside KL)
    "ov_3674fad9-05ac-4235-917f-4d1f4967c679",  # Mukurthi National Park, Nilgiris, TN
})

KERALA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_340c6867-3dad-4eac-b5cf-f995b0a241c9",  # Kalangute Beach, Goa (mislocated in Kozhikode)
    "ov_59b28e87-99ea-4ff0-b750-55c8a4fbc166",  # Calangute Beach Goa (mislocated in Kozhikode)
    "ov_7a7cab0b-7158-4059-b9d9-e9953f071564",  # Alapuzha Beach (mislocated inland in Kottayam)
    "ov_ce411666-0591-4f7c-a1de-435ad766a6c9",  # Surah Handicrafts shop (not beach)
    "ov_f9966d0e-8a4f-4c9a-979c-397b022208f4",  # Beach Road - Chirayinkeezhu (road, not beach)
})

KERALA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_11866421-bf16-4b63-ba83-d978ffde080e",  # Padam Junction (road junction, not NP)
    "ov_1a203f8a-96b0-41c7-a0ea-0a0bdd53980e",  # Arumana Royal Palace road (road, not fort)
    # Generic OSM leisure=nature_reserve noise tags
    "osm_n8364937253",  # farm
    "osm_w799399275",   # ground
    "osm_w801660109",   # ground
    "osm_w801679150",   # Land
    "osm_w801679184",   # Ground
    "osm_w817305039",   # Trees
    "osm_w870827390",   # Ground
    "osm_w922423207",   # field
})

KERALA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q23808104": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (9.37413, 77.00182),
        "details": "Wikidata (9.55877, 76.57382) pointed to Puthuppally/Kottayam (~48 km NW); corrected to St. Thomas Ecumenical Church, Nilakkal, Pathanamthitta (Wikipedia Q23808104: 9.37413, 77.00182).",
    },
    "wd_Q27924367": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Kariavattom_Sastha_Temple had wikibase_item_match=False; retained Wikidata item honestly with no false Wikipedia claim.",
    },
    "wd_Q3783817": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Meenkunnu_Beach had wikibase_item_match=False (coord matched, Meenkunnu Beach Resort 450 m away); retained honestly.",
    },
    "wd_Q48725060": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki St George Orthodox Koonan Kurishu Old Syrian Church had wikibase_item_match=False and no coordinates; retained honestly in Mattancherry, Ernakulam.",
    },
    "wd_Q55633798": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_osm_exact_match",
        "details": "enwiki wikibase_item_match=False, but Wikidata (9.04010, 76.85450) matches OSM osm_w339708471 (St. Mary's Syrian Orthodox Church) within 10 m.",
    },
    "wd_Q55633833": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_osm_exact_match",
        "details": "enwiki wikibase_item_match=False, but Wikidata (9.85599, 76.39962) matches OSM osm_n6728763054 (St. Ignatius Orthodox Church, Kanjiramattom) within 250 m.",
    },
    "wd_Q6345066": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_consensus_osm_overture",
        "details": "enwiki wikibase_item_match=False, but Kadamattom Church matches OSM + Overture ov_506cbb9c within 30 m.",
    },
    "wd_Q6427203": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_overture_exact_match",
        "details": "enwiki wikibase_item_match=False, but Wikidata (9.97800, 76.47470) matches Overture ov_d48a9125 (St Peter's and St Paul's Orthodox Syrian Church, Kolenchery) within 10 m.",
    },
    "wd_Q7039882": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_consensus_osm_overture",
        "details": "enwiki wikibase_item_match=False, but Niranam Church matches OSM + Overture ov_27b59e82 nearby.",
    },
    "wd_Q7144690": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikidata_village_coord_fixed_from_wikipedia",
        "fix_coords": (9.62928, 76.83786),
        "details": "Pathampuzha is a high-range village in Poonjar Thekkekara, Kottayam (home to Aruvikkachal Waterfalls); corrected coords to Wikipedia Q7144690 (9.62928, 76.83786) and category to hill_station.",
    },
    "wd_Q85783632": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (9.74378, 76.47211) matches OSM osm_w802178645 (30 m) and Overture ov_796c66bf (140 m) in Kaduthuruthy, Kottayam; Wikipedia (9.4438, 76.2817) is erroneously offshore.",
    },
}


def kerala_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    # Pathampuzha village (home of Aruvikkachal Waterfalls)
    if rid == "wd_Q7144690":
        return "hill_station", "village_not_waterfall"
    # Misclassified national_park records in Kerala
    if rid in (
        "ov_869c6f76-206a-4cb1-9f42-99b3ba47895f",  # Muthunga Wildlife Reserve
        "ov_eed39f73-3389-4711-bf8d-81d682961fd2",  # New Amarambalam Reserved Forest
        "ov_12b8b6e9-bfe9-44a2-9201-7c7dfeba78b5",  # Nilambur Forest
        "ov_ec1f41a9-94ef-4c06-a189-978998b63217",  # Parambikulam Tiger Reserve
        "ov_f510c395-fdb1-436b-b7ff-be1cf01d6981",  # Peppara WLS (Russian label)
    ):
        return "wildlife_sanctuary", "wildlife_sanctuary_or_reserve_not_national_park"
    if rid == "ov_9e05cc0e-c2d3-49c9-9aac-3b74f8813c1c":
        return "accommodation", "forest_bungalow_not_national_park"
    if rid in (
        "ov_b30dffb9-b370-4163-be14-9f024673bc81",  # Periyar Ticket Office
        "ov_883fda72-f35b-48e5-a195-2032b1a01cb9",  # Thekkady town
        "ov_983df393-c633-4095-b818-aa7515637f9f",  # Attappady region
    ):
        return "tourist_attraction", "town_region_or_ticket_office_not_national_park"
    if rid == "ov_ed145340-ab22-4576-9c52-670ef0178f14":
        return "mountain_trek", "mountain_not_national_park"
    # Misclassified beaches in Kerala
    if rid in (
        "ov_06760017-1924-4d87-b8fc-2f35f0c8b11e",  # Haven Alleppey Beach Resort
        "ov_0b30a183-5487-4c7d-8a79-3f56802586e3",  # Chembirika - God's Own Village
        "ov_106658f2-c5ab-4853-be48-906d013e36e2",  # Seaeasta beach house
        "ov_1da57db1-ca60-4c54-ad94-54978d914d4b",  # India, Raja Beach Hotel
        "ov_7015ddac-501e-4477-903a-029dbd8d8ade",  # Marari Arapakal Beach Villa
        "ov_9e971cce-96bd-4f24-8b7d-eb0724ea53e8",  # Club Mahindra Resort - Cherai
        "ov_b6a9cfb2-176d-4ee7-b79e-eb0f81a7a8cd",  # Kattoor BEACH HOUSE
        "ov_ef6ba077-bd49-48be-8fc0-311c7cf02a2c",  # Marari Beach House
    ):
        return "accommodation", "resort_hotel_or_villa_not_beach"
    if rid in (
        "ov_1090e22d-1702-4967-99c8-c8ef331f1bda",  # Tanur Fishing Harbour
        "ov_27890a41-c1aa-40c3-bb98-450edfe496c7",  # Thottapalli Harbour
        "ov_284a14cc-b73e-4c73-ae66-0291c3830cb1",  # Poothotta Boat Jetty
        "ov_d484ee59-b356-47e7-a4cd-8f5179faf97a",  # Thottapalli Harbour
        "ov_e06ec362-3888-405d-8ed5-e50d7d0de91b",  # Chethy Harbour
        "ov_ee56ff8f-5330-4f98-8b19-3f72111d9264",  # Azheekal Beach - Kayamkulam Harbour
    ):
        return "transportation", "harbour_or_boat_jetty_not_beach"
    if rid in (
        "ov_3afe96aa-2e10-46af-8f7c-fd17c59762d0",  # Beer and Wine Parlour - Club Mahindra
        "ov_24548336-bbeb-424c-a8d1-d6333896c46d",  # Muzhappilangad Beach Cafe (Palakkad)
    ):
        return "food_culture", "cafe_or_bar_not_beach"
    if rid in (
        "ov_207a88c5-2f56-4603-9c27-18501f6d8f54",  # Thazhathangadi Riverside
        "osm_n7489587728",                          # backwaters
        "osm_w553204873",                           # Chulliar reservoir
    ):
        return "lake_river", "backwater_reservoir_or_riverside_not_coastal_beach"
    return None, None



# Goa empirically confirmed Step 2 findings (Dec 2026 audit; 3 districts incl. Kushavati)
GOA_OUT_OF_STATE_IDS: frozenset[str] = frozenset()

GOA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_442036e7-bac1-4dc1-b5af-2e6d5d5b6f88",  # Inkfinite Tattoo Studio In Palolem Goa
    "ov_b5b91543-370a-44e6-ac36-3850d98e1342",  # Inkfinite Tattoo Studio & Body Piercing
    "ov_a9bd2ae1-be58-457b-a165-b1124bccbb5e",  # Agonda Beach Road
    "ov_178c09fb-c819-4057-a470-a4728e60351d",  # By the Bridge
    "ov_3907a141-7f6f-4388-82df-cfbbb48eeed5",  # GoA Live
    "ov_cf54bd5f-ea8b-4feb-a0c3-e9719cdc5253",  # GoA - गोवा (generic state tag)
    "ov_2790f991-00c8-4c0a-9022-df60991618ab",  # Generic "North Goa" in South Goa
    "ov_f2118c1a-4524-4be2-9ba5-1d81951e9cc7",  # Generic "North Goa" in South Goa
    "ov_b44d444b-d01f-43b7-a763-9767a368b580",  # Generic "North Goa"
    "ov_bdb3447a-f926-42ee-87e6-11467e0af203",  # Generic "South Goa"
    "ov_10c68904-3b10-48d8-8c3c-c12c24a6c13a",  # Generic "Goa Beach!!"
    "ov_a69cd05c-1cfa-4c4f-a59a-c8f700cf038d",  # Generic "Goa Beach"
    # Confirmed wrong-district beaches (North Goa beaches pinned inside South Goa or vice versa)
    "ov_03692a7d-d949-4558-9de1-92732b18448b",  # Candolim Beach in South Goa
    "ov_14f723a7-5684-4efd-a039-a624dc351b08",  # Calagnaut Beach in South Goa
    "ov_38b45abf-4169-46e7-a00b-9f475491146d",  # Baga Beach in South Goa
    "ov_791d15f2-0445-460d-9dc2-1aed93462ebc",  # Baga Beach in South Goa
    "ov_a8197f6e-6c12-450c-a776-8fb90142f525",  # Calangute Beach in South Goa
    "ov_b381dd98-8fe9-4312-81ff-942898c73e41",  # Goa Baga Beach Service Apt in South Goa
    "ov_f5182fba-3109-4d70-afbe-f6146cfd2b98",  # Calangute, Baga beaches in South Goa
    "ov_0c91ed4a-d15d-4499-9eb2-3bf7e7bc2f7c",  # Cola Beach South Goa in North Goa
    "ov_6caa835b-d8bf-45f7-b6ea-17ee53a59cb7",  # Majorda Beach in North Goa
    "ov_b481be5c-0d56-4d4c-aeb5-3647807183b8",  # Colva beach in North Goa
    "ov_cedb7e96-0952-471c-afa2-45562c3514e7",  # kolvA beach in North Goa
    "ov_d8f21062-3003-48f9-b867-d79cec3267eb",  # Cola Beach South Goa in North Goa
    "ov_abf1ee23-db23-4e9c-8e55-ad520f078336",  # Mandrem Beach pinned in Panaji
})

GOA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q24887652": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_osm_corroborated",
        "details": "enwiki wikibase_item_match=False (coord matched); Bambolim Beach is already corroborated with OpenStreetMap in North Goa.",
    },
    "wd_Q25346136": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_osm_overture_corroborated",
        "details": "enwiki wikibase_item_match=False (coord matched); Mandrem Beach is already corroborated with OpenStreetMap and Overture in North Goa.",
    },
    "wd_Q7489022": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (15.395832, 73.967768),
        "details": "Wikidata Q7489022 pointed to a local Shantadurga temple in Verem/Sangolda (15.50772, 73.80312, North Goa); corrected to Wikipedia Q7489022 Shri Shantadurga Temple, Kavlem, Ponda (15.395832, 73.967768, South Goa).",
    },
}

GOA_CONFLICT_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q7489022": {
        "fix_coords": (15.395832, 73.967768),
        "reason": "kavlem_ponda_temple_coord_fix",
        "details": "Resolved Wikidata/OSM mismatch by correcting Q7489022 to canonical Shri Shantadurga Temple, Kavlem, Ponda, South Goa (15.395832, 73.967768).",
    },
}

_GOA_BEACH_SHACK_TOKENS = (
    "shack", "beach bar", "surfbar", "eat bar", "beach club", "bar and restaurant",
    "brittos", "special bhel", "barbeque", "bar & grill",
)
_GOA_BEACH_STAY_TOKENS = (
    "resort", "hotel", "villa", "guest house", "guesthouse", "beach house",
    "oyo ", "fabhotel", "fabescape", "treebo", "service apt", "jewel palace",
    "goan heritage", "private beach",
)


def goa_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    # Six OSM wayside shrines misclassified under fort (root cause fixed in osm_collector.py)
    if rid in (
        "osm_n12177771408",  # Dattatteya
        "osm_n12353325069",  # Sti Rashtroli Prasanna
        "osm_n12397694455",  # Shivling
        "osm_n12415400004",  # Sri Devi Shantadurga Prasanna
        "osm_n12654892196",  # Ganesh Murthy
        "osm_n13243341657",  # Our Lady Of Velankanni
    ):
        return "religious", "wayside_shrine_not_fort"
    # Misclassified Overture beach shacks/bars/clubs & hotels/resorts/villas
    if rec.get("category") == "beach" and rid.startswith("ov_"):
        nl = f" {(rec.get('name') or '').lower()} "
        if any(t in nl for t in _GOA_BEACH_SHACK_TOKENS):
            return "food_culture", "beach_shack_bar_or_club_not_beach"
        if any(t in nl for t in _GOA_BEACH_STAY_TOKENS):
            return "accommodation", "hotel_resort_or_villa_not_beach"
    return None, None



# Punjab empirically confirmed Step 2 findings (Dec 2026 audit; 23 districts incl. Malerkotla)
PUNJAB_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "osm_w677724717",  # Sukhna Lake WLS (Chandigarh UT)
})

PUNJAB_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_09d993bf-b5c8-46ab-ae73-968cc3f24a29",  # Allepy Beach (Kerala)
    "ov_5bad0249-3192-4c6f-89c6-d24cf56ddc89",  # Besant Nagar Beach, Chennai (TN)
    "ov_7d241dac-ff66-4b08-add4-5d521a7f5f69",  # Delhi Fashion Beach (shop)
    "ov_f7183b01-bd8a-4491-b4e1-ddc2b2f84241",  # Candolim Beech Goa (Goa)
})

PUNJAB_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_8c2ed7a1-8565-4fdb-af46-99ef1779ef52",  # Palm Meadows (not a national park)
    "ov_8e5fa975-810e-4414-b850-3929239a2f39",  # Adarsh Colony (colony, not fort)
})

PUNJAB_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q21941977": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (30.643611, 76.724167),
        "details": "Wikidata Q21941977 pointed to Patiala (30.3835, 76.4320, ~40 km SW); corrected to Manauli Fort in SAS Nagar (Mohali) per Wikipedia Q21941977 (30.643611, 76.724167).",
    },
    "wd_Q5619963": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_consensus_osm_overture",
        "details": "enwiki wikibase_item_match=False (coord matched); Gurdwara Jyoti Sarup matches OSM osm_w230575984 (320 m) and Overture ov_e5a1770f (300 m) in Fatehgarh Sahib.",
    },
    "wd_Q5620472": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Gurdwara_Baba_Gurditta had wikibase_item_match=False and no coordinates; retained honestly in Chandpur Rurki, Rupnagar.",
    },
    "wd_Q77210080": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_consensus_osm_overture",
        "details": "enwiki wikibase_item_match=False (coord matched); Gurdwara Jand Sahib matches OSM osm_n7007844128 (50 m) and Overture ov_c94e70ba (80 m) in Faridkot.",
    },
}


def punjab_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_2e5fc4c8-4437-45b9-b6d8-76cc242df37e":
        return "religious", "temple_misclassified_as_beach"
    if rid in (
        "osm_n12560767035",  # Taj Resort Palace
        "osm_n13288959580",  # Rc Resort
        "osm_w1085574787",   # Revel Space Resort
        "osm_w1359247685",   # Maharaja Garden Resort Sahnewali
    ):
        return "accommodation", "resort_not_fort"
    return None, None



# Haryana empirically confirmed Step 2 findings (Dec 2026 audit; 23 districts incl. Hansi)
HARYANA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_10246103",     # The Lalit Chandigarh (Chandigarh UT)
    "osm_w669089790",  # Bir Gurdialpura WLS (Patiala, Punjab)
    "osm_w666725799",  # Simbalbara National Park (Sirmaur, Himachal Pradesh)
})

HARYANA_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_1ee19a96-1e5b-45c5-87e5-46722a651147",  # Puravankara Purva Palm Beach Bangalore
    "ov_20679069-af89-4e50-9d20-b013961988c2",  # Green beach (landlocked)
    "ov_58d3449d-fc70-4ec6-8649-c43cfb8cf4f8",  # India beach (landlocked)
    "ov_dcd2a811-fd46-4eb4-a1ab-99e8b093f0cf",  # Marina Beach Cheenai (TN)
})

HARYANA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_1b3209ca-2df3-4e2b-be06-66c5d3f8fee2",  # Jim Corbett (Uttarakhand)
    "ov_cf01fa59-0b4a-4e35-8382-9d77c4c7067f",  # Jim Corbett (Uttarakhand)
    "ov_9eb9a481-d701-4db7-b516-6ecc8a86b79d",  # Corbett Tiger Reserve (Uttarakhand)
    "ov_ff23be63-1d33-4806-8e24-0607af934209",  # Koroyanitu National Heritage Park (Fiji!)
    "ov_6f461859-a957-4060-a95b-ffe078e18073",  # ROYAL Tourism (agency, not NP)
})

HARYANA_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q4694243": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (29.331667, 75.625278),
        "details": "Wikidata Q4694243 pointed to Jind (29.55444, 75.99972, ~45 km NE); corrected to Agroha Dham, Hisar per Wikipedia Q4694243 (29.331667, 75.625278).",
    },
}

HARYANA_CONFLICT_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q4901824": {
        "reason": "expected_large_archaeological_site_centroid_variance",
        "details": "Bhirrana Indus Valley site spans ~1.6 km between Wikidata mound coord (29.554167, 75.565278) and OSM (29.554887, 75.547991) in Fatehabad.",
    },
}


def haryana_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "ov_2f99332a-4512-4cbd-b0d2-07371c55a113":
        return "accommodation", "camp_not_national_park"
    if rid == "ov_b3b16ff5-2cb3-4268-a1ff-5fbb396808ca":
        return "tourist_attraction", "adventure_park_not_national_park"
    return None, None



# Himachal Pradesh empirically confirmed Step 2 findings (Dec 2026 audit; 12 districts)
HIMACHAL_PRADESH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_10168520",       # Lāidhāng (Yamunanagar, Haryana)
    "gn_10687619",       # Katla Khad (Pathankot, Punjab)
    "gn_10687965",       # Chakki Khad (Pathankot, Punjab)
    "gn_10744810",       # Phāsa Dhār (Dehradun, Uttarakhand)
    "gn_1261921",        # Nāngal Dam (Rupnagar, Punjab)
    "gn_1268381",        # Kālka (Panchkula, Haryana)
    "osm_r8777786",      # Govind Pashu Vihar National Park (Uttarkashi, Uttarakhand)
    "osm_r9300145",      # Kalesar WLS (Yamunanagar, Haryana)
    "osm_r9424123",      # Govind Pashu Vihar WLS (Uttarkashi, Uttarakhand)
    "osm_w229644003",    # Jhaiju Bamak (Uttarkashi, Uttarakhand)
    "osm_w385247307",    # Ichari Dam (Dehradun, Uttarakhand border dam)
    "osm_w630753101",    # Jamdar Bamak Glacier (Uttarkashi, Uttarakhand)
    "osm_w630753104",    # Devkir Glacier (Uttarkashi, Uttarakhand)
    "osm_w666664869",    # Kalesar National Park (Yamunanagar, Haryana)
    "osm_w669107628",    # Nangal WLS (Rupnagar, Punjab)
    "osm_r8886666",      # Ranjit Sagar Reservoir (Punjab/J&K, 7.1 km outside Chamba)
    "osm_n2119835883",   # 拉尔玛 (Tibet/China, outside Kinnaur)
    "osm_n9973408024",   # 古木朗山口 གོམ་ལམ་ལ Kolam La (Tibet/China border pass)
})

HIMACHAL_PRADESH_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset()

HIMACHAL_PRADESH_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_f4d1d0c3-a46e-43e8-acca-fb466a79c0dc",  # Turkish duplicate: Büyük Himalaya Milli Parkı
    "ov_2699ee29-b390-4e64-8c7b-fc830c4fcde8",  # Genie in a bottle (cafe/lounge mislabeled nature_reserve)
})

HIMACHAL_PRADESH_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q14229383": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (31.966923, 77.880699),
        "details": "Wikidata (31.574167, 77.588889) placed Pin Valley NP inside Kullu (~55 km SW); corrected to OSM polygon centroid (31.966923, 77.880699) matching Wikipedia Q14229383 (32.0, 77.88) and Overture (31.9995, 77.88245) in Lahaul and Spiti.",
    },
    "wd_Q1544213": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_by_multi_source_consensus",
        "fix_coords": (31.733333, 77.55),
        "details": "Wikidata (31.804288, 77.951021) placed Great Himalayan NP inside Lahaul and Spiti (~39 km east); corrected to UNESCO/Wikipedia/Overture ov_020866db consensus (31.733333, 77.55) in Banjar sub-division, Kullu.",
    },
    "wd_Q1949346": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (32.556111, 76.125) matches Overture Chamba Hill Station (80 m) in Chamba town; enwiki summary (32.148244, 76.418566) is ~53 km SE in Kangra.",
    },
    "wd_Q31708713": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Khirganga National Park covers ~710 km2 in Kullu; Wikidata matches OSM Khirganga (180 m).",
    },
    "wd_Q7130688": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Pandoh_Lake returned wikibase_item_match=False; retained Wikidata (31.670833, 77.066111) near OSM Pandoh Dam (130 m) honestly.",
    },
}

HIMACHAL_PRADESH_ELEVATION_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q25302995": {
        "elevation_m": 2850.0,
        "reason": "triund_ridge_elevation_corrected_from_mcleodganj",
        "details": "Corrected Triund elevation from 2082.0 m (McLeod Ganj town) to 2850.0 m (~9,350 ft) per Wikipedia/topographic reference.",
    },
}


def himachal_pradesh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "gn_10686963":
        return "lake_river", "beas_river_island_t_isl_not_coastal_beach"
    if rid in (
        "ov_317e1a1a-8e95-4229-ae0b-91d7703634bf",  # Eco Park Nurpur
        "ov_37f965a8-887a-4660-ade0-2ee10bf3863c",  # Eco Park Nurpur
        "ov_907e3f5e-53f0-4781-b3ae-b0c538a67920",  # Himalayan Nature Park (Kufri zoo/park)
        "ov_3b5557e5-a4c9-44ce-9e5b-3eb41641cee4",  # Mohan National Heritage Park (Solan)
    ):
        return "garden_park", "nature_or_eco_park_not_national_park"
    if rid == "ov_b323a50c-650d-4eca-b787-2c0f3ae8499c":
        return "wildlife_sanctuary", "kugti_is_wildlife_sanctuary_not_national_park"
    if rid in (
        "ov_3a985169-b8e8-45fb-a09b-cff7b87b00b4",  # Great Himalayan Ecotourism
        "ov_99480fab-68c4-4303-9b2e-2583be75ad4f",  # GHNP Trekking, Birding and Wildlife
        "ov_cca35ed2-5a84-4c31-9c0e-0a13b4c38c40",  # GHNP Treks & Expeditions
        "ov_0d4c5328-6013-4be4-b1d2-832a01e5e747",  # GHNP Tours & Explorations
    ):
        return "tourist_attraction", "tour_or_trek_operator_not_national_park"
    if rid in (
        "ov_8dd1df49-5208-40f2-a419-009e0155f834",  # Gushaini
        "ov_a598a654-9dc9-4309-9880-316faf65249e",  # Gushaini
        "ov_16cc5571-25e3-4754-a629-9fae5526a8cb",  # Shangarh- Sainj Valley
        "ov_8d14e1e5-d149-412f-8b82-5b1c805232c3",  # Shangharh
    ):
        return "hill_station", "village_or_meadow_not_national_park"
    if rid == "ov_105c5676-9e95-4ca9-b7ce-adb581c86ad4":
        return "mountain_trek", "valley_not_national_park"
    return None, None



# Uttarakhand empirically confirmed Step 2 findings (Dec 2026 audit; 13 districts)
UTTARAKHAND_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    # International (Nepal & Tibet/China border)
    "osm_w1124671305",   # Api Nampa Conservation Area (Nepal)
    "osm_n13159674048",  # 觉萨拉 (Tibet/China border)
    "osm_n13159697395",  # 支青山口 (Tibet/China border)
    "osm_n2119834815",   # 塔加拉 (Tibet/China border)
    # Himachal Pradesh (polygon-proven)
    "gn_10167478", "gn_10167699", "gn_10168252", "gn_10168284", "gn_10168465",
    "gn_10168922", "gn_10168982", "gn_10169418", "gn_10322306", "gn_10741804",
    "gn_10741856", "gn_10743047", "gn_10743054", "gn_10744733", "gn_10744809",
    "gn_10744811", "gn_10744814", "gn_10744816", "gn_1271173",
    "osm_w132610134",    # Dakpathar Barrage (Sirmaur, HP)
    "osm_w279115914",    # Baspa Bamak glacier (Kinnaur, HP)
    "osm_w510730094",    # Bridge HIDL (Sirmaur, HP; noise ridge tag)
    "osm_w630753097",    # Bunga Bamak (Kinnaur, HP)
    "osm_w668022081",    # Sangla Valley (Rakchham Chitkul) WLS (Kinnaur, HP)
    "osm_w668060359",    # Talra WLS (Shimla, HP)
    # Uttar Pradesh (polygon-proven)
    "gn_10168505",       # Timli Pass (Saharanpur, UP)
    "gn_10573330",       # Chorkhāla Nāla (Bijnor, UP)
    "gn_10573338",       # Koti Rao (Bijnor, UP)
    "gn_10749347",       # Teli Sot (Bijnor, UP)
    "gn_10805653",       # Nihāl Nadi (Rampur, UP)
    "gn_10827026",       # Kichha Dhora Cut (Bareilly, UP)
    "gn_10827305",       # Sukhi River (Bareilly, UP)
    "gn_1441249",        # Semal Sot (Saharanpur, UP)
    "gn_1441251",        # Kheri Rao (Saharanpur, UP)
    "osm_w668611261",    # Hastinapur WLS (Meerut, UP)
})

UTTARAKHAND_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_cccfd715-f8e6-4bac-a58d-c439f1ac6a78",  # Dumas Beach,surat (Gujarat, mislocated in Dehradun)
})

UTTARAKHAND_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_4f273ffb-b0bf-4308-9021-20e5fceacfbf",  # JIM Corbett NP Travel With Khaas (mislocated in Dehradun)
    "ov_1241e714-db06-48e9-8155-6b150eae9538",  # Valley of Flowers (mislocated in Pauri Garhwal)
    "ov_982f1e70-b1ab-4bcf-8bff-fe4c3c9e78c6",  # Zim Corporate National Park (noise/typo)
    "ov_cba2147c-4253-48ee-b7b2-95bbddbaae6d",  # Unofficial: Jim Corbett National Park
    "ov_7c7724e1-80f1-4a0f-9e75-ffe48630a423",  # officialrajajitigerreserve (social handle noise)
    # Foreign-language duplicates of major UK destinations
    "ov_370e2dab-9ce2-49b2-8882-ea5a632f0981",  # 代沃普勒亞格 (Chinese dup of Devprayag)
    "ov_5e0de2ee-5df5-43fa-9e36-4a3ce5ef8b6b",  # 拜龙卡蒂 (Chinese dup of Bhaironghati)
    "ov_834b0665-ee2a-4a0a-b428-0f740fc65ac0",  # 哈立德瓦尔 (Chinese dup of Haridwar)
    "ov_a9282919-4a93-4ccf-a826-008844eabac2",  # ガンジス川 (Japanese dup of Ganges River)
})

UTTARAKHAND_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q2281202": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Gangotri NP covers ~1,553-2,390 km2 in Uttarkashi; Wikidata matches OSM polygon centroid (1.6 km).",
    },
    "wd_Q4854459": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_coord_error_overridden_by_multi_source_consensus",
        "details": "Wikidata (30.999167, 78.541667) matches GeoNames gn_1277381 and OSM Bandarpunch I (6316 m) within 1.19 km; enwiki (31.0078, 78.9258) is ~36.6 km east near Gangotri.",
    },
    "wd_Q5104884": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_chopta_meadow_consensus",
        "fix_coords": (30.4855, 79.1983),
        "details": "Wikidata (30.346191, 79.048506) was ~21 km SW of Chopta meadow and enwiki (29.95, 79.0833) was ~60 km south; corrected to Chopta (Tungnath base, Rudraprayag) consensus (30.4855, 79.1983) matching Overture Chopta camping & Chandrashila ridge.",
    },
    "wd_Q691557": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Gangotri Glacier extends ~30 km in Uttarkashi.",
    },
    "wd_Q5619969": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_osm_overture_consensus",
        "details": "enwiki wikibase_item_match=False, but Wikidata (28.947937, 79.810688) matches OSM osm_n6355286547 (30 m) and 3 Overture POIs (30-90 m) in Udham Singh Nagar.",
    },
    "wd_Q1964543": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "multi_source_geonames_exact_peak_match",
        "details": "enwiki wikibase_item_match=False, but Wikidata (30.349444, 79.716111, 6309 m) matches GeoNames gn_10329115 Nanda Ghungti (6309 m) within 240 m.",
    },
    **{
        qid: {
            "new_status": "GEOGRAPHICALLY_VALIDATED",
            "resolution": "wikipedia_wikibase_item_mismatch_or_missing_coords",
            "details": "enwiki check returned wikibase_item_match=False or no coordinates; retained Wikidata Himalayan peak/glacier honestly without invalid Wikipedia claim.",
        }
        for qid in (
            "wd_Q101245580", "wd_Q112160608", "wd_Q7336045", "wd_Q97312351",
            "wd_Q97323672", "wd_Q97394241", "wd_Q97446757", "wd_Q97461196",
            "wd_Q97463476", "wd_Q97479069", "wd_Q97503158", "wd_Q97574250",
            "wd_Q97579596",
        )
    },
}

UTTARAKHAND_ELEVATION_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q27962436": {
        "elevation_m": 3800.0,
        "reason": "wikidata_feet_stored_as_meters_unit_error",
        "details": "Kedarkantha Wikidata P2044 stored 12500.0 (feet) as meters; corrected to 3800.0 m matching OSM osm_n5519427878 (3800.0 m), GeoNames gn_1266573 (3762.0 m), and Wikipedia ('12,500 ft (3,800 m)').",
    },
    "wd_Q7426366": {
        "elevation_m": None,
        "reason": "glacier_assigned_summit_peak_elevation",
        "details": "Satopanth Glacier had 7000.0 m (Satopanth Peak is 7,075 m, not the glacier itself); cleared to None pending verified snout/range elevation.",
    },
    "osm_n7012272745": {
        "elevation_m": None,
        "reason": "bogus_osm_elevation_tag_in_dehradun",
        "details": "MINISTRY OF CLUB cafe in Dehradun (~640 m) had bogus OSM ele=2.0 m tag; cleared to None.",
    },
}


def uttarakhand_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    # Inland Ganga river sandbar beaches in Rishikesh (not coastal beaches)
    if rid in (
        "ov_0f5c85ac-7da7-4352-8394-e14b0b62d471",  # Rishikesh Paradise Beach
        "ov_388d8ddb-c340-438b-b67b-26f7acc4fe94",  # Ganga Beach
        "ov_440a6365-ee28-461f-ba22-7d456a7c7495",  # Ram Jhula Beach
        "ov_6fce281e-8fd3-4736-9fee-b6d18512fa30",  # Goa Beach, Rishikesh
        "ov_9d39d86b-cbfe-42ed-9a2c-23f7577a7dcd",  # ASA Beach
        "ov_e20eac54-58e9-40a2-a75a-83f21ea54bc6",  # Nim Beach
        "ov_ef87d0f0-749c-4005-a810-46654ce9689d",  # Marine Beach Rishikesh
        "osm_w378809230",                           # Neem Beach
    ):
        return "lake_river", "inland_ganga_river_beach_not_coastal_beach"
    if rid == "ov_f05af4fa-da06-4a6e-b681-e262cfe0aa31":
        return "tourist_attraction", "rafting_camping_tour_listing_not_beach"
    # Misclassified national_park entries
    if rid in (
        "ov_c33aeb16-4e2d-4d06-b523-a20256242b5b",  # Ahaana Resort
        "ov_f4b89738-2795-4181-955d-83b227cf37f7",  # Chilla, Raja Ji NP Vee Resort
        "ov_834b1909-2039-487c-8321-8d04b8139858",  # Junglee Resort Rajaji NP
        "ov_4801d071-ab54-4eab-8573-a392a824650a",  # The Rangers Lodge
        "ov_73ab6ad7-4047-418b-b22d-474d8d1955b9",  # The Rangers Lodge
        "ov_b7ec2270-8a8d-473d-b97b-5a88874e398d",  # The Rangers Lodge
    ):
        return "accommodation", "resort_or_lodge_not_national_park"
    if rid in (
        "ov_2b2b5840-75d4-402a-9cd2-1c970225ae80",  # Binsar Wildlife Sanctuary
        "ov_02dca068-94ee-4f71-8c52-bd869eecf597",  # Chilla Tiger Reserve
        "ov_995f4a45-a18d-4ce0-bcd5-9b977b458b27",  # Kalagarh Tiger Reserve
        "ov_021aadff-6346-4ca3-9669-db5b111e0294",  # Naina Devi Himalayan Bird Conservation Reserve
        "ov_6732004a-5643-4a9e-bc27-2a50d6313820",  # Nanda Devi Biosphere Reserve
        "ov_61a0f425-c491-43db-9e57-cb099e9487bb",  # Pawalgarh Conservation Reserve
        "ov_4695490c-55e0-4658-9da2-a15b4ab31b91",  # Sitabani Wildlife Sanctuary
        "ov_3e73e762-d77d-478e-a029-09886097b1ed",  # Corbett Tiger Reserve
        "ov_ee70a391-c62c-49d6-b637-cdc0ad40f2d6",  # Corbett Tiger Reserve
        "ov_f5faec52-86ae-4246-bfac-1d86c6713872",  # Corbett Tiger Reserve
        "ov_f6b63187-e770-4a78-83bc-2e736c542eb3",  # Corbett Tiger Reserve
        "ov_2b3459aa-308a-45e0-be5f-4ffb24a693a0",  # Jim Corbett Tiger Reserve
        "ov_2ba27523-6943-4188-9973-c3a8d6dfde71",  # Jim Corbett Tiger Reserve
        "ov_96fb2d20-3129-4354-a059-130e3a19af0d",  # Jim Corbett Tiger Reserve, Uttaranchal
        "ov_94d6c101-2fb3-4b0a-ae0f-a67cd832ecfa",  # Rajaji TIGER Reserve
        "ov_27280cf9-433d-40b6-ba4b-cd7299e5a785",  # Rajaji Tiger Reserve
        "ov_b31f6744-7275-466f-ad47-9f99046f13fd",  # Rajaji Tiger Reserve
    ):
        return "wildlife_sanctuary", "sanctuary_biosphere_or_tiger_reserve_not_national_park"
    if rid == "ov_0c49bbed-c29a-468e-9889-d72f3a0e5f3b":
        return "waterfall", "vasudhara_falls_not_national_park"
    if rid == "ov_3af5375f-76a8-47ba-9165-b06fbe890ba0":
        return "hill_station", "lata_village_not_national_park"
    if rid in (
        "ov_989c379f-00c7-47b2-841d-3271133356ab",  # Corbett Elephant Safari
        "ov_bb7812b6-24d2-4d84-8723-79b4ef06af55",  # Corbett Elephant Safari
        "ov_0de6fb5d-bbf6-4c7c-942b-33fa258c92eb",  # Dhikala Jeep Safari
        "ov_e7ac84c9-d433-4ce3-b8e1-1a24297a35b6",  # Corbett Reservation
        "ov_d2f613db-13ce-4db6-b556-7201bba9b42e",  # Jungle Safari In Corbett
        "ov_fa9a9b3a-00b1-43d6-b695-59abe6a67b64",  # Nanda Devi Interpretative Trek
        "ov_ccff12d1-240d-43b7-acf7-9c812737ebbb",  # Nanda Devi NP Trek
        "ov_927ee3af-82e5-4cec-8d6d-30bb28709f83",  # Valley of Flower Trek
        "ov_c13b8ac8-b066-44f1-a2f0-5091492af71a",  # Dhangarhi Entry Gate
        "ov_0c958415-9edb-4474-b29e-ed571e24bb21",  # Jim Corbett - Tusker Trail
    ):
        return "tourist_attraction", "safari_trek_gate_or_office_not_national_park"
    return None, None


# Assam empirically confirmed Step 2 findings (Dec 2026 audit; 35 districts incl. Sribhumi, Bajali, Tamulpur)
ASSAM_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    # Confirmed unmapped neighbor/border pins outside Assam OSM polygons
    "wd_Q24906737",   # Tamresari Temple (ruined site near Sadiya, 5.18 km outside Tinsukia in Arunachal Pradesh)
    "wd_Q5221578",    # Daphla Hills (Arunachal Pradesh, 38.55 km outside Lakhimpur)
    "oa_429839",      # Deomali Heliport (Tirap, Arunachal Pradesh)
    "gn_1258503",     # Rangapahar (Dimapur, Nagaland)
    "gn_1263702",     # Manipur Road / Dimapur Railway Station (Nagaland)
    "gn_8431462",     # Rengte (Kolasib, Mizoram)
    "osm_r8756010",   # Intangki National Park (Peren, Nagaland)
    "osm_w1022171164", # Itanagar Holongi / Donyi Polo Airport (Papum Pare, Arunachal Pradesh)
    "osm_w110528885", # Narpuh Reserved Forest (East Jaintia Hills, Meghalaya)
    "osm_w666514702", # Narpuh WLS (East Jaintia Hills, Meghalaya)
    "osm_w1561957813", # Singphan WLS (Mon, Nagaland)
    "osm_w668132126", # D'Ering Memorial (Lali) WLS (East Siang, Arunachal Pradesh)
    "osm_w677462582", # Pakhui Tiger Reserve (Pakke-Kessang, Arunachal Pradesh)
    "osm_w681474779", # Jiri-Makru WLS (Tamenglong/Jiribam, Manipur)
    # Mislocated out-of-state Overture POIs inside Assam polygons
    "ov_ebfb2ac8-8f8b-445b-a41f-fad41e66648a", # Kazinag National Park (Jammu & Kashmir, mislocated in Nagaon)
    "ov_4b36c639-c065-4512-9408-791dd697611a", # Singchung Bugun Village Community Reserve (West Kameng, Arunachal)
    "ov_51ad416a-0e86-428e-875c-d3f1dce848d3", # Tipi, Arunachal Pradesh (mislocated in Golaghat)
    "ov_5a29722f-61cd-425d-acaa-0b14880a38ab", # Malinithan, Arunachal Pradesh (West Siang, Arunachal)
    "ov_72a9451c-2027-4052-b7a0-68739f795f38", # Kolaptukar, Arunachal Pradesh (mislocated in Dhemaji)
    "ov_d54f2241-6e48-47dd-855d-dbc6e9bc9f40", # Parshuram Kund Arunachal (Lohit, Arunachal)
    "ov_f281e297-8cba-452d-91dd-9c5c74f4ab96", # Mayudia Arunachal Pradesh (mislocated in Sivasagar)
    "ov_9daf0888-4cc6-4b32-b17d-239b69506eb1", # Shamator, Saramati Peak, Nagaland (mislocated in Guwahati)
    "ov_d714b336-6eea-476b-8906-b8b4f9b9f063", # Rajkumari Sanatombi Devi Vidyalaya, Jiribam, Manipur
})

# Shared interstate hydroelectric dams just outside simplified OSM edge (<= 0.8 km)
ASSAM_BORDER_DAMS: dict[str, tuple[str, str, str]] = {
    "osm_w1316999792": ("Dima Hasao", "Hills and Barak Valley Division", "interstate_border_dam_as_ml_0.75km"),
    "osm_w1385974827": ("Dhemaji", "Upper Assam Division", "interstate_border_dam_as_ar_0.33km"),
}

ASSAM_BEACH_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_47f6e6e3-21c8-4ff8-af7b-01f24113997f",  # Rajmitapantai (rural village in Goalpara, not beach)
    "ov_7c298df0-5145-4388-ba09-4013db6f2cf9",  # Elephanta Beach, Havelock Andamans (mislocated in Sonitpur)
    "ov_e600efb9-087d-4490-a42d-9220bc94072c",  # Nari, Arunachal Pradesh (mislocated in Dhemaji)
})

ASSAM_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    # National park noise / gov office / severely mislocated duplicates
    "ov_0e5e0818-2ba3-46b6-983f-cb1d7286fe89",  # "I am Dehing Patkai" (social slogan noise)
    "ov_cb92316e-c1c8-4ed3-8fbf-45e137e97591",  # Director Kaziranga National Park Office (gov office)
    "ov_3754aa1e-61c5-49c5-bde0-32087a0d33dc",  # Kaziranga NP pinned ~65 km SW in central Nagaon
    "ov_396e5078-28d3-4e03-9600-ed6e04fd33c6",  # Kaziranga NP mislocated in Jorhat
    "ov_759c6005-e101-4a6b-97ec-8f2c6383e3e7",  # Orang NP mislocated ~120 km NW in Baksa
    "gn_6942340",                               # Manas NP mislocated ~90 km east in Darrang
    "ov_1756b962-635d-4e9b-a055-fa777e6713a2",  # Pobitora WLS mislocated in Kamrup Metropolitan
    "ov_a092b07e-13e0-4eb0-85be-5bb690edd0a4",  # Pobitora WLS mislocated in Kamrup Metropolitan
    # Vandalism / noise in cave, fort, wildlife_sanctuary
    "osm_n13382957530",                         # "oegabouga" (OSM cave vandalism)
    "osm_n13516940927",                         # "champa" (noise tagged historic.castle)
    "osm_n6950309385",                          # "4 Corps" (military HQ tagged historic.castle)
    "ov_33bd11b3-7e5b-4cb6-b135-86d34a2073a0",  # Generic Assamese phrase in nature_reserve
    "ov_44327495-995a-46aa-9e07-224a398f079e",  # "Village nuture" noise
    "ov_7c39b4ab-e85a-42c8-bae5-7f6455cbf2e4",  # "Satya's Vlog" noise
    "ov_f90f82ba-4d40-4d19-9c52-6f4d0d6842cb",  # "Beauty in grace" noise
    "ov_a0083c67-8ffb-4ece-ba85-eec3a46eed1d",  # "JAHERALl" noise
    # Foreign-script duplicates of Assam towns
    "ov_85a59c8e-869a-4f6b-866c-6819598e1646",  # 马里亚尼 (Chinese dup of Mariani)
    "ov_886f229d-02ab-4c1f-a2ea-41e955dbc66e",  # 马里亚尼 (Chinese dup of Mariani)
    "ov_938fb84b-3305-427d-8a20-304f45b83f58",  # シヴァサーガル (Japanese dup of Sivasagar)
    "ov_a66d3a16-dfbd-42da-9cde-2961635c995f",  # 马里加奥恩 (Chinese dup of Morigaon)
    # Non-heritage road / chowk / apartment noise
    "ov_02e84354-f6e8-45e9-aec1-492236fd85fb",  # Gandhi Chowk
    "ov_07fdeef6-9473-4c53-90af-c0c0ebfb7ade",  # Dholai, Aizawl Road
    "ov_5bcf2956-c27a-434d-9561-ac3b4922617d",  # Station Road Karimganj
    "ov_6130f02d-83d5-4956-8975-7a4436772b2e",  # Bk Kakoti Road
    "ov_64fb4543-2748-45ef-9314-cf51823ae2a3",  # NH37 Road,Jorhat
    "ov_695831ee-e5c4-435b-a88b-ea52de06f57d",  # Dholai, Aizawl Road
    "ov_ac99b117-a86c-4ad0-80d3-c1839415fd59",  # Amolapatty, NBP Road
    "ov_b699dcf6-b40c-4a50-a6b1-1e31c4ee283d",  # VIP Rani Gate Chowk
    "ov_ccfc2fb7-5a1b-40e0-aa62-7917174366b9",  # Sagar Apartment
    "ov_cf51ccae-74eb-4d59-a61a-175ab5a7e754",  # Beaufort Apartment
    "ov_f840e930-44fd-4466-a5e4-3893937f16f5",  # Kadamtal Chowk
    "ov_f9c43a0f-cc9e-44ec-b7dc-6e30fb1c5c0d",  # Durgabari Feeder Road
    "osm_n12595672537",                         # "manipur islamic family" (personal/noise)
})

ASSAM_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q18109000": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikidata_coord_error_fixed_from_wikipedia",
        "fix_coords": (26.8802, 93.7193),
        "details": "Wikidata (26.8498, 92.5678) placed Pahukata Namghar ~114 km west in Sonitpur; corrected to Wikipedia Q18109000 (26.8802, 93.7193) in Uttar-Pahukata, Kalabari/Gohpur belt (Biswanath district).",
    },
    "wd_Q19742960": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Barail Range covers ~80,000 ha across Nagaland, Manipur, Assam, and Meghalaya.",
    },
}

# Remove mislabeled Sanskrit/Hindi strings wrongly stored in Marathi `name_mr` field
ASSAM_MULTILINGUAL_FIXES: dict[str, dict[str, str | None]] = {
    "gn_1256287": {"name_mr": "शिलचर"},          # Was Sanskrit शिलचर-नगरम्
    "gn_1272648": {"name_mr": "दिब्रुगड"},         # Was Sanskrit डिब्रुगर-नगरम्
    "oa_26501": {"name_mr": None},                 # Was Hindi अंतर्राष्ट्रीय विमानक्षेत्र
    "oa_26507": {"name_mr": None},                 # Was Hindi विमानक्षेत्र
    "oa_26512": {"name_mr": None},                 # Was Hindi डिब्रूगढ़ एअरपोर्ट
    "gn_7731476": {"name_mr": None},               # Was Hindi विमानक्षेत्र
}


def assam_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    # Inland Brahmaputra river islands & ghats (not coastal beaches)
    if rid in (
        "gn_1264230",                              # Majuli Island (T.ISL)
        "gn_1482867",                              # Peacock / Umananda Island (T.ISL)
        "ov_4ed1c820-0c45-4b3c-b83a-a8c13bf58129", # Damsan Riverside Bangalmura
        "ov_5822eff8-d8c7-4efc-904c-e934e5ea2318", # Brahmaputra Ghat, Sualkuchi
    ):
        return "lake_river", "river_island_bank_or_ghat_not_coastal_beach"
    if rid == "ov_7cbf4a30-a4c8-4d7b-8175-7921cd449f4f":
        return "accommodation", "river_camp_not_coastal_beach"
    # Misclassified national_park records
    if rid in (
        "ov_12fd72a4-0f92-4d8a-a02f-f92b7f2b1472", # Manas ECO Villa
        "ov_c8f6e864-4f04-48de-ac76-26e0f3b632a9", # Dhanshree Resort, Kohora
    ):
        return "accommodation", "resort_or_villa_not_national_park"
    if rid == "ov_2bc2fd41-2d6e-40d1-aa75-0d4b3788357f":
        return "garden_park", "orchid_and_biodiversity_park_not_national_park"
    if rid in (
        "ov_790cd927-1a1c-4e2e-be2f-ff03277e63e3", # WTI CWRC
        "ov_9a6c4988-877a-4045-bc8b-1380b8b73526", # Hoollongapar Gibbon Sanctuary
        "ov_ec93c95e-4efe-4e24-bd92-7530e4610c31", # Sonai Rupai Wildlife Sanctuary
        "ov_8641a0d2-8344-4a0e-b630-a8afeb766eaf", # Kakaijana Reserved Forest
    ):
        return "wildlife_sanctuary", "sanctuary_reserve_or_rehab_center_not_national_park"
    # Rivers, beels, ponds, ghats misclassified as wildlife_sanctuary
    if rid in (
        "ov_07ac688b-55ba-4995-a048-2c80220f3500", # Singla River
        "ov_154c6976-0fe4-4a8a-a322-81c0e5b85711", # RK Road Pond
        "ov_16dd9dea-2cc4-42f5-83da-71411e56abbf", # Bhoreli River
        "ov_18c2d7a0-1736-4827-9f7a-49cf233188bc", # Dhaleswari River
        "ov_36db19b8-a6fa-42a0-9c9b-a26fbcb27ce0", # Sambhu Sagar
        "ov_39d3e00c-0a89-46f1-b7ec-ca78bf298e48", # Tamranga Beel
        "ov_53a4c3e9-cdc1-44bc-b700-4d4491ff2bd3", # Puthimari River
        "ov_7dcfc57f-38de-4104-bd41-0bf361b34c15", # Ghorajan River
        "ov_80643a92-e29c-4b64-93c5-87ed329d6426", # Chakala Ghat
        "ov_88786068-fe0f-4711-92b4-5849fbff68a5", # Green Neemati Ghat
        "ov_92be380b-4420-4836-9c9a-867a86aab4ba", # Chandubi lake
        "ov_c98b8634-e8bc-4ff6-8fd1-c0f7c48df165", # Jia Bharali River Bank
        "ov_d73f274a-dbcc-40f6-95b2-77690cb90db5", # Jor Pukhuri
        "ov_e6d2f809-894a-4550-a149-286c95b80e98", # Maguri Motapung Beel
        "ov_fdda5ba3-cbc0-44f8-bf94-3042a7548a4f", # Digari River
    ):
        return "lake_river", "river_lake_beel_pond_or_ghat_not_wildlife_sanctuary"
    if rid == "ov_022df7a0-f3ba-408f-b24a-28fd2a2e58fc":
        return "tourist_attraction", "island_destination_not_wildlife_sanctuary"
    if rid == "ov_624a7ebd-ae26-48d1-b563-a98f31d688f0":
        return "mountain_trek", "hills_not_wildlife_sanctuary"
    if rid == "ov_9bf41e74-1d83-4843-acd0-6c8610b90cfc":
        return "garden_park", "eco_tourism_park_not_wildlife_sanctuary"
    if rid in ("ov_51c2d039-3a9e-4cbd-a8a9-7dca0703c343", "ov_5ae57e03-18a2-4a6f-bfdf-22e48617272b", "ov_849777f4-a978-4989-bce1-0c99197b68a4", "ov_6490f0bc-fa10-480f-832c-f55eb2a1c6d2"):
        return "tourist_attraction", "tour_or_safari_point_not_wildlife_sanctuary"
    return None, None


# Meghalaya empirically confirmed Step 2 findings (Dec 2026 audit; 12 official districts)
MEGHALAYA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "wd_Q26780621",   # Sherpai (25.1458, 92.7275) falls in Dima Hasao, Assam (5.10 km outside ML)
    "gn_1263678",     # Mankachar (South Salmara-Mankachar, Assam)
    "osm_r9274052",   # Kopili Reservoir (already present in Assam Dima Hasao)
    "osm_r9300496",   # Barail WLS (Cachar, Assam; 8.01 km outside ML)
    "osm_w366312379", # Takerghat Mine Lake (Sunamganj, Bangladesh)
    "osm_w524422196", # Lakma Chora (Sunamganj, Bangladesh)
    "ov_7b9c17d3-11d7-491d-bd4e-f3c4077f546f", # Royal Manas National Park, Bhutan (mislocated in Ri-Bhoi)
    "ov_ac498d81-e2b2-4005-8f9f-1244e31350f7", # Manas National Park (Assam, mislocated in West Khasi Hills)
    "ov_5c7c3b54-8e51-44c4-a136-fe5d687460ff", # Sukchar, Assam, India (mislocated in West Garo Hills)
    "ov_67bea223-d891-4c76-9ccd-f80157b94438", # Fattapara, Assam, India (mislocated in West Garo Hills)
})

MEGHALAYA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    # Foreign-script duplicates of Jaintia / West Khasi Hills
    "ov_2e458b39-f615-4bdd-bb53-07eefa164340", # 詹塔山縣 (Chinese dup)
    "ov_6880e4a4-38dd-4cbd-aa09-1ba90ff44ab8", # Горы Джайнтия (Russian dup)
    "ov_afd7787c-da31-4d62-a75b-d2a1f6277b6e", # غرب تلال خاسي (Arabic dup)
    # Non-travel office / street / noise
    "ov_c2a25490-0c54-4380-a679-512f86b48120", # East & West Garo Hills Wildlife Division (gov office)
    "ov_f0694f77-23a4-4d12-b1f7-17db59b95b67", # Jail Road (street)
    "ov_290a5824-c692-4994-bb3f-01293cd36059", # Jaill (noise)
})

MEGHALAYA_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q5242368": {
        "fix_coords": (25.185634, 92.021572),
        "reason": "dawki_exact_osm_town_coord_inside_meghalaya",
        "details": "Wikidata/Wikipedia rounded coord (25.183333, 92.016667) fell 0.83 km south across the Bangladesh border; updated to OSM Dawki town node/830103865 (25.185634, 92.021572) inside West Jaintia Hills, Meghalaya.",
    },
    "wd_Q3174875": {
        "fix_coords": (25.475391, 90.37552),
        "reason": "nokrek_np_osm_polygon_centroid_fix",
        "details": "Wikidata/Wikipedia coord (25.533333, 90.116667) placed Nokrek NP in South West Garo Hills (~26 km west); updated to OSM polygon centroid (25.475391, 90.37552) matching Garo Hills core area.",
    },
    "wd_Q2979712": {
        "fix_coords": (25.275264, 90.807326),
        "reason": "balpakram_np_osm_polygon_centroid_fix",
        "details": "Wikidata coord (25.5, 90.75) was ~25 km north of Balpakram plateau; updated to OSM polygon centroid (25.275264, 90.807326) in South Garo Hills.",
    },
    "wd_Q6794437": {
        "fix_coords": (25.201951, 91.915515),
        "reason": "mawlynnong_exact_osm_village_consensus",
        "details": "Updated rounded Wikidata coord (25.199722, 91.931667) to exact OSM hamlet node/3178190161 (25.201951, 91.915515) in East Khasi Hills.",
    },
}


def meghalaya_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "osm_w1267088172":
        return "cave", "garden_of_caves_not_national_park"
    if rid in ("ov_a517ea10-7f05-4c26-ad99-b19b9b80f58e", "ov_51cc3d38-8dc6-4c88-939c-0817c2206e97"):
        return "waterfall", "waterfall_not_wildlife_sanctuary"
    if rid == "ov_946c6763-48c8-4d53-99c7-086755c894b9":
        return "tourist_attraction", "living_root_bridge_not_transportation"
    if rid == "ov_a8347f58-12e2-4e27-990c-9c93e8a44898":
        return "wildlife_sanctuary", "mawphlang_sacred_grove_not_transportation"
    if rid in (
        "ov_35e87d53-e486-46b3-a92c-717492f6e94e", # Myntang River
        "ov_391393e7-b986-4543-a8d9-560540c0f782", # Wah Khrisynnia
        "ov_3af33d41-7502-435b-9072-fd04c0f3596f", # Rengdim Nadi
        "ov_44a02463-b40e-4a94-9fb3-adc4ea1a6b62", # Dipar River
        "ov_4abae9df-cb4c-47fd-9c2e-2819918222e9", # Umiam Lake
        "ov_71e35481-889e-4f9b-a9a8-e079e440e490", # Wah Shella
        "ov_75e2e662-e0a4-4eec-8dfe-042949f0c153", # Ganol River
        "ov_874ec8ff-a5c3-48e1-a048-2ec30457e7c6", # Simsang
        "ov_9618c7e9-2802-4e5a-96c1-e509cd9ddd8e", # Wah Langrin
        "ov_985d1e7b-161a-4c5c-acc1-f346813277d7", # Chibak
        "ov_a2e3b407-9702-4bd1-b84b-bc593373227c", # Moheshkhola Nadi
        "ov_a3f7b08c-98b7-4638-b6d1-de36b36a68e0", # Bandra River
        "ov_b052a580-a537-424f-8eaa-c5942e8e9d09", # Bangshi
        "ov_b9516503-055e-4e16-93a6-e6e816959cf8", # Chichra
        "ov_bc732eac-41b8-4514-a61e-60a65ce8feb5", # Dilni River
        "ov_c79c9d36-809a-41ad-b466-4e09a7bff534", # Darong River
        "ov_d0aeb757-07ab-43e2-b175-d92105c8a948", # Rongrong
        "ov_d56c2165-3669-4791-94ee-e6c20525782f", # Umiam
        "ov_e46330e5-0519-430f-aecd-95bbf27901c4", # Sanda River
        "ov_e863091e-78c0-4b25-8f8c-d75beae30aea", # Dudhnai
        "ov_e95c4472-15e3-4b10-aa0e-3f7de06384cc", # Um Rilang
        "ov_f9b8cdd3-3f2d-4885-a8b8-28e7b3588d9a", # Lukha River
    ):
        return "lake_river", "river_or_lake_not_wildlife_sanctuary"
    if rid == "ov_6073d586-179b-4fa8-8659-cc9f1bf87753":
        return "mountain_trek", "valley_not_wildlife_sanctuary"
    if rid in ("ov_1e5b50bb-e34d-4140-b579-157c86662951", "ov_030d64e4-b1c2-481a-a41a-7699e5e514ca", "ov_86d0ba9c-93ea-4381-b2ed-0899d829daa3"):
        return "tourist_attraction", "viewpoint_or_locality_not_wildlife_sanctuary"
    return None, None


# Manipur empirically confirmed Step 2 findings (Dec 2026 audit; 16 official districts)
MANIPUR_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "gn_1259784",  # Phek (Nagaland)
    "gn_1269214",  # Japvo / Mount Japfu (Kohima, Nagaland)
})

MANIPUR_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_e0cf0ed9-47fe-42a5-a190-b1fa2923f349",  # Duplicate Sirohi NP with copied Wikidata typo coords (24.2308, 94.2308) in Tengnoupal
    "ov_38aba2a5-4869-45ff-ad96-9dc864ad290a",  # Hatta Cemetery mislabeled as nature_reserve
})

MANIPUR_NEEDS_REVIEW: dict[str, dict[str, Any]] = {
    "wd_Q16254715": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_wikibase_item_mismatch",
        "details": "enwiki Bihu_Loukon returned wikibase_item_match=False and no coordinates; retained Imphal West archaeological earthwork honestly.",
    },
}

MANIPUR_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q3364480": {
        "fix_coords": (25.099527, 94.459408),
        "reason": "shirui_np_wikidata_lat_lon_typo_fixed_from_osm",
        "details": "Wikidata/Wikipedia carried identical lat/lon typo (24.230833, 94.230833) placing Shirui NP ~98 km south in Tengnoupal; corrected to OSM polygon centroid osm_w678447674 (25.099527, 94.459408) in Ukhrul district.",
    },
}


def manipur_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid == "wd_Q114232374":
        return "garden_park", "heritage_park_not_wildlife_sanctuary"
    if rid in (
        "ov_03aceac7-0c79-46e2-8273-701dc3995cae", # Sadu Chiru Waterfalls
        "ov_07ef593b-a0e4-4c2c-b78d-07440c322062", # Ngaloi Water Fall
        "ov_3c1c7809-2f55-4bdb-be6f-7c850d480aa4", # Khoupum Water Falls
        "ov_675a4daa-d552-454d-b788-f94d96737d3b", # PK Water Falls
        "ov_b75fa09b-320a-4ca0-83bf-ae0c91b8c2e3", # Ereng Waterfall
    ):
        return "waterfall", "waterfall_not_wildlife_sanctuary"
    if rid in (
        "ov_09b6c458-130e-4451-879a-a8811686c217", # Khuga Dam Right Side Canal
        "ov_1bf0597f-e3ca-42b2-8eae-61fc7bdc6cf2", # Irang River
        "ov_21d7fa81-58c5-433c-940e-765f74b2b032", # Barak River
        "ov_380629c9-5575-4aa3-a088-a69e0d985470", # Thangmeiband Pond
        "ov_5a8b32b2-fbce-4329-b5f8-56dfffa4d4c3", # Barak River
        "ov_94917e77-7ced-4fdf-92e1-be1373145d11", # Khuyathong Pukhri
        "ov_b9e768a2-4ef9-4bba-954b-7b3335dffbaa", # Imphal River
        "ov_c8163941-d843-409c-94e7-d8a289185f35", # Lalambung Pukhri
        "ov_d8ca26b1-aedd-42ae-874e-fa0dff453b92", # Chakpi River
        "ov_e4f8a164-dbe2-4ce3-8502-26bc559203db", # Leimatak River
        "ov_ebb69cab-0855-431d-a5e1-390aa697d706", # 1st MR Pond
        "ov_f84495a4-6f94-4013-90f7-ee197c90a3ae", # Chingangbam Lekai Pond
        "ov_179b1ddd-5177-498a-9a74-d695220e1c59", # Urup Litan Makhong
        "ov_6c27b840-bb79-4665-8bd0-c3e834471e11", # Lokchao
    ):
        return "lake_river", "river_pond_pukhri_or_canal_not_wildlife_sanctuary"
    if rid in ("ov_b37e222e-8ac3-4a55-bc7c-2d2be969b382", "osm_n5315126312"):
        return "tourist_attraction", "village_or_park_entrance_not_wildlife_sanctuary"
    if rid == "osm_w1352483484":
        return "heritage_site", "headman_residence_not_fort"
    return None, None


# Mizoram empirically confirmed Step 2 findings (Dec 2026 audit; 11 official districts)
MIZORAM_OUT_OF_STATE_IDS: frozenset[str] = frozenset()

MIZORAM_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_3e0458cd-6c06-4440-92c3-599a1e5fe682", # Phawngpui Blue Mountain NP mislocated in Aizawl (real park in Lawngtlai)
    "ov_45eb30b7-506d-4bec-a858-4a3a74f82041", # Khawnglung WLS mislocated in Aizawl (real sanctuary in Hnahthial)
    "ov_9178a4ce-7211-4f88-90b3-53e0876f8934", # 艾扎沃尔 (Chinese duplicate of Aizawl)
    "wd_Q60760448",                            # Duplicate Wikidata item for Tuirihiau Falls (keep canonical wd_Q43278325)
    "osm_w1427277349",                         # Generic "pond" noise
})

MIZORAM_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q3457187": {
        "fix_coords": (23.562938, 92.365781),
        "reason": "dampa_tiger_reserve_osm_centroid_inside_mizoram",
        "details": "Wikidata coord (23.416667, 92.333333) fell west across the Bangladesh border; updated to OSM polygon centroid (23.562938, 92.365781) inside Mamit district, Mizoram.",
    },
}


def mizoram_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "wd_Q141960525",                            # Dilpui, Thenzawl (lake)
        "ov_08c8c6df-852a-42c9-b679-f44dde55ac3c",  # Tuisa river
        "ov_0fbd18fd-a70d-4d93-8da6-c1cc57d1526f",  # Chite Lui river
        "ov_3369b202-245a-4a08-8043-2ebf0531a543",  # Tuirial river
        "ov_6e15eec2-7ba0-43ee-ac72-c74bf3a923f9",  # Tlawng River
        "ov_d09f6da0-40a5-4b17-95fc-c7df46cdafd8",  # Koladyne River
        "ov_da6df421-3022-4b3e-a028-e6a7d15fa0f1",  # Darzo Lui river
    ):
        return "lake_river", "river_or_lake_not_wildlife_sanctuary"
    if rid == "ov_fdb6ef5a-4d52-43cd-b3a4-cbd3fb10be3c":
        return "religious", "forest_monastery_not_wildlife_sanctuary"
    if rid == "ov_9b1dc541-2564-4625-8c13-34ac56835f56":
        return "tourist_attraction", "locality_not_wildlife_sanctuary"
    return None, None


# Nagaland empirically confirmed Step 2 findings (Dec 2026 audit; 17 official districts incl. Meluri)
NAGALAND_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "osm_w681474779",                            # Jiri-Makru WLS (Manipur, outside Nagaland)
    "ov_a353198a-97c4-4bad-8e32-67389c923285",   # Lungvuko Waterfall, Karbi Anglong, Assam
    "ov_957bbc2e-bdfc-40b2-89b0-e8ad693622c4",   # Assam Downtown University (Guwahati spam pin in Dimapur)
})

NAGALAND_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_652eb863-47bc-43ad-8e32-4482b2fa29f5",   # Dzukou Valley mislocated duplicate in Kohima city center
    "ov_21b7d0af-464f-406e-854e-4b316af29055",   # High School Junction (traffic junction mislabeled monument)
    "ov_678884ba-ed5e-49ae-b5ea-a7173434cfe3",   # PWD Shopping Complex mislabeled accommodation
    "osm_w871552612",                            # Mezoma Women Society (local office, not attraction)
    "ov_041aca07-75a4-4a8f-a024-42abf9a15288",   # Namsai mislabeled wildlife_sanctuary in Mon
    "ov_81670aaa-7ac2-4a1c-bac3-3970cb75d04f",   # Yampha locality mislabeled wildlife_sanctuary
    "ov_b6aa516d-57fe-4b53-a105-61e3e47d3bf5",   # Mangpo locality mislabeled wildlife_sanctuary
})

NAGALAND_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q107410293": {
        "fix_coords": (25.676389, 94.109167),
        "reason": "kohima_jain_temple_bad_wikidata_coord_fixed_from_wikipedia",
        "details": "Wikidata carried erroneous coordinate (25.4035, 94.0633) ~30 km south in Manipur; updated to Wikipedia REST verified coordinate (25.676389, 94.109167) inside Kohima district, Nagaland.",
    },
    "wd_Q21076407": {
        "fix_coords": (26.232322, 94.26094),
        "reason": "doyang_river_moved_to_wokha_dam_reservoir",
        "details": "Wikidata coordinate (26.2653, 93.5712) fell outside Nagaland in Assam; updated to OSM Doyang HEP Dam / reservoir centroid (26.232322, 94.26094) inside Wokha district, Nagaland.",
    },
}

NAGALAND_BORDER_OVERRIDES: dict[str, tuple[str, str]] = {
    "wd_Q8536271": ("Kiphire", "Eastern Nagaland"),  # Mount Saramati (India-Myanmar border peak; Thanamir, Kiphire)
}

NAGALAND_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q107410293": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "coordinate_corrected_from_wikipedia_rest",
        "details": "wikibase_item_match=True; replaced erroneous Wikidata coord (25.4035, 94.0633) with verified Wikipedia REST coord (25.676389, 94.109167) in Kohima.",
    },
}


def nagaland_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_18179bee-0c1b-4573-868a-c8312d12d489",  # Pudum Pokhari Pond
        "ov_223f6b0e-6637-4d49-a399-1937dbbdddeb",  # Tsumang Lake
        "ov_74701b2f-fd29-433d-b213-a4f541d2a9bb",  # Tizu River
        "ov_8a035d7e-dd5c-45c0-bdca-c189aff23a69",  # Dikhu River
        "ov_8bcd0727-8208-4491-95ef-526b5627aaa0",  # Diyung River
        "ov_b816089c-48e7-45b3-9b73-dce26f8c8a70",  # Zungki River
        "ov_c8bdfe92-d3fb-4441-8943-c4e5293a2c9b",  # Tsurang River
    ):
        return "lake_river", "river_lake_or_pond_not_wildlife_sanctuary"
    if rid == "ov_8a64c56e-6a16-4d2f-bcb4-610b9ba01ea8":
        return "mountain_trek", "hill_not_wildlife_sanctuary"
    if rid == "ov_babb0f56-6870-4157-887c-9843e621f889":
        return "tourist_attraction", "protection_camp_not_national_park"
    if rid == "ov_da696f38-fbc9-4940-89ae-4e1261f5346c":
        return "wildlife_sanctuary", "community_tragopan_sanctuary_not_national_park"
    return None, None


# Tripura empirically confirmed Step 2 findings (Dec 2026 audit; 8 official districts)
TRIPURA_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "ov_5b99c88d-b04b-40cd-8802-bddb09236429",   # Chattbir Zoo, Zirakpur, Punjab (spam pin in Sepahijala)
    "ov_92e7e550-4fac-4563-b494-b9d1149a2b52",   # Nupilal Memorial Complex (Imphal, Manipur spam pin in West Tripura)
})

TRIPURA_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_6a644971-db87-4042-a0f7-fce0158f7eb3",   # Baramura Eco Park mislocated duplicate in Agartala (real in Khowai)
    "ov_af2f9009-a5dd-4bbd-bf60-2e09b1e497bd",   # Sepahijala WLS mislocated duplicate in Agartala
    "ov_465cbc59-befa-468c-8c9e-4130ef48b445",   # Trishna National Park mislocated duplicate in West Tripura
    "ov_9f0f9c41-5cf2-4899-9f7d-1b93a3fb5ce8",   # Trishna National Park mislocated duplicate in West Tripura
    "ov_c6e4bd6e-3d90-4e2a-acea-5241833098cf",   # Neermahal Palace mislocated duplicate in West Tripura
    "ov_dc1da15d-3599-41c6-b513-588fa4325405",   # The Clouded Leopard NP duplicate of wd_Q5135742
    "ov_b88cb0c8-02c7-4404-a21f-6dc5a6d3c353",   # Unakoti Hills duplicate at Dharmanagar town center
    "ov_d1c3ebb9-8c82-4bd4-b53a-92e1b3effe4f",   # Old Police Quarter Complex (not heritage)
    "ov_f4828a2a-554c-4b09-9379-a2c87cdd8628",   # GPRA Complex Gandhigram (govt quarters, not heritage)
    "ov_e139ccf3-eb53-4409-ae87-1059e45ac06e",   # Khakchang Residential Complex (not accommodation)
    "ov_0fc4d29b-2949-474f-95ff-dd3a1c67b437",   # School Chowmuhani (road intersection, not accommodation)
    "ov_0f928249-9cc4-42a5-93b1-05a1481ffb64",   # Gongrai locality mislabeled wildlife_sanctuary
    "ov_6cafda58-64f7-41e7-8113-c3981e1ca7a6",   # Mumuri locality mislabeled wildlife_sanctuary
    "ov_6df78ddc-a5e6-4cb6-8ed0-a90ed676da81",   # Dhuma Chhere locality mislabeled wildlife_sanctuary
})

TRIPURA_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q5618257": {
        "fix_coords": (23.602, 91.807626),
        "reason": "gumti_wls_copy_paste_sepahijala_coord_fixed_from_osm",
        "details": "Wikidata/Wikipedia copy-pasted Sepahijala WLS coordinates (23.664444, 91.311667) ~51 km west; updated to OSM Gumti WLS polygon centroid (23.602, 91.807626) inside Dhalai district.",
    },
    "wd_Q7844042": {
        "fix_coords": (23.264685, 91.367047),
        "reason": "trishna_wls_misplaced_in_sepahijala_fixed_from_osm",
        "details": "Wikidata/Wikipedia placed Trishna WLS at (23.421667, 91.313056) in Sepahijala ~18 km north; updated to OSM polygon centroid (23.264685, 91.367047) inside South Tripura district.",
    },
    "wd_Q17069744": {
        "fix_coords": (23.2, 91.6),
        "reason": "pilak_bad_wikidata_coord_fixed_from_wikipedia",
        "details": "Wikidata placed Pilak archaeological site at (23.766667, 91.3) in West Tripura ~70 km north; updated to Wikipedia REST verified coordinate (23.2, 91.6) in Santirbazar, South Tripura district.",
    },
}

TRIPURA_BORDER_OVERRIDES: dict[str, tuple[str, str]] = {
    "wd_Q7882256": ("Unakoti", "Tripura"),     # Unakoti rock-cut site (~400m east of simplified OSM/ADM2 line)
    "osm_w751027340": ("Unakoti", "Tripura"),  # Unakoti Main Rock Cut
    "ov_0529c6af-cdf2-40f1-b836-7ba819a025fd": ("Unakoti", "Tripura"),
    "ov_9b29dc12-48fa-4ef7-8cc2-69f87d631f26": ("Unakoti", "Tripura"),
}

TRIPURA_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q17069744": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "coordinate_corrected_from_wikipedia_rest",
        "details": "wikibase_item_match=True; replaced erroneous West Tripura coord (23.766667, 91.3) with verified Wikipedia REST coord (23.2, 91.6) in South Tripura.",
    },
    "wd_Q24932448": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_redirect_to_host_palace",
        "details": "enwiki Tripura_Government_Museum redirects to Ujjayanta Palace (Q3360963), the same building at (23.8374, 91.2827); retained museum honestly without false wikibase match claim.",
    },
    "wd_Q26791842": {
        "new_status": "GEOGRAPHICALLY_VALIDATED",
        "resolution": "wikipedia_article_subject_mismatch",
        "details": "enwiki Atharamura redirects to Sivalik Hills (Q613624, 27.7667, 82.4); retained Tripura hill range (23.713333, 91.743056) in Khowai honestly without invalid Wikipedia match.",
    },
}

TRIPURA_MULTILINGUAL_FIXES: dict[str, dict[str, Any]] = {
    "ov_0553d243-56d5-49de-afb3-72d576f9decb": {
        "name": "লোকনাথ মন্দির, বাঁশপুকুর",
        "name_en": "Loknath Mandir, Bashpukur",
    },
}


def tripura_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_2bcf0c6c-68f7-43d3-acf5-63dd3f87cebc",  # Fatik Sagar
        "ov_3f32dba1-3c05-46a7-bf8d-b7d967f5bb3d",  # Fishery Offices Pond
        "ov_45f21338-6ed5-4630-85f4-d29277e5eaba",  # Goumti River
        "ov_7da4152b-998c-4a3a-853d-a0f202c45d25",  # MBB College Lake - Agartala
        "ov_89896805-1e78-4765-b37d-59218c0fba79",  # Taltali Pukur Pond
    ):
        return "lake_river", "river_lake_or_pond_not_wildlife_sanctuary"
    if rid == "ov_7a302d8c-3a11-463c-b2d3-4f8ae44ffe3c":
        return "mountain_trek", "hill_range_not_wildlife_sanctuary"
    if rid in ("osm_w751027340", "ov_9b29dc12-48fa-4ef7-8cc2-69f87d631f26"):
        return "heritage_site", "unakoti_rock_cut_heritage_site"
    if rid in (
        "ov_0173556c-efe8-4950-946b-77cf8aae73a2",  # Amarpur Chandi Mandir
        "ov_84eb2380-ddb2-45ae-84a9-2d8c3ea655c9",  # Buddha Temple
    ):
        return "religious", "temple_not_monument"
    return None, None


# Arunachal Pradesh empirically confirmed Step 2 findings (Dec 2026 audit; 28 official districts incl. Keyi Panyor, Bichom, Itanagar Capital Complex)
ARUNACHAL_PRADESH_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "oa_429854",                                 # Dinjan Airfield (Assam)
    "osm_r21878901",                             # Hponkanrazi WLS (Myanmar)
    "osm_r21878905",                             # Hukaung Valley WLS (Myanmar)
    "osm_w120842877",                            # Poba Reserved Forest (Dhemaji, Assam)
    "osm_w668979382",                            # Sonai Rupai WLS (Sonitpur, Assam)
    "ov_438c0118-9d42-4285-b9c2-f176d5e61411",   # Shyamjuli, Dimow, Dhemaji, Assam (spam pin in Siang)
})

ARUNACHAL_PRADESH_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "oa_301059",                                 # [Duplicate] Itanagar (Naharlagun) Heliport
    "wd_Q26791172",                              # Dafla Hills spelling dup of wd_Q5221578 Daphla Hills
    "ov_0306a143-f832-4468-b05e-cc4937990a00",   # Mehao WLS mislocated in Kra Daadi (~250 km west)
    "ov_e0fef0d4-6606-4bad-a648-ec5914932af0",   # Eagle Nest Birding mislocated in West Siang (~250 km east)
    "ov_e617b176-8885-4558-bf22-8abe6a99e7b0",   # enjoy with nature (junk pin)
    "ov_2e5bca6b-e6b3-44ab-94a2-1c6bc90f51b9",   # Eaglenest WLS dup of wd_Q3471771
    "ov_332ae8a5-6af9-4c3c-b358-c706c1d25cb4",   # Sessa Orchid Sanctuary dup of wd_Q15276427
    "ov_700d1cd8-c99f-4ce0-b8db-71330dc8a5a8",   # Pakke Tiger Reserve dup of wd_Q7125480
    "ov_a0090901-5486-4c44-8c4d-d29635b8e391",   # Namdapha NP dup of wd_Q1815612
    "ov_eb8c8e4d-09a8-4176-adf5-9448e89bf785",   # Mouling NP dup of wd_Q3143047
    "ov_9d307a0e-2872-4170-9a57-3a476314a0db",   # Talley Valley dup of wd_Q17033744
})

ARUNACHAL_PRADESH_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q1815612": {
        "fix_coords": (27.471771, 96.566444),
        "reason": "namdapha_np_misplaced_in_namsai_fixed_from_osm",
        "details": "Wikidata placed Namdapha NP at (27.649841, 96.110294) in Namsai ~45 km NW; updated to OSM polygon centroid (27.471771, 96.566444) inside Changlang district (matches Wikipedia 27.4833, 96.3833).",
    },
}

ARUNACHAL_PRADESH_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q1815612": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "coordinate_corrected_from_osm_polygon",
        "details": "wikibase_item_match=True; replaced erroneous Namsai coord with OSM Changlang polygon centroid (27.471771, 96.566444).",
    },
    "wd_Q6875597": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "expected_large_area_centroid_variance",
        "details": "wikibase_item_match=True; Mishmi Hills span Lower Dibang Valley, Dibang Valley, and Anjaw (large mountain range centroid variance).",
    },
}


def arunachal_pradesh_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_2c8f313c-2711-4c6f-a48f-de800d177d5a",  # Namsang River
        "ov_3fe2422d-b425-4012-b6c9-6194fe753350",  # Dirgha Nadi
        "ov_940a556d-d6ac-44c7-baa0-a0844ba9b832",  # The Dihing River
        "ov_b008cd2b-f772-484e-81d5-fcd5ec4ae63f",  # Tisa River
    ):
        return "lake_river", "river_not_wildlife_sanctuary"
    if rid == "ov_8d9ebdc6-8f92-43ce-9034-0b182c4f31a3":
        return "wildlife_sanctuary", "biosphere_reserve_not_national_park"
    return None, None


# Sikkim empirically confirmed Step 2 findings (Dec 2026 audit; 6 official districts)
SIKKIM_OUT_OF_STATE_IDS: frozenset[str] = frozenset({
    "oa_46563",                                  # Pedong Helipad (Kalimpong, West Bengal)
    "osm_r9258262",                              # Singalila National Park (Darjeeling, West Bengal)
    "ov_51f959e9-94b8-4f05-ad6a-3b48e3439f20",   # Aspen Retreat - Darjeeling spam pin in Gangtok
    "ov_5f6cefee-1f13-4212-8a5c-83b8ff3b7a0c",   # Hotel Tres Kalimpong spam pin in Namchi
})

SIKKIM_NP_QUARANTINE_IDS: frozenset[str] = frozenset({
    "ov_68bfafb9-f2da-424a-9ad6-eac5c733f079",   # Kanchenjunga NP dup of wd_Q2605019
    "ov_e22fb831-2cc9-4586-b191-709a3294224d",   # Kanchanjunga NP mislocated in Gangtok city center
    "ov_9e2a1475-f54d-4e2e-aab8-a25f1ca04cc4",   # Shingba Rhododendron Sanctuary dup of wd_Q7497442
    "ov_9bbf0bba-5537-43ce-836b-7cc68063c0fa",   # Barsey Rhododendron Sanctuary mislocated in Mangan (real in Soreng)
    "ov_67562f27-8c6f-453f-a4eb-93fed69c658e",   # Yumthang Valley dup of wd_Q8061162
    "ov_48863faa-7e9e-48df-94c6-b34848ed39f0",   # Nathula Pass mislocated dup in Gangtok (keep wd_Q499714)
})

SIKKIM_COORD_FIXES: dict[str, dict[str, Any]] = {
    "wd_Q7186635": {
        "fix_coords": (27.412907, 88.583877),
        "reason": "phodong_monastery_copy_paste_coord_fixed_from_osm",
        "details": "Wikidata carried erroneous copy-pasted coord (27.066667, 88.466667) in Namchi; updated to OSM osm_w539897951 (27.412907, 88.583877) in Mangan district.",
    },
    "wd_Q7687208": {
        "fix_coords": (27.308167, 88.298252),
        "reason": "tashiding_monastery_copy_paste_coord_fixed_from_overture_wikipedia",
        "details": "Wikidata carried erroneous copy-pasted coord (27.066667, 88.466667) in Namchi; updated to Overture ov_f2dd00e6 (27.308167, 88.298252) in Gyalshing (matches Wikipedia 27.308333, 88.298056).",
    },
}

SIKKIM_BORDER_OVERRIDES: dict[str, tuple[str, str]] = {
    "wd_Q499714": ("Gangtok", "Sikkim"),     # Nathu La (India-China/Tibet border pass)
    "wd_Q82019": ("Mangan", "Sikkim"),       # Kangchenjunga (India-Nepal border peak)
    "wd_Q3115880": ("Gyalshing", "Sikkim"),  # Kabru (India-Nepal border peak)
    "wd_Q4221152": ("Mangan", "Sikkim"),     # Kirat Chuli (India-Nepal border peak)
    "wd_Q9268113": ("Mangan", "Sikkim"),     # Gimmigela Chuli (India-Nepal border peak)
}

SIKKIM_NEEDS_REVIEW: dict[str, dict[str, str]] = {
    "wd_Q5310691": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "wikipedia_copy_paste_coord_error_overridden",
        "details": "Wikidata (27.366821, 88.229958) matches OSM osm_n10839422109 in Yuksom, Gyalshing; Wikipedia erroneously carried copy-pasted Namchi coord (27.0667, 88.4667).",
    },
    "wd_Q7186635": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "coordinate_corrected_from_osm",
        "details": "Replaced erroneous copy-pasted Wikidata coord (27.066667, 88.466667) with OSM osm_w539897951 (27.412907, 88.583877) in Mangan.",
    },
    "wd_Q7687208": {
        "new_status": "CROSS_SOURCE_VERIFIED",
        "resolution": "coordinate_corrected_from_overture_wikipedia",
        "details": "Replaced erroneous copy-pasted Wikidata coord (27.066667, 88.466667) with Overture/Wikipedia coord (27.308167, 88.298252) in Gyalshing.",
    },
}


def sikkim_category_override(rec: dict[str, Any]) -> tuple[str | None, str | None]:
    rid = str(rec.get("id") or "")
    if rid in (
        "ov_034bf41b-a80d-4c10-bf26-bdd6fe9d8497",  # Bhim Nala Falls
        "ov_2260babf-a194-4d1f-838f-cbbe06d55c84",  # Ban Jhakri Waterfall
        "ov_3e7c5b4e-1bb9-4491-8dd1-435dfac5eb7e",  # View Point Water Fall
    ):
        return "waterfall", "waterfall_not_wildlife_sanctuary"
    if rid in (
        "ov_1a9ddc3b-50fd-482f-9206-c274ba936954",  # Gyamthang Chhu
        "ov_3cf080f3-c318-41f2-b6dc-c5a5b46ea420",  # Rimbi Khola
        "ov_9daa2e62-7351-4395-a7e3-7d780e98075c",  # Tarum Chhu
        "ov_d4201342-0737-4eeb-9fd0-aa1055855b7f",  # Ralong Hot Spring
    ):
        return "lake_river", "river_or_hot_spring_not_wildlife_sanctuary"
    if rid == "ov_dc7d27ed-f361-4822-9a44-1a1c47941c40":
        return "mountain_trek", "peak_not_wildlife_sanctuary"
    if rid == "ov_9a1b03cf-abb4-4f2a-b82e-5801d631dc23":
        return "food_culture", "bazaar_not_wildlife_sanctuary"
    if rid in (
        "ov_057a0ac4-9ac4-4a23-96f6-f932f2b62537",  # Sikkim Tourism View Point
        "ov_40a47c99-c163-4942-ae8d-42959e90a929",  # Kanchanjangha Teesta View Point
        "ov_438b521c-981e-44ac-abd5-466090445208",  # Bulbuley Zoo
        "ov_e47d6793-26b7-413f-85c1-4d830cd9d4c0",  # Mangan View Point
    ):
        return "tourist_attraction", "viewpoint_or_zoo_not_wildlife_sanctuary"
    if rid in (
        "ov_afb6e2ff-45f2-46da-b625-856e47ebc783",  # Barsey Rhododendron Sanctuary
        "ov_cfb9525f-7e5d-4798-9d76-a8689421a44c",  # Sumin Reserve Forest
    ):
        return "wildlife_sanctuary", "sanctuary_or_reserve_not_national_park"
    return None, None
