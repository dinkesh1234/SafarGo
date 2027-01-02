package com.example.travelgenie

import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.model.UserProfile
import com.example.travelgenie.data.repository.FirebaseAuthRepository
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FirebaseIntegrationTest {

    @Test
    fun authErrorCodeMappingReturnsFriendlyMessages() {
        assertEquals(
            "Please enter a valid email address.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_INVALID_EMAIL")
        )
        assertEquals(
            "Incorrect email or password. Please try again.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_INVALID_CREDENTIAL")
        )
        assertEquals(
            "An account already exists with this email address.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_EMAIL_ALREADY_IN_USE")
        )
        assertEquals(
            "Authentication failed. Please try again.",
            FirebaseAuthRepository.mapAuthErrorCode("UNKNOWN_CODE")
        )
    }

    @Test
    fun profileUpdateMapStrictlyMatchesFirestoreRulesAllowlist() {
        val profile = UserProfile(
            name = "A", // too short for rule (min 2 chars)
            email = "aarav@example.com",
            homeCity = "Pune, India",
            travelStyle = "Adventure",
            language = "English",
            notificationsEnabled = false,
            locationSharingEnabled = true,
            themeMode = AppThemeMode.DARK
        )

        val updateMap = FirebaseFirestoreRepository.buildAllowedProfileUpdateMap(profile, 1700000000000L)

        assertEquals(setOf("displayName", "preferences", "updatedAt"), updateMap.keys)
        assertFalse(updateMap.containsKey("role"))
        assertFalse(updateMap.containsKey("uid"))
        assertFalse(updateMap.containsKey("email"))
        assertFalse(updateMap.containsKey("agencyId"))
        assertEquals("SafarGo Traveler", updateMap["displayName"])
        assertTrue((updateMap["updatedAt"] as Long) > 0L)

        val prefs = updateMap["preferences"] as Map<*, *>
        assertEquals("Pune, India", prefs["homeCity"])
        assertEquals("Adventure", prefs["travelStyle"])
        assertEquals(false, prefs["notificationsEnabled"])
        assertEquals(true, prefs["locationSharingEnabled"])
        assertEquals("DARK", prefs["themeMode"])
    }

    @Test
    fun userDataMapsToProfileWithFallbacks() {
        val data = mapOf<String, Any?>(
            "displayName" to "Diya Sharma",
            "email" to "diya@example.com",
            "preferences" to mapOf(
                "homeCity" to "Jaipur",
                "travelStyle" to "Heritage",
                "language" to "Hindi",
                "notificationsEnabled" to false,
                "locationSharingEnabled" to true,
                "themeMode" to "LIGHT"
            )
        )

        val mapped = FirebaseFirestoreRepository.mapUserDataToProfile(
            data = data,
            fallbackName = "Fallback",
            fallbackEmail = "fallback@example.com"
        )

        assertEquals("Diya Sharma", mapped.name)
        assertEquals("diya@example.com", mapped.email)
        assertEquals("Jaipur", mapped.homeCity)
        assertEquals("Heritage", mapped.travelStyle)
        assertEquals("Hindi", mapped.language)
        assertFalse(mapped.notificationsEnabled)
        assertTrue(mapped.locationSharingEnabled)
        assertEquals(AppThemeMode.LIGHT, mapped.themeMode)
    }

    @Test
    fun destinationDataMapsPublishedFieldsSafely() {
        val mapped = FirebaseFirestoreRepository.mapDestinationData(
            id = "dest_1",
            data = mapOf(
                "name" to "Ladakh",
                "country" to "India",
                "category" to "Mountain",
                "basePrice" to 450,
                "rating" to 4.9,
                "description" to "High-altitude passes and monasteries.",
                "tags" to listOf("Pangong", "Nubra")
            )
        )

        assertNotNull(mapped)
        assertEquals("dest_1", mapped!!.id)
        assertEquals("Ladakh", mapped.title)
        assertEquals("India", mapped.country)
        assertEquals(450, mapped.estimatedBudgetUsd)
        assertEquals(listOf("Pangong", "Nubra"), mapped.highlights)

        assertNull(FirebaseFirestoreRepository.mapDestinationData("empty", emptyMap()))
    }

    @Test
    fun tripCreateAndMapPreserveOwnerAndParticipants() {
        val trip = Trip(
            id = "trip_1",
            name = "Goa Escape",
            destination = "Goa, India",
            startDate = "2026-12-20",
            endDate = "2026-12-24",
            travelersCount = 2,
            budgetUsd = 600.0,
            category = "Beach",
            status = TripStatus.UPCOMING,
            notes = "Sunset cruise",
            members = listOf("You"),
            activities = emptyList()
        )

        val payload = FirebaseFirestoreRepository.buildTripCreateMap("uid_123", trip, 1700000000000L)
        assertEquals("uid_123", payload["ownerId"])
        assertEquals(listOf("uid_123"), payload["participants"])
        assertEquals("Goa Escape", payload["title"])
        assertEquals("Goa, India", payload["destination"])
        assertEquals("private", payload["visibility"])

        val mappedBack = FirebaseFirestoreRepository.mapTripData("trip_1", payload)
        assertNotNull(mappedBack)
        assertEquals("Goa Escape", mappedBack!!.name)
        assertEquals("Goa, India", mappedBack.destination)
        assertEquals(TripStatus.PLANNING, mappedBack.status)
        assertEquals(
            setOf(
                "ownerId", "participants", "title", "destination",
                "startDate", "endDate", "visibility", "itinerary",
                "createdAt", "updatedAt", "description"
            ),
            payload.keys
        )
    }

    @Test
    fun emailPhoneValidatorsAndExtendedAuthErrorsWork() {
        assertTrue(FirebaseAuthRepository.isValidEmail("traveler@safargo.app"))
        assertFalse(FirebaseAuthRepository.isValidEmail("not-an-email"))
        assertFalse(FirebaseAuthRepository.isValidEmail("a@b"))
        assertTrue(FirebaseAuthRepository.isValidPhone(""))
        assertTrue(FirebaseAuthRepository.isValidPhone("+919876543210"))
        assertFalse(FirebaseAuthRepository.isValidPhone("00123"))
        assertFalse(FirebaseAuthRepository.isValidPhone("abc12345"))

        assertEquals(
            "For security, please enter your current password to continue.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_REQUIRES_RECENT_LOGIN")
        )
        assertEquals(
            "This sign-in method is not enabled in Firebase Console yet.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_OPERATION_NOT_ALLOWED")
        )
        assertEquals(
            "Incorrect email or password. Please try again.",
            FirebaseAuthRepository.mapAuthErrorCode("ERROR_INVALID_LOGIN_CREDENTIALS")
        )
    }

    @Test
    fun profileCreateMapStrictlyMatchesSelfRegistrationRuleAndCompletionWorks() {
        val profile = UserProfile(
            name = "Meera Kulkarni",
            email = "meera@safargo.app",
            homeCity = "Pune, India",
            travelStyle = "Heritage",
            language = "Marathi",
            preferredCurrency = "INR",
            phoneNumber = "+919876543210",
            bio = "Love forts and monsoon treks.",
            privacyConsentAccepted = true,
            analyticsOptIn = false,
            emailVerified = true
        )

        val createMap = FirebaseFirestoreRepository.buildAllowedProfileCreateMap("uid_meera", profile, 1700000000000L)
        assertEquals(
            setOf(
                "uid", "email", "displayName", "phoneNumber",
                "role", "disabled", "preferences", "emergencyContacts",
                "createdAt", "updatedAt"
            ),
            createMap.keys
        )
        assertEquals("uid_meera", createMap["uid"])
        assertEquals("customer", createMap["role"])
        assertEquals(false, createMap["disabled"])
        assertFalse(createMap.containsKey("agencyId"))
        assertEquals(emptyList<Any>(), createMap["emergencyContacts"])

        val prefs = createMap["preferences"] as Map<*, *>
        assertEquals("INR", prefs["currency"])
        assertEquals("Love forts and monsoon treks.", prefs["bio"])
        assertEquals(true, prefs["privacyConsentAccepted"])
        assertEquals(false, prefs["analyticsOptIn"])

        assertEquals(listOf("Profile Photo"), profile.missingCompletionFields())
        assertEquals(85, profile.completionPercent())
        val fullProfile = profile.copy(photoLocalPath = "/data/user/0/avatar.jpg")
        assertTrue(fullProfile.missingCompletionFields().isEmpty())
        assertEquals(100, fullProfile.completionPercent())
    }

    @Test
    fun userDataRoundTripsNewProfileAndPrivacyFields() {
        val data = mapOf<String, Any?>(
            "displayName" to "Rohan Deshmukh",
            "email" to "rohan@safargo.app",
            "phoneNumber" to "+919123456789",
            "updatedAt" to 1700000001234L,
            "preferences" to mapOf(
                "homeCity" to "Nagpur",
                "travelStyle" to "Wildlife",
                "language" to "Hindi",
                "currency" to "INR",
                "bio" to "Tadoba regular",
                "notificationsEnabled" to false,
                "locationSharingEnabled" to true,
                "privacyConsentAccepted" to true,
                "analyticsOptIn" to true,
                "themeMode" to "DARK"
            )
        )
        val mapped = FirebaseFirestoreRepository.mapUserDataToProfile(data, "", "")
        assertEquals("+919123456789", mapped.phoneNumber)
        assertEquals("INR", mapped.preferredCurrency)
        assertEquals("Tadoba regular", mapped.bio)
        assertTrue(mapped.privacyConsentAccepted)
        assertTrue(mapped.analyticsOptIn)
        assertEquals(1700000001234L, mapped.updatedAtMs)
        assertEquals(AppThemeMode.DARK, mapped.themeMode)
    }
}
