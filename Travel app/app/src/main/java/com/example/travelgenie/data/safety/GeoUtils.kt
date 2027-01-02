package com.example.travelgenie.data.safety

import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

data class OfficialHelpline(
    val number: String,
    val label: String,
    val description: String
)

/**
 * Geographic & authoritative safety utilities.
 * - Computes straight-line Haversine distance ONLY (never claims road/travel distance or live ETA).
 * - Official India emergency helpline numbers verified from Government of India ERSS/MHA & Ministry of Tourism.
 */
object GeoUtils {

    private const val EARTH_RADIUS_KM = 6371.0

    val INDIA_EMERGENCY_HELPLINES: List<OfficialHelpline> = listOf(
        OfficialHelpline("112", "National Emergency (ERSS)", "All-in-one Police, Fire & Ambulance across India"),
        OfficialHelpline("1363", "Tourist Helpline (24x7)", "Ministry of Tourism multilingual tourist assistance"),
        OfficialHelpline("100", "Police", "Law enforcement emergency"),
        OfficialHelpline("108", "Ambulance", "Medical emergency response"),
        OfficialHelpline("101", "Fire", "Fire & rescue emergency"),
        OfficialHelpline("1091", "Women Helpline", "Emergency assistance for women")
    )

    /**
     * Straight-line great-circle distance in kilometers between two valid WGS-84 coordinates.
     * Returns null if coordinates are out of range or non-finite.
     */
    fun straightLineDistanceKm(
        lat1: Double,
        lon1: Double,
        lat2: Double,
        lon2: Double
    ): Double? {
        if (!isValidCoord(lat1, lon1) || !isValidCoord(lat2, lon2)) return null
        val dLat = Math.toRadians(lat2 - lat1)
        val dLon = Math.toRadians(lon2 - lon1)
        val a = sin(dLat / 2) * sin(dLat / 2) +
            cos(Math.toRadians(lat1)) * cos(Math.toRadians(lat2)) *
            sin(dLon / 2) * sin(dLon / 2)
        val c = 2 * atan2(sqrt(a), sqrt(1 - a))
        return EARTH_RADIUS_KM * c
    }

    fun isValidCoord(lat: Double, lon: Double): Boolean =
        lat.isFinite() && lon.isFinite() && lat in -90.0..90.0 && lon in -180.0..180.0
}
