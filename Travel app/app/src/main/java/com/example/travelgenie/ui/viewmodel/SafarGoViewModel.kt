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
import com.example.travelgenie.data.repository.AuthRepository
import com.example.travelgenie.data.repository.AuthUser
import com.example.travelgenie.data.repository.FirebaseAuthRepository
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import com.example.travelgenie.data.repository.FirestoreRepository
import com.example.travelgenie.data.repository.PrototypeSafarGoRepository
import com.example.travelgenie.data.repository.SafarGoRepository

class SafarGoViewModel(
    private val repository: SafarGoRepository = PrototypeSafarGoRepository(),
    private val authRepository: AuthRepository? = createDefaultAuthRepository(),
    private val firestoreRepository: FirestoreRepository? = createDefaultFirestoreRepository()
) : ViewModel() {

    private val _isAuthenticated = MutableLiveData(false)
    val isAuthenticated: LiveData<Boolean> = _isAuthenticated

    private val _authLoading = MutableLiveData(false)
    val authLoading: LiveData<Boolean> = _authLoading

    private val _authError = MutableLiveData<String?>(null)
    val authError: LiveData<String?> = _authError

    private val _authStatusMessage = MutableLiveData<String?>(null)
    val authStatusMessage: LiveData<String?> = _authStatusMessage

    private val _isSyncingProfile = MutableLiveData(false)
    val isSyncingProfile: LiveData<Boolean> = _isSyncingProfile

    private val _profileSyncMessage = MutableLiveData<String?>(null)
    val profileSyncMessage: LiveData<String?> = _profileSyncMessage

    private val _currentUserUid = MutableLiveData<String?>(null)
    val currentUserUid: LiveData<String?> = _currentUserUid

    private val _isEmailVerified = MutableLiveData(false)
    val isEmailVerified: LiveData<Boolean> = _isEmailVerified

    private val _usingLiveDestinations = MutableLiveData(false)
    val usingLiveDestinations: LiveData<Boolean> = _usingLiveDestinations

    private var activeUid: String? = null
    private var authListenerRemover: (() -> Unit)? = null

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

    init {
        authListenerRemover = authRepository?.addAuthStateListener { user ->
            handleAuthStateChanged(user)
        }
    }

    override fun onCleared() {
        super.onCleared()
        authListenerRemover?.invoke()
        authListenerRemover = null
    }

    private fun handleAuthStateChanged(user: AuthUser?) {
        if (user == null) {
            activeUid = null
            _currentUserUid.value = null
            _isAuthenticated.value = false
            _isEmailVerified.value = false
            _profile.value = repository.getInitialProfile()
            _trips.value = repository.getInitialTrips()
            _notifications.value = repository.getInitialNotifications()
            _profileSyncMessage.value = null
            _isSyncingProfile.value = false
            return
        }

        val uidChanged = activeUid != user.uid
        activeUid = user.uid
        _currentUserUid.value = user.uid
        _isEmailVerified.value = user.isEmailVerified
        _isAuthenticated.value = true

        val current = _profile.value ?: repository.getInitialProfile()
        _profile.value = current.copy(
            name = user.displayName.ifBlank { current.name },
            email = user.email.ifBlank { current.email }
        )

        if (uidChanged) {
            syncUserDataFromFirestore(user)
        }
    }

    private fun syncUserDataFromFirestore(user: AuthUser) {
        val fs = firestoreRepository ?: return
        val uid = user.uid
        _isSyncingProfile.value = true
        _profileSyncMessage.value = null

        fs.fetchUserProfile(
            uid = uid,
            fallbackName = user.displayName,
            fallbackEmail = user.email,
            onSuccess = { loaded ->
                if (activeUid != uid) return@fetchUserProfile
                _profile.value = loaded
                _isSyncingProfile.value = false
            },
            onError = { err ->
                if (activeUid != uid) return@fetchUserProfile
                _isSyncingProfile.value = false
                _profileSyncMessage.value = err
            }
        )

        fs.fetchPublishedDestinations(
            onSuccess = { remoteDestinations ->
                if (activeUid != uid) return@fetchPublishedDestinations
                if (remoteDestinations.isNotEmpty()) {
                    _destinations.value = remoteDestinations
                    _usingLiveDestinations.value = true
                }
            },
            onError = {
                // Keep local fallback destinations if published query fails or is offline.
            }
        )

        fs.fetchUserTrips(
            uid = uid,
            onSuccess = { remoteTrips ->
                if (activeUid != uid) return@fetchUserTrips
                if (remoteTrips.isNotEmpty()) {
                    _trips.value = remoteTrips
                    _selectedTripId.value = remoteTrips.first().id
                }
            },
            onError = {
                // Keep local prototype trips when no cloud trips exist or offline.
            }
        )

        fs.fetchUserNotifications(
            uid = uid,
            onSuccess = { remoteNotifications ->
                if (activeUid != uid) return@fetchUserNotifications
                if (remoteNotifications.isNotEmpty()) {
                    _notifications.value = remoteNotifications
                }
            },
            onError = {
                // Keep local fallback notifications if unavailable.
            }
        )
    }

    fun clearAuthMessages() {
        _authError.value = null
        _authStatusMessage.value = null
    }

    fun signInWithFirebase(email: String, password: String) {
        val auth = authRepository
        if (auth == null) {
            _authError.value = "Firebase Authentication is not initialized."
            return
        }
        _authLoading.value = true
        _authError.value = null
        _authStatusMessage.value = null

        auth.signIn(
            email = email,
            password = password,
            onSuccess = { user ->
                _authLoading.value = false
                handleAuthStateChanged(user)
            },
            onError = { err ->
                _authLoading.value = false
                _authError.value = err
            }
        )
    }

    fun registerWithFirebase(
        fullName: String,
        email: String,
        password: String,
        onRegistered: () -> Unit = {}
    ) {
        val auth = authRepository
        if (auth == null) {
            _authError.value = "Firebase Authentication is not initialized."
            return
        }
        _authLoading.value = true
        _authError.value = null
        _authStatusMessage.value = null

        auth.signUp(
            fullName = fullName,
            email = email,
            password = password,
            onSuccess = { user ->
                _authLoading.value = false
                val current = _profile.value ?: repository.getInitialProfile()
                _profile.value = current.copy(
                    name = fullName.trim().ifEmpty { user.displayName },
                    email = user.email.ifEmpty { email.trim() }
                )
                onRegistered()
            },
            onError = { err ->
                _authLoading.value = false
                _authError.value = err
            }
        )
    }

    fun sendPasswordReset(email: String) {
        val auth = authRepository
        if (auth == null) {
            _authError.value = "Firebase Authentication is not initialized."
            return
        }
        _authLoading.value = true
        _authError.value = null
        _authStatusMessage.value = null

        auth.sendPasswordReset(
            email = email,
            onSuccess = {
                _authLoading.value = false
                _authStatusMessage.value = "Password reset email sent to ${email.trim()}."
            },
            onError = { err ->
                _authLoading.value = false
                _authError.value = err
            }
        )
    }

    fun sendEmailVerification() {
        val auth = authRepository ?: return
        auth.sendEmailVerification(
            onSuccess = {
                _authStatusMessage.value = "Verification email sent. Please check your inbox."
            },
            onError = { err ->
                _authError.value = err
            }
        )
    }

    // Auth / Onboarding
    fun completePrototypeLogin(name: String, email: String) {
        val current = _profile.value ?: repository.getInitialProfile()
        _profile.value = current.copy(
            name = name.trim().ifEmpty { current.name },
            email = email.trim().ifEmpty { current.email }
        )
        _isAuthenticated.value = true
    }

    fun signOut() {
        authRepository?.signOut()
        handleAuthStateChanged(null)
    }

    fun signOutPrototype() {
        signOut()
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
            activeUid?.let { uid ->
                firestoreRepository?.createTrip(
                    uid = uid,
                    trip = created,
                    onSuccess = {},
                    onError = {}
                )
            }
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
        if (activeUid != null) {
            firestoreRepository?.markNotificationRead(id, onSuccess = {}, onError = {})
        }
    }

    fun markAllNotificationsRead() {
        val list = _notifications.value.orEmpty()
        _notifications.value = list.map { it.copy(isRead = true) }
        if (activeUid != null) {
            list.filter { !it.isRead }.forEach { item ->
                firestoreRepository?.markNotificationRead(item.id, onSuccess = {}, onError = {})
            }
        }
    }

    // Profile & Settings
    fun updateProfile(
        name: String,
        homeCity: String,
        travelStyle: String,
        language: String
    ) {
        val current = _profile.value ?: return
        val updated = current.copy(
            name = name.trim().ifEmpty { current.name },
            homeCity = homeCity.trim().ifEmpty { current.homeCity },
            travelStyle = travelStyle.trim().ifEmpty { current.travelStyle },
            language = language.trim().ifEmpty { current.language }
        )
        _profile.value = updated
        persistProfileToFirebase(updated, syncDisplayName = true)
    }

    fun setNotificationsEnabled(enabled: Boolean) {
        val updated = _profile.value?.copy(notificationsEnabled = enabled) ?: return
        _profile.value = updated
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setLocationSharingEnabled(enabled: Boolean) {
        val updated = _profile.value?.copy(locationSharingEnabled = enabled) ?: return
        _profile.value = updated
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setThemeMode(mode: AppThemeMode) {
        val updated = _profile.value?.copy(themeMode = mode) ?: return
        _profile.value = updated
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    private fun persistProfileToFirebase(updated: UserProfile, syncDisplayName: Boolean) {
        val uid = activeUid ?: return
        if (syncDisplayName) {
            authRepository?.updateDisplayName(updated.name, onSuccess = {}, onError = {})
        }
        _isSyncingProfile.value = true
        _profileSyncMessage.value = null
        firestoreRepository?.saveUserProfile(
            uid = uid,
            profile = updated,
            onSuccess = {
                if (activeUid != uid) return@saveUserProfile
                _isSyncingProfile.value = false
                _profileSyncMessage.value = "Profile saved to SafarGo cloud."
            },
            onError = { err ->
                if (activeUid != uid) return@saveUserProfile
                _isSyncingProfile.value = false
                _profileSyncMessage.value = err
            }
        )
    }

    companion object {
        private fun createDefaultAuthRepository(): AuthRepository? {
            return try {
                FirebaseAuthRepository()
            } catch (_: IllegalStateException) {
                null
            }
        }

        private fun createDefaultFirestoreRepository(): FirestoreRepository? {
            return try {
                FirebaseFirestoreRepository()
            } catch (_: IllegalStateException) {
                null
            }
        }
    }
}
