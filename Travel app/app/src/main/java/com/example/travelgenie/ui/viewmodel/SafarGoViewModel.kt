package com.example.travelgenie.ui.viewmodel

import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.ViewModel
import com.example.travelgenie.data.model.AiChatMessage
import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.BookingCategory
import com.example.travelgenie.data.model.BookingItem
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.GroupMember
import com.example.travelgenie.data.model.ItineraryActivity
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.model.SafetyCheckIn
import com.example.travelgenie.data.model.SafetyContact
import com.example.travelgenie.data.model.SettlementSummary
import com.example.travelgenie.data.model.TravelGroup
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.model.UserProfile
import com.example.travelgenie.data.repository.PrototypeSafarGoRepository
import com.example.travelgenie.data.repository.SafarGoRepository

class SafarGoViewModel(
    private val repository: SafarGoRepository = PrototypeSafarGoRepository()
) : ViewModel() {

    private val _isAuthenticated = MutableLiveData(false)
    val isAuthenticated: LiveData<Boolean> = _isAuthenticated

    private val _profile = MutableLiveData(repository.getInitialProfile())
    val profile: LiveData<UserProfile> = _profile

    private val _destinations = MutableLiveData(repository.getInitialDestinations())
    val destinations: LiveData<List<SafarDestination>> = _destinations

    private val _trips = MutableLiveData(repository.getInitialTrips())
    val trips: LiveData<List<Trip>> = _trips

    private val _bookings = MutableLiveData(repository.getInitialBookings())
    val bookings: LiveData<List<BookingItem>> = _bookings

    private val _groups = MutableLiveData(repository.getInitialGroups())
    val groups: LiveData<List<TravelGroup>> = _groups

    private val _expenses = MutableLiveData(repository.getInitialExpenses())
    val expenses: LiveData<List<ExpenseItem>> = _expenses

    private val _safetyContacts = MutableLiveData(repository.getInitialSafetyContacts())
    val safetyContacts: LiveData<List<SafetyContact>> = _safetyContacts

    private val _safetyCheckIns = MutableLiveData(repository.getInitialSafetyCheckIns())
    val safetyCheckIns: LiveData<List<SafetyCheckIn>> = _safetyCheckIns

    private val _notifications = MutableLiveData(repository.getInitialNotifications())
    val notifications: LiveData<List<AppNotification>> = _notifications

    private val _aiMessages = MutableLiveData(
        listOf(
            AiChatMessage(
                id = "ai_welcome",
                isUser = false,
                text = "Welcome to SafarGo AI Travel Assistant (Simulated Prototype). Ask for a 3-day itinerary, budget tips, or destination ideas.",
                timestamp = "Now"
            )
        )
    )
    val aiMessages: LiveData<List<AiChatMessage>> = _aiMessages

    private val _selectedTripId = MutableLiveData<String?>("trip_1")
    val selectedTripId: LiveData<String?> = _selectedTripId

    private val _selectedDestinationId = MutableLiveData<String?>("dest_kyoto")
    val selectedDestinationId: LiveData<String?> = _selectedDestinationId

    private val _exploreQuery = MutableLiveData("")
    val exploreQuery: LiveData<String> = _exploreQuery

    private val _exploreCategory = MutableLiveData("All")
    val exploreCategory: LiveData<String> = _exploreCategory

    // Auth / Onboarding (Local Prototype)
    fun completePrototypeLogin(name: String, email: String) {
        val current = _profile.value ?: repository.getInitialProfile()
        _profile.value = current.copy(
            name = name.trim().ifEmpty { current.name },
            email = email.trim().ifEmpty { current.email }
        )
        _isAuthenticated.value = true
    }

    fun signOutPrototype() {
        _isAuthenticated.value = false
    }

    // Explore & Destinations
    fun setExploreQuery(query: String) {
        _exploreQuery.value = query
    }

    fun setExploreCategory(category: String) {
        _exploreCategory.value = category
    }

    fun selectDestination(id: String) {
        _selectedDestinationId.value = id
    }

    fun toggleDestinationSaved(id: String) {
        _destinations.value = _destinations.value.orEmpty().map {
            if (it.id == id) it.copy(isSaved = !it.isSaved) else it
        }
    }

    fun addDestinationToTrips(dest: SafarDestination) {
        val newTrip = Trip(
            id = "trip_${System.currentTimeMillis()}",
            name = "${dest.location} Getaway",
            destination = "${dest.location}, ${dest.country}",
            startDate = "2026-11-10",
            endDate = "2026-11-15",
            travelersCount = 2,
            budgetUsd = dest.estimatedBudgetUsd.toDouble(),
            category = dest.category,
            status = TripStatus.PLANNING,
            notes = "Added from Explore (${dest.title}).",
            members = listOf(_profile.value?.name ?: "You"),
            activities = dest.highlights.mapIndexed { idx, h ->
                ItineraryActivity(
                    id = "act_${System.currentTimeMillis()}_$idx",
                    dayNumber = idx + 1,
                    timeLabel = "10:00 AM",
                    title = h,
                    location = dest.location,
                    category = dest.category
                )
            }
        )
        _trips.value = listOf(newTrip) + _trips.value.orEmpty()
        _selectedTripId.value = newTrip.id
    }

    // Trips & Itinerary
    fun selectTrip(tripId: String) {
        _selectedTripId.value = tripId
    }

    fun saveTrip(
        editingId: String?,
        name: String,
        destination: String,
        startDate: String,
        endDate: String,
        travelersCount: Int,
        budgetUsd: Double,
        category: String,
        status: TripStatus,
        notes: String
    ) {
        val list = _trips.value.orEmpty()
        if (editingId == null) {
            val created = Trip(
                id = "trip_${System.currentTimeMillis()}",
                name = name.trim(),
                destination = destination.trim(),
                startDate = startDate.trim(),
                endDate = endDate.trim(),
                travelersCount = travelersCount.coerceAtLeast(1),
                budgetUsd = budgetUsd.coerceAtLeast(0.0),
                category = category.trim().ifEmpty { "Leisure" },
                status = status,
                notes = notes.trim(),
                members = listOf(_profile.value?.name ?: "You"),
                activities = emptyList()
            )
            _trips.value = listOf(created) + list
            _selectedTripId.value = created.id
        } else {
            _trips.value = list.map {
                if (it.id == editingId) {
                    it.copy(
                        name = name.trim(),
                        destination = destination.trim(),
                        startDate = startDate.trim(),
                        endDate = endDate.trim(),
                        travelersCount = travelersCount.coerceAtLeast(1),
                        budgetUsd = budgetUsd.coerceAtLeast(0.0),
                        category = category.trim().ifEmpty { "Leisure" },
                        status = status,
                        notes = notes.trim()
                    )
                } else it
            }
        }
    }

    fun addOrUpdateItineraryActivity(
        tripId: String,
        activityId: String?,
        dayNumber: Int,
        timeLabel: String,
        title: String,
        location: String,
        category: String
    ) {
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else {
                val updated = if (activityId == null) {
                    trip.activities + ItineraryActivity(
                        id = "act_${System.currentTimeMillis()}",
                        dayNumber = dayNumber.coerceAtLeast(1),
                        timeLabel = timeLabel.trim().ifEmpty { "09:00 AM" },
                        title = title.trim(),
                        location = location.trim(),
                        category = category.trim().ifEmpty { "Sightseeing" }
                    )
                } else {
                    trip.activities.map { act ->
                        if (act.id == activityId) {
                            act.copy(
                                dayNumber = dayNumber.coerceAtLeast(1),
                                timeLabel = timeLabel.trim(),
                                title = title.trim(),
                                location = location.trim(),
                                category = category.trim()
                            )
                        } else act
                    }
                }
                trip.copy(activities = updated.sortedBy { it.dayNumber })
            }
        }
    }

    // Group Travel
    fun createGroup(name: String, destination: String, description: String) {
        val me = _profile.value?.name ?: "You"
        val group = TravelGroup(
            id = "grp_${System.currentTimeMillis()}",
            name = name.trim(),
            destination = destination.trim(),
            description = description.trim(),
            members = listOf(GroupMember("gm_${System.currentTimeMillis()}", me, "Organizer", true)),
            sharedActivities = listOf("Kickoff Trip Planning")
        )
        _groups.value = listOf(group) + _groups.value.orEmpty()
    }

    fun addMemberToFirstGroup(memberName: String, role: String) {
        val groups = _groups.value.orEmpty()
        if (groups.isEmpty()) return
        val first = groups.first()
        val updated = first.copy(
            members = first.members + GroupMember(
                id = "gm_${System.currentTimeMillis()}",
                name = memberName.trim(),
                role = role.trim().ifEmpty { "Traveler" }
            )
        )
        _groups.value = listOf(updated) + groups.drop(1)
    }

    // Budget & Expenses
    fun saveExpense(
        editingId: String?,
        title: String,
        category: String,
        amountUsd: Double,
        paidBy: String,
        splitType: ExpenseSplitType,
        customShares: Map<String, Double> = emptyMap()
    ) {
        val list = _expenses.value.orEmpty()
        if (editingId == null) {
            val item = ExpenseItem(
                id = "exp_${System.currentTimeMillis()}",
                title = title.trim(),
                category = category.trim().ifEmpty { "General" },
                amountUsd = amountUsd.coerceAtLeast(0.0),
                paidBy = paidBy.trim().ifEmpty { "Aarav" },
                splitType = splitType,
                customShares = customShares,
                dateLabel = "Today"
            )
            _expenses.value = listOf(item) + list
        } else {
            _expenses.value = list.map {
                if (it.id == editingId) {
                    it.copy(
                        title = title.trim(),
                        category = category.trim(),
                        amountUsd = amountUsd.coerceAtLeast(0.0),
                        paidBy = paidBy.trim(),
                        splitType = splitType,
                        customShares = customShares
                    )
                } else it
            }
        }
    }

    fun computeSettlements(): List<SettlementSummary> {
        val members = _groups.value.orEmpty().firstOrNull()?.members?.map { it.name }
            ?: listOf("Aarav", "Maya", "Liam")
        if (members.isEmpty()) return emptyList()

        val balances = members.associateWith { 0.0 }.toMutableMap()
        _expenses.value.orEmpty().forEach { exp ->
            balances[exp.paidBy] = (balances[exp.paidBy] ?: 0.0) + exp.amountUsd
            if (exp.splitType == ExpenseSplitType.CUSTOM && exp.customShares.isNotEmpty()) {
                exp.customShares.forEach { (name, share) ->
                    balances[name] = (balances[name] ?: 0.0) - share
                }
            } else {
                val perPerson = exp.amountUsd / members.size
                members.forEach { m ->
                    balances[m] = (balances[m] ?: 0.0) - perPerson
                }
            }
        }
        return balances.map { (name, net) -> SettlementSummary(name, net) }
    }

    // AI Travel Assistant (Simulated Prototype)
    fun sendAiPrompt(promptText: String, destinationHint: String = "Kyoto", days: Int = 3) {
        val userMsg = AiChatMessage(
            id = "msg_${System.currentTimeMillis()}_u",
            isUser = true,
            text = promptText.trim(),
            timestamp = "Now"
        )
        val preview = listOf(
            "Day 1: Arrival, neighborhood walk & local dining in $destinationHint",
            "Day 2: Iconic landmarks, cultural workshop & scenic sunset spot",
            "Day 3: Morning market, hidden cafe & relaxed departure prep"
        ).take(days.coerceIn(1, 3))

        val botMsg = AiChatMessage(
            id = "msg_${System.currentTimeMillis()}_b",
            isUser = false,
            text = "Simulated Prototype Response (No live AI API): Here is a sample $days-day plan for $destinationHint tailored to your request.",
            timestamp = "Now",
            itineraryPreview = preview
        )
        _aiMessages.value = _aiMessages.value.orEmpty() + listOf(userMsg, botMsg)
    }

    // Safety & Emergency (Honest Prototype Simulation)
    fun addSafetyContact(name: String, relation: String, phone: String) {
        val contact = SafetyContact(
            id = "sc_${System.currentTimeMillis()}",
            name = name.trim(),
            relation = relation.trim().ifEmpty { "Contact" },
            phone = phone.trim()
        )
        _safetyContacts.value = listOf(contact) + _safetyContacts.value.orEmpty()
    }

    fun logSimulatedCheckIn(isSos: Boolean) {
        val entry = SafetyCheckIn(
            id = "chk_${System.currentTimeMillis()}",
            message = if (isSos) {
                "Simulated SOS triggered locally — no real SMS, call, or GPS transmission was sent."
            } else {
                "Local prototype safety check-in recorded on device."
            },
            timestamp = "Just now",
            isSimulatedSos = isSos
        )
        _safetyCheckIns.value = listOf(entry) + _safetyCheckIns.value.orEmpty()
    }

    // Notifications
    fun markNotificationRead(id: String) {
        _notifications.value = _notifications.value.orEmpty().map {
            if (it.id == id) it.copy(isRead = true) else it
        }
    }

    fun markAllNotificationsRead() {
        _notifications.value = _notifications.value.orEmpty().map { it.copy(isRead = true) }
    }

    // Profile & Settings
    fun updateProfile(
        name: String,
        homeCity: String,
        travelStyle: String,
        language: String
    ) {
        val current = _profile.value ?: return
        _profile.value = current.copy(
            name = name.trim().ifEmpty { current.name },
            homeCity = homeCity.trim().ifEmpty { current.homeCity },
            travelStyle = travelStyle.trim().ifEmpty { current.travelStyle },
            language = language.trim().ifEmpty { current.language }
        )
    }

    fun setNotificationsEnabled(enabled: Boolean) {
        _profile.value = _profile.value?.copy(notificationsEnabled = enabled)
    }

    fun setLocationSharingEnabled(enabled: Boolean) {
        _profile.value = _profile.value?.copy(locationSharingEnabled = enabled)
    }

    fun setThemeMode(mode: AppThemeMode) {
        _profile.value = _profile.value?.copy(themeMode = mode)
    }
}
