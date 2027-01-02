package com.example.travelgenie.data.model

enum class BannerStyle {
    OCEAN,
    TWILIGHT,
    ALPINE
}

data class SafarDestination(
    val id: String,
    val title: String,
    val location: String,
    val country: String,
    val category: String,
    val rating: Double,
    val estimatedBudgetUsd: Int,
    val durationLabel: String,
    val bannerStyle: BannerStyle,
    val highlights: List<String>,
    val description: String,
    val isSaved: Boolean = false,
    val isNearby: Boolean = false,
    val state: String = "",
    val district: String = "",
    val latitude: Double? = null,
    val longitude: Double? = null,
    val sourceAttribution: String = "SafarGo Curated Reference",
    val verificationStatus: String = "CURATED_REFERENCE",
    val bestVisitingSeason: String? = null,
    val hasVerifiedRating: Boolean = false,
    val coverKey: String = "heritage",
    val relatedIds: List<String> = emptyList(),
    val isFeatured: Boolean = false,
    val isTrending: Boolean = false
)

enum class PackageCategory(val label: String, val coverKey: String, val description: String) {
    SPIRITUAL(
        "Spiritual",
        "spiritual",
        "Sacred riverfronts, pilgrimage towns, and historic shrines across India."
    ),
    ADVENTURE(
        "Adventure",
        "adventure",
        "High-altitude Himalayan passes, valley treks, and outdoor expeditions."
    ),
    HERITAGE(
        "Heritage",
        "heritage",
        "Forts, royal palaces, stepwells, and UNESCO architectural circuits."
    ),
    BEACH(
        "Beach",
        "beach",
        "Sunlit coastlines, island coves, and calm coastal retreats."
    ),
    NATURE_WILDLIFE(
        "Nature & Wildlife",
        "wildlife",
        "National parks, forest reserves, lakes, and biodiversity trails."
    ),
    HILL_STATION(
        "Hill Station",
        "hill_station",
        "Misty mountain towns, tea estates, and cool scenic plateaus."
    ),
    FAMILY_HONEYMOON(
        "Family & Honeymoon",
        "family_honeymoon",
        "Relaxed backwaters, boutique stays, and multi-generational getaways."
    )
}

data class PackageDayPlan(
    val dayNumber: Int,
    val title: String,
    val summary: String
)

data class HolidayPackage(
    val id: String,
    val title: String,
    val category: PackageCategory,
    val state: String,
    val destinationIds: List<String>,
    val durationDays: Int,
    val durationLabel: String,
    val estimatedPriceInr: Int,
    val isDemoEstimate: Boolean = true,
    val summary: String,
    val itinerary: List<PackageDayPlan>,
    val inclusions: List<String>,
    val exclusions: List<String>,
    val sourceAttribution: String = "SafarGo Demo Package Catalog",
    val coverKey: String = category.coverKey,
    val isSaved: Boolean = false
)

data class PackageBookingRequest(
    val id: String,
    val packageId: String,
    val packageTitle: String,
    val preferredDate: String,
    val travelersCount: Int,
    val estimatedPriceInr: Int,
    val notes: String,
    val status: String = "requested_demo",
    val isDemoEstimate: Boolean = true,
    val createdAtMs: Long = System.currentTimeMillis()
)

enum class TripStatus(val label: String) {
    PLANNING("Planning"),
    UPCOMING("Upcoming"),
    ACTIVE("In Progress"),
    COMPLETED("Completed"),
    CANCELLED("Cancelled")
}

data class PackingItem(
    val id: String,
    val label: String,
    val isPacked: Boolean = false
)

data class ItineraryActivity(
    val id: String,
    val dayNumber: Int,
    val timeLabel: String,
    val title: String,
    val location: String,
    val category: String,
    val sortOrder: Int = 0
)

data class Trip(
    val id: String,
    val name: String,
    val destination: String,
    val startDate: String,
    val endDate: String,
    val travelersCount: Int,
    val budgetUsd: Double,
    val category: String,
    val status: TripStatus,
    val notes: String,
    val members: List<String>,
    val activities: List<ItineraryActivity>,
    val currency: String = "USD",
    val budgetMinor: Long = 0L,
    val accommodation: String = "",
    val transportation: String = "",
    val reminders: String = "",
    val packingList: List<PackingItem> = emptyList(),
    val isDraft: Boolean = false,
    val updatedAtMs: Long = 0L
) {
    fun effectiveBudgetMinor(): Long =
        if (budgetMinor > 0L) budgetMinor
        else if (budgetUsd > 0.0) kotlin.math.round(budgetUsd * 100.0).toLong()
        else 0L
}

