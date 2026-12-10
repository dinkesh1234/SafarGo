package com.example.travelgenie.data.repository

import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.BannerStyle
import com.example.travelgenie.data.model.BookingCategory
import com.example.travelgenie.data.model.BookingItem
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.GroupMember
import com.example.travelgenie.data.model.ItineraryActivity
import com.example.travelgenie.data.model.NotificationCategory
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.model.SafetyCheckIn
import com.example.travelgenie.data.model.SafetyContact
import com.example.travelgenie.data.model.TravelGroup
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.model.UserProfile

interface SafarGoRepository {
    fun getInitialDestinations(): List<SafarDestination>
    fun getInitialTrips(): List<Trip>
    fun getInitialBookings(): List<BookingItem>
    fun getInitialGroups(): List<TravelGroup>
    fun getInitialExpenses(): List<ExpenseItem>
    fun getInitialSafetyContacts(): List<SafetyContact>
    fun getInitialSafetyCheckIns(): List<SafetyCheckIn>
    fun getInitialNotifications(): List<AppNotification>
    fun getInitialProfile(): UserProfile
}

class PrototypeSafarGoRepository : SafarGoRepository {

    override fun getInitialDestinations(): List<SafarDestination> = listOf(
        SafarDestination(
            id = "dest_kyoto",
            title = "Kyoto Temples & Arashiyama",
            location = "Kyoto",
            country = "Japan",
            category = "Culture",
            rating = 4.9,
            estimatedBudgetUsd = 1420,
            durationLabel = "6 Days",
            bannerStyle = BannerStyle.TWILIGHT,
            highlights = listOf("Fushimi Inari Shrine", "Arashiyama Bamboo Grove", "Gion Tea Houses"),
            description = "Serene zen gardens, historic wooden shrines, and curated culinary walks through Kyoto.",
            isSaved = true,
            isNearby = false
        ),
        SafarDestination(
            id = "dest_santorini",
            title = "Santorini Caldera Escape",
            location = "Oia",
            country = "Greece",
            category = "Beaches",
            rating = 4.8,
            estimatedBudgetUsd = 1850,
            durationLabel = "5 Days",
            bannerStyle = BannerStyle.OCEAN,
            highlights = listOf("Oia Sunset Cliffside", "Aegean Catamaran Sail", "Red Beach Cove"),
            description = "Sunlit whitewashed villas overlooking deep cobalt Mediterranean waters.",
            isSaved = true,
            isNearby = false
        ),
        SafarDestination(
            id = "dest_interlaken",
            title = "Swiss Alps & Scenic Rail",
            location = "Interlaken",
            country = "Switzerland",
            category = "Mountains",
            rating = 4.95,
            estimatedBudgetUsd = 2100,
            durationLabel = "5 Days",
            bannerStyle = BannerStyle.ALPINE,
            highlights = listOf("Jungfraujoch Peak", "Lake Brienz Cruise", "Alpine Panorama Train"),
            description = "Crisp mountain air, glacial lakes, and panoramic alpine rail journeys.",
            isSaved = false,
            isNearby = false
        ),
        SafarDestination(
            id = "dest_udaipur",
            title = "Udaipur Lakefront Heritage",
            location = "Udaipur",
            country = "India",
            category = "Heritage",
            rating = 4.85,
            estimatedBudgetUsd = 680,
            durationLabel = "4 Days",
            bannerStyle = BannerStyle.OCEAN,
            highlights = listOf("Lake Pichola Boat Ride", "City Palace", "Sunset Sajjangarh Fort"),
            description = "Marble palaces, tranquil lakes, and vibrant Rajasthani courtyards.",
            isSaved = false,
            isNearby = true
        ),
        SafarDestination(
            id = "dest_goa",
            title = "South Goa Coastal Retreat",
            location = "Palolem",
            country = "India",
            category = "Beaches",
            rating = 4.7,
            estimatedBudgetUsd = 520,
            durationLabel = "4 Days",
            bannerStyle = BannerStyle.ALPINE,
            highlights = listOf("Palolem Crescent Bay", "Spice Plantation Walk", "Coastal Kayak"),
            description = "Palm-fringed beaches, relaxed cafes, and quiet sunset coves.",
            isSaved = false,
            isNearby = true
        )
    )

