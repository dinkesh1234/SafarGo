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
    val isNearby: Boolean = false
)

enum class TripStatus(val label: String) {
    PLANNING("Planning"),
    UPCOMING("Upcoming"),
    ACTIVE("In Progress"),
    COMPLETED("Completed")
}

data class ItineraryActivity(
    val id: String,
    val dayNumber: Int,
    val timeLabel: String,
    val title: String,
    val location: String,
    val category: String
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
    val activities: List<ItineraryActivity>
)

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
    val dateLabel: String
)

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
    val themeMode: AppThemeMode = AppThemeMode.SYSTEM
)
