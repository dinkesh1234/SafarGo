package com.example.travelgenie.models

data class Destination(
    val id: String,
    val title: String,
    val location: String,
    val rating: Double,
    val price: String,
    val period: String,
    val imageUrl: String,
    val category: String,
    val isFavorite: Boolean = false,
    val description: String = ""
)

data class TravelCategory(
    val id: String,
    val title: String,
    val iconName: String,
    val isSelected: Boolean = false
)

data class TravelOffer(
    val id: String,
    val title: String,
    val discount: String,
    val code: String,
    val expiry: String,
    val bgGradientHex: String
)