    override fun getInitialTrips(): List<Trip> = listOf(
        Trip(
            id = "trip_1",
            name = "Autumn in Kyoto",
            destination = "Kyoto, Japan",
            startDate = "2026-10-12",
            endDate = "2026-10-18",
            travelersCount = 3,
            budgetUsd = 2800.0,
            category = "Culture",
            status = TripStatus.UPCOMING,
            notes = "Carry ICOCA transit card and comfortable walking shoes.",
            members = listOf("Aarav (You)", "Maya", "Liam"),
            activities = listOf(
                ItineraryActivity("act_1", 1, "09:30 AM", "Fushimi Inari Sunrise Walk", "Fushimi Ward", "Sightseeing"),
                ItineraryActivity("act_2", 1, "02:00 PM", "Matcha Ceremony in Gion", "Gion District", "Culture"),
                ItineraryActivity("act_3", 2, "10:00 AM", "Arashiyama Bamboo & River", "Arashiyama", "Nature")
            )
        ),
        Trip(
            id = "trip_2",
            name = "Udaipur Weekend Getaway",
            destination = "Udaipur, India",
            startDate = "2026-12-20",
            endDate = "2026-12-23",
            travelersCount = 4,
            budgetUsd = 950.0,
            category = "Heritage",
            status = TripStatus.PLANNING,
            notes = "Confirm heritage haveli check-in timing.",
            members = listOf("Aarav (You)", "Maya", "Liam", "Sofia"),
            activities = listOf(
                ItineraryActivity("act_4", 1, "04:30 PM", "Lake Pichola Sunset Cruise", "Lake Pichola", "Leisure")
            )
        )
    )

    override fun getInitialBookings(): List<BookingItem> = listOf(
        BookingItem(
            id = "bk_1",
            title = "DEL → KIX Roundtrip Flight",
            provider = "Sample Air • SG-402",
            category = BookingCategory.FLIGHTS,
            referenceCode = "SAMPLE-FLT-882",
            dateLabel = "Oct 12, 2026 • 08:30 AM",
            amountUsd = 740.0,
            statusLabel = "Sample Reserved",
            isUpcoming = true,
            details = "Sample prototype flight record. Terminal 3, 1 checked bag included."
        ),
        BookingItem(
            id = "bk_2",
            title = "Gion Ryokan Boutique Stay",
            provider = "Sample Stays",
            category = BookingCategory.HOTELS,
            referenceCode = "SAMPLE-HTL-319",
            dateLabel = "Oct 12 – Oct 18, 2026",
            amountUsd = 620.0,
            statusLabel = "Sample Confirmed",
            isUpcoming = true,
            details = "Sample prototype hotel reservation with breakfast."
        ),
        BookingItem(
            id = "bk_3",
            title = "Tokyo → Kyoto Shinkansen",
            provider = "Sample Rail",
            category = BookingCategory.TRAINS,
            referenceCode = "SAMPLE-TRN-104",
            dateLabel = "Oct 12, 2026 • 01:15 PM",
            amountUsd = 135.0,
            statusLabel = "Sample Ticket",
            isUpcoming = true,
            details = "Sample reserved window seat."
        ),
        BookingItem(
            id = "bk_4",
            title = "Airport Express Coach",
            provider = "Sample Transit",
            category = BookingCategory.BUSES,
            referenceCode = "SAMPLE-BUS-211",
            dateLabel = "Aug 14, 2026",
            amountUsd = 28.0,
            statusLabel = "Sample Completed",
            isUpcoming = false,
            details = "Past sample airport shuttle."
        ),
        BookingItem(
            id = "bk_5",
            title = "Alpine Compact Hybrid",
            provider = "Sample Rentals",
            category = BookingCategory.CARS,
            referenceCode = "SAMPLE-CAR-509",
            dateLabel = "Jul 02, 2026",
            amountUsd = 190.0,
            statusLabel = "Sample Completed",
            isUpcoming = false,
            details = "Past sample car rental."
        ),
        BookingItem(
            id = "bk_6",
            title = "Arashiyama Tea & Boat Tour",
            provider = "Sample Experiences",
            category = BookingCategory.ACTIVITIES,
            referenceCode = "SAMPLE-ACT-774",
            dateLabel = "Oct 14, 2026 • 10:30 AM",
            amountUsd = 65.0,
            statusLabel = "Sample Planned",
            isUpcoming = true,
            details = "Sample guided cultural experience."
        ),
        BookingItem(
            id = "bk_7",
            title = "Santorini 5-Day Island Package",
            provider = "Sample Holidays",
            category = BookingCategory.PACKAGES,
            referenceCode = "SAMPLE-PKG-901",
            dateLabel = "May 18, 2026",
            amountUsd = 1480.0,
            statusLabel = "Sample Completed",
            isUpcoming = false,
            details = "Past sample flight + villa package."
        )
    )

