package com.example.travelgenie

import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.NotificationCategory
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import com.example.travelgenie.data.safety.GeoUtils
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class Batch5AdvancedFeaturesTest {

    @Test
    fun geoUtils_haversineStraightLineDistance_isAccurateAndValidatesBounds() {
        // Mumbai to Pune straight-line distance is ~118-121 km
        val mumbaiToPune = GeoUtils.straightLineDistanceKm(19.0760, 72.8777, 18.5204, 73.8567)
        assertNotNull(mumbaiToPune)
        assertTrue("Expected ~119 km, got $mumbaiToPune", mumbaiToPune!! in 115.0..125.0)

        // Zero distance for identical points
        val zero = GeoUtils.straightLineDistanceKm(26.9124, 75.7873, 26.9124, 75.7873)
        assertEquals(0.0, zero!!, 0.0001)

        // Out-of-range coordinates rejected
        assertNull(GeoUtils.straightLineDistanceKm(95.0, 72.0, 18.5, 73.8))
        assertNull(GeoUtils.straightLineDistanceKm(19.0, 190.0, 18.5, 73.8))
        assertNull(GeoUtils.straightLineDistanceKm(Double.NaN, 72.0, 18.5, 73.8))
    }

    @Test
    fun officialIndiaHelplines_includeCoreAuthoritativeNumbers() {
        val numbers = GeoUtils.INDIA_EMERGENCY_HELPLINES.map { it.number }.toSet()
        assertTrue(numbers.contains("112"))
        assertTrue(numbers.contains("1363"))
        assertTrue(numbers.contains("100"))
        assertTrue(numbers.contains("108"))
        assertTrue(numbers.contains("101"))
        assertTrue(numbers.contains("1091"))
    }

    @Test
    fun buildTravelGroupMap_matchesFirestoreRulesAndIncludesOrganizer() {
        val map = FirebaseFirestoreRepository.buildTravelGroupMap(
            groupId = "grp_101",
            name = "Goa Friends",
            destination = "South Goa",
            description = "Coastal trip",
            organizerUid = "org_uid",
            memberUids = listOf("mem_1", "mem_2", "mem_1"), // duplicate intentionally
            inviteCode = "SG-GOA1",
            sharedActivities = listOf("Palolem Sunset"),
            announcements = listOf("Meet at station"),
            nowMs = 1700000000000L
        )
        val allowed = setOf(
            "id", "name", "destination", "description", "organizerUid",
            "memberUids", "inviteCode", "sharedActivities", "announcements", "updatedAt"
        )
        assertTrue(map.keys.all { it in allowed })
        val members = map["memberUids"] as List<*>
        assertTrue(members.contains("org_uid"))
        assertEquals(3, members.size) // deduplicated: org_uid, mem_1, mem_2
    }

    @Test
    fun notificationDeduplication_retainsUniqueIds() {
        val items = listOf(
            AppNotification("n1", "Title", "Body", NotificationCategory.TRIP, "Now", false),
            AppNotification("n1", "Duplicate", "Body", NotificationCategory.TRIP, "Now", false),
            AppNotification("n2", "Booking", "Body", NotificationCategory.BOOKING, "Now", true)
        )
        val unique = items.distinctBy { it.id }
        assertEquals(2, unique.size)
        assertEquals(1, unique.count { !it.isRead })
    }
}