enum class BookingCategory(val label: String) {
    FLIGHTS("Flights"),
    HOTELS("Hotels"),
    TRAINS("Trains"),
    BUSES("Buses"),
    CARS("Cars"),
    ACTIVITIES("Activities"),
    PACKAGES("Travel Packages")
}

data class BookingItem(
    val id: String,
    val title: String,
    val provider: String,
    val category: BookingCategory,
    val referenceCode: String,
    val dateLabel: String,
    val amountUsd: Double,
    val statusLabel: String,
    val isUpcoming: Boolean,
    val details: String
)

data class GroupMember(
    val id: String,
    val name: String,
    val role: String,
    val isCurrentUser: Boolean = false
)

data class TravelGroup(
    val id: String,
    val name: String,
    val destination: String,
    val description: String,
    val members: List<GroupMember>,
    val sharedActivities: List<String>
)

enum class BudgetCategory(val label: String) {
    ACCOMMODATION("Accommodation"),
    TRANSPORTATION("Transportation"),
    FOOD("Food"),
    ACTIVITIES("Activities"),
    SHOPPING("Shopping"),
    MISCELLANEOUS("Miscellaneous")
}

data class TripBudget(
    val tripId: String,
    val currency: String = "USD",
    val overallMinor: Long = 0L,
    val allocations: Map<String, Long> = emptyMap(),
    val updatedAtMs: Long = 0L
)

enum class ExpenseSplitType(val label: String) {
    EQUAL("Equal Split"),
    CUSTOM("Custom Split")
}

data class ExpenseItem(
    val id: String,
    val title: String,
    val category: String,
    val amountUsd: Double,
    val paidBy: String,
    val splitType: ExpenseSplitType,
    val customShares: Map<String, Double> = emptyMap(),
    val dateLabel: String,
    val tripId: String = "trip_1",
    val amountMinor: Long = 0L,
    val currency: String = "USD",
    val paymentMethod: String = "Card",
    val isShared: Boolean = false,
    val idempotencyKey: String = "",
    val notes: String = "",
    val updatedAtMs: Long = 0L
) {
    fun effectiveAmountMinor(): Long =
        if (amountMinor > 0L) amountMinor
        else if (amountUsd > 0.0) kotlin.math.round(amountUsd * 100.0).toLong()
        else 0L
}

data class SettlementSummary(
    val memberName: String,
    val netBalanceUsd: Double // positive = owed money, negative = owes money
)

data class SafetyContact(
    val id: String,
    val name: String,
    val relation: String,
    val phone: String
)

data class SafetyCheckIn(
    val id: String,
    val message: String,
    val timestamp: String,
    val isSimulatedSos: Boolean = false
)

enum class NotificationCategory(val label: String) {
    BOOKING("Booking Reminder"),
    TRIP("Trip Reminder"),
    GROUP("Group Activity"),
    EXPENSE("Expense Update"),
    TRAVEL_INFO("Travel Info")
}

data class AppNotification(
    val id: String,
    val title: String,
    val body: String,
    val category: NotificationCategory,
    val timestamp: String,
    val isRead: Boolean = false
)

data class AiChatMessage(
    val id: String,
    val isUser: Boolean,
    val text: String,
    val timestamp: String,
    val itineraryPreview: List<String> = emptyList()
)

enum class AppThemeMode(val label: String) {
    SYSTEM("System"),
    LIGHT("Light"),
    DARK("Dark")
}

data class UserProfile(
    val name: String,
    val email: String,
    val homeCity: String,
    val travelStyle: String,
    val language: String,
    val notificationsEnabled: Boolean = true,
    val locationSharingEnabled: Boolean = false,
    val themeMode: AppThemeMode = AppThemeMode.SYSTEM,
    val phoneNumber: String = "",
    val bio: String = "",
    val preferredCurrency: String = "INR",
    val photoLocalPath: String? = null,
    val privacyConsentAccepted: Boolean = false,
    val analyticsOptIn: Boolean = false,
    val emailVerified: Boolean = false,
    val updatedAtMs: Long = 0L
) {
    fun missingCompletionFields(): List<String> {
        val missing = mutableListOf<String>()
        if (name.isBlank() || name == "SafarGo Traveler") missing.add("Full Name")
        if (homeCity.isBlank()) missing.add("Home City")
        if (phoneNumber.isBlank()) missing.add("Phone Number")
        if (travelStyle.isBlank()) missing.add("Travel Style")
        if (bio.isBlank()) missing.add("Bio")
        if (!photoLocalPath.isNullOrBlank()) {
            // present
        } else {
            missing.add("Profile Photo")
        }
        if (!emailVerified) missing.add("Email Verification")
        return missing
    }

    fun completionPercent(): Int {
        val total = 7
        val done = (total - missingCompletionFields().size).coerceIn(0, total)
        return (done * 100) / total
    }
}
