package com.example.travelgenie.data.model

data class Destination(
    val id: String,
    val title: String,
    val location: String,
    val price: String,
    val rating: Double,
    val tag: String
)

data class FlightResult(
    val id: String,
    val airline: String,
    val departure: String,
    val arrival: String,
    val duration: String,
    val price: String
)

data class ItineraryDay(
    val dayNumber: Int,
    val title: String,
    val activities: List<String>
)