    override fun getInitialGroups(): List<TravelGroup> = listOf(
        TravelGroup(
            id = "grp_1",
            name = "Kyoto Explorers",
            destination = "Kyoto, Japan",
            description = "Coordinating shared stays, rail passes, and group dining.",
            members = listOf(
                GroupMember("gm_1", "Aarav", "Organizer", isCurrentUser = true),
                GroupMember("gm_2", "Maya", "Food & Culture"),
                GroupMember("gm_3", "Liam", "Transit & Stays")
            ),
            sharedActivities = listOf(
                "Fushimi Inari Sunrise Walk",
                "Nishiki Market Street Food",
                "Gion Evening Stroll"
            )
        )
    )

    override fun getInitialExpenses(): List<ExpenseItem> = listOf(
        ExpenseItem(
            id = "exp_1",
            title = "Gion Boutique Stay Deposit",
            category = "Stay",
            amountUsd = 600.0,
            paidBy = "Aarav",
            splitType = ExpenseSplitType.EQUAL,
            dateLabel = "Oct 12"
        ),
        ExpenseItem(
            id = "exp_2",
            title = "Shinkansen Rail Passes",
            category = "Transport",
            amountUsd = 300.0,
            paidBy = "Maya",
            splitType = ExpenseSplitType.EQUAL,
            dateLabel = "Oct 12"
        ),
        ExpenseItem(
            id = "exp_3",
            title = "Welcome Kaiseki Dinner",
            category = "Food",
            amountUsd = 180.0,
            paidBy = "Liam",
            splitType = ExpenseSplitType.EQUAL,
            dateLabel = "Oct 13"
        )
    )

    override fun getInitialSafetyContacts(): List<SafetyContact> = listOf(
        SafetyContact("sc_1", "Rohan Mehta", "Brother", "+91 98200 11223"),
        SafetyContact("sc_2", "Ananya Sharma", "Emergency Contact", "+91 98111 44556")
    )

    override fun getInitialSafetyCheckIns(): List<SafetyCheckIn> = listOf(
        SafetyCheckIn("chk_1", "Sample check-in logged at Home Base", "Today, 09:00 AM", isSimulatedSos = false)
    )

    override fun getInitialNotifications(): List<AppNotification> = listOf(
        AppNotification(
            id = "nt_1",
            title = "Sample Flight Reminder",
            body = "DEL → KIX sample departure is scheduled for Oct 12 at 08:30 AM.",
            category = NotificationCategory.BOOKING,
            timestamp = "15m ago",
            isRead = false
        ),
        AppNotification(
            id = "nt_2",
            title = "Group Expense Added",
            body = "Maya logged $300.00 for Shinkansen Rail Passes (Equal Split).",
            category = NotificationCategory.EXPENSE,
            timestamp = "1h ago",
            isRead = false
        ),
        AppNotification(
            id = "nt_3",
            title = "Autumn in Kyoto",
            body = "Your upcoming trip starts in 4 days. Review your day-wise itinerary.",
            category = NotificationCategory.TRIP,
            timestamp = "Yesterday",
            isRead = true
        )
    )

    override fun getInitialProfile(): UserProfile = UserProfile(
        name = "Aarav Mehta",
        email = "aarav@safargo.demo",
        homeCity = "Mumbai, India",
        travelStyle = "Culture & Scenic Rail",
        language = "English",
        notificationsEnabled = true,
        locationSharingEnabled = false,
        themeMode = com.example.travelgenie.data.model.AppThemeMode.SYSTEM
    )
}
