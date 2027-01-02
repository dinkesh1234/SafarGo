package com.example.travelgenie

import com.example.travelgenie.data.catalog.IndiaTravelCatalog
import com.example.travelgenie.data.model.PackageBookingRequest
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class Batch2CatalogAndPackagesTest {

    @Test
    fun indiaCatalog_hasNoFabricatedRatingsAndValidAttribution() {
        val destinations = IndiaTravelCatalog.getDestinations()
        assertTrue("Catalog should contain at least 20 real Indian destinations", destinations.size >= 20)
        destinations.forEach { dest ->
            assertEquals("India", dest.country)
            assertTrue("State must be populated for ${dest.id}", dest.state.isNotBlank())
            assertTrue("District must be populated for ${dest.id}", dest.district.isNotBlank())
            assertFalse("No fabricated ratings allowed for ${dest.id}", dest.hasVerifiedRating)
            assertEquals(0.0, dest.rating, 0.001)
            assertTrue("Attribution required for ${dest.id}", dest.sourceAttribution.isNotBlank())
        }
    }

    @Test
    fun holidayPackages_coverAllSevenCategoriesAndMarkDemoEstimates() {
        val packages = IndiaTravelCatalog.getHolidayPackages()
        val categoriesPresent = packages.map { it.category }.toSet()
        assertEquals(PackageCategory.values().toSet(), categoriesPresent)
        assertTrue(packages.size >= 14)
        packages.forEach { pkg ->
            assertTrue("Package ${pkg.id} must be marked demo estimate", pkg.isDemoEstimate)
            assertTrue("Package ${pkg.id} must include day-wise itinerary", pkg.itinerary.isNotEmpty())
            assertTrue("Package ${pkg.id} must include inclusions", pkg.inclusions.isNotEmpty())
            assertTrue("Package ${pkg.id} must include exclusions", pkg.exclusions.isNotEmpty())
        }
    }

    @Test
    fun buildFavoriteMap_matchesFirestoreRulesAllowlist() {
        val map = FirebaseFirestoreRepository.buildFavoriteMap(
            itemId = "in_jaipur_amer",
            itemType = "destination",
            title = "Amber Fort & Pink City",
            state = "Rajasthan",
            category = "Heritage",
            createdAtMs = 1700000000000L
        )
        val allowed = setOf("id", "itemType", "title", "state", "category", "createdAt")
        assertTrue(map.keys.all { it in allowed })
        assertEquals("destination", map["itemType"])
        assertEquals("in_jaipur_amer", map["id"])
    }

    @Test
    fun buildPackageRequestMap_enforcesDemoStatusAndBounds() {
        val req = PackageBookingRequest(
            id = "pkgreq_1",
            packageId = "pkg_kashi_spiritual",
            packageTitle = "Kashi & Sarnath Spiritual Journey",
            preferredDate = "2027-02-15",
            travelersCount = 99, // intentionally out of bounds
            estimatedPriceInr = 25000,
            notes = "Family trip",
            status = "confirmed", // must be forced to requested_demo
            isDemoEstimate = false, // must be forced to true
            createdAtMs = 1700000000000L
        )
        val map = FirebaseFirestoreRepository.buildPackageRequestMap("uid_123", req)
        assertEquals("requested_demo", map["status"])
        assertEquals(true, map["isDemoEstimate"])
        assertEquals(20, map["travelersCount"])
        assertEquals("uid_123", map["userId"])
    }

    @Test
    fun buildRedactedProfileUpdateMap_matchesUsersAllowlist() {
        val map = FirebaseFirestoreRepository.buildRedactedProfileUpdateMap(1700000000000L)
        val allowed = setOf("displayName", "phoneNumber", "preferences", "emergencyContacts", "updatedAt")
        assertTrue(map.keys.all { it in allowed })
        assertEquals("Deleted User", map["displayName"])
    }

    @Test
    fun filterAndSortDestinations_filtersByStateCategoryDistrictAndQuery() {
        val all = IndiaTravelCatalog.getDestinations()
        val rajasthanHeritage = SafarGoViewModel.filterAndSortDestinations(
            destinations = all,
            query = "",
            scopeFilter = "Popular",
            category = "Heritage",
            state = "Rajasthan",
            district = "Jaipur",
            sortBy = "Name A-Z"
        )
        assertEquals(1, rajasthanHeritage.size)
        assertEquals("in_jaipur_amer", rajasthanHeritage.first().id)

        val searchResult = SafarGoViewModel.filterAndSortDestinations(
            destinations = all,
            query = "spiti",
            scopeFilter = "Popular",
            category = "All",
            state = "All States",
            district = "All Districts",
            sortBy = "Featured"
        )
        assertTrue(searchResult.any { it.id == "in_spiti" })
    }

    @Test
    fun computeRecommendations_prioritizesMatchingTravelStyleAndHomeRegion() {
        val all = IndiaTravelCatalog.getDestinations()
        val recs = SafarGoViewModel.computeRecommendations(
            destinations = all,
            travelStyle = "Beaches & Coast",
            homeCity = "Mumbai, India",
            limit = 3
        )
        assertEquals(3, recs.size)
        assertEquals("in_goa_palolem", recs.first().id)
    }
}
