package com.example.travelgenie.ui.viewmodel

import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.ViewModel
import com.example.travelgenie.data.booking.BookingCatalog
import com.example.travelgenie.data.booking.BookingRequestStatus
import com.example.travelgenie.data.booking.HotelListing
import com.example.travelgenie.data.booking.PaymentStatus
import com.example.travelgenie.data.booking.RefundStatus
import com.example.travelgenie.data.booking.SyncState
import com.example.travelgenie.data.booking.TransportMode
import com.example.travelgenie.data.booking.TransportOption
import com.example.travelgenie.data.booking.UnifiedBookingRequest
import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.data.local.PreferencesStore
import com.example.travelgenie.data.model.AiChatMessage
import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.BookingCategory
import com.example.travelgenie.data.model.BookingItem
import com.example.travelgenie.data.model.BudgetCategory
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.GroupMember
import com.example.travelgenie.data.model.HolidayPackage
import com.example.travelgenie.data.model.ItineraryActivity
import com.example.travelgenie.data.model.PackageBookingRequest
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.data.model.PackingItem
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.model.SafetyCheckIn
import com.example.travelgenie.data.model.SafetyContact
import com.example.travelgenie.data.model.SettlementSummary
import com.example.travelgenie.data.model.TravelGroup
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripBudget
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
    private val firestoreRepository: FirestoreRepository? = createDefaultFirestoreRepository(),
    private var preferencesStore: PreferencesStore? = null
) : ViewModel() {

    private val _isAuthenticated = MutableLiveData(false)
    val isAuthenticated: LiveData<Boolean> = _isAuthenticated

    private val _authFlowPending = MutableLiveData(false)
    val authFlowPending: LiveData<Boolean> = _authFlowPending

    private val _onboardingCompleted = MutableLiveData(false)
    val onboardingCompleted: LiveData<Boolean> = _onboardingCompleted

    private val _isDeletingAccount = MutableLiveData(false)
    val isDeletingAccount: LiveData<Boolean> = _isDeletingAccount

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

    private val _profileSyncFailed = MutableLiveData(false)
    val profileSyncFailed: LiveData<Boolean> = _profileSyncFailed

    private val _currentUserUid = MutableLiveData<String?>(null)
    val currentUserUid: LiveData<String?> = _currentUserUid

    private val _isEmailVerified = MutableLiveData(false)
    val isEmailVerified: LiveData<Boolean> = _isEmailVerified

    private val _usingLiveDestinations = MutableLiveData(false)
    val usingLiveDestinations: LiveData<Boolean> = _usingLiveDestinations

    private val _isSyncingCatalog = MutableLiveData(false)
    val isSyncingCatalog: LiveData<Boolean> = _isSyncingCatalog

    private val _destinationsSyncError = MutableLiveData<String?>(null)
    val destinationsSyncError: LiveData<String?> = _destinationsSyncError

    private var activeUid: String? = null
    private var authListenerRemover: (() -> Unit)? = null

    private val _profile = MutableLiveData(repository.getInitialProfile())
    val profile: LiveData<UserProfile> = _profile

    private val _destinations = MutableLiveData(repository.getInitialDestinations())
    val destinations: LiveData<List<SafarDestination>> = _destinations

    private val _holidayPackages = MutableLiveData(repository.getInitialPackages())
    val holidayPackages: LiveData<List<HolidayPackage>> = _holidayPackages

    private val _packageRequests = MutableLiveData<List<PackageBookingRequest>>(emptyList())
    val packageRequests: LiveData<List<PackageBookingRequest>> = _packageRequests

    private val _recentlyViewedIds = MutableLiveData<List<String>>(emptyList())
    val recentlyViewedIds: LiveData<List<String>> = _recentlyViewedIds

    private val _recentSearches = MutableLiveData<List<String>>(emptyList())
    val recentSearches: LiveData<List<String>> = _recentSearches

    private val _trips = MutableLiveData(repository.getInitialTrips())
    val trips: LiveData<List<Trip>> = _trips

    private val _bookings = MutableLiveData(repository.getInitialBookings())
    val bookings: LiveData<List<BookingItem>> = _bookings

    private val _groups = MutableLiveData(repository.getInitialGroups())
    val groups: LiveData<List<TravelGroup>> = _groups

    private val _expenses = MutableLiveData(repository.getInitialExpenses())
    val expenses: LiveData<List<ExpenseItem>> = _expenses

    private val _tripBudgets = MutableLiveData<Map<String, TripBudget>>(emptyMap())
    val tripBudgets: LiveData<Map<String, TripBudget>> = _tripBudgets

    private val _selectedBudgetTripId = MutableLiveData<String?>("trip_1")
    val selectedBudgetTripId: LiveData<String?> = _selectedBudgetTripId

    private val _financeSyncMessage = MutableLiveData<String?>(null)
    val financeSyncMessage: LiveData<String?> = _financeSyncMessage

    private val _hotels = MutableLiveData(BookingCatalog.getHotels())
    val hotels: LiveData<List<HotelListing>> = _hotels

    private val _transportOptions = MutableLiveData(BookingCatalog.getTransportOptions())
    val transportOptions: LiveData<List<TransportOption>> = _transportOptions

    private val _selectedTransportMode = MutableLiveData<TransportMode?>(null)
    val selectedTransportMode: LiveData<TransportMode?> = _selectedTransportMode

    private val _bookingRequests = MutableLiveData<List<UnifiedBookingRequest>>(emptyList())
    val bookingRequests: LiveData<List<UnifiedBookingRequest>> = _bookingRequests

    private val financeLock = Any()
    private val bookingLock = Any()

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

    private val _selectedDestinationId = MutableLiveData<String?>("in_jaipur_amer")
    val selectedDestinationId: LiveData<String?> = _selectedDestinationId

    private val _selectedPackageCategory = MutableLiveData<PackageCategory?>(null)
    val selectedPackageCategory: LiveData<PackageCategory?> = _selectedPackageCategory

    private val _selectedPackageId = MutableLiveData<String?>(null)
    val selectedPackageId: LiveData<String?> = _selectedPackageId

    private val _exploreQuery = MutableLiveData("")
    val exploreQuery: LiveData<String> = _exploreQuery

    private val _exploreCategory = MutableLiveData("All")
    val exploreCategory: LiveData<String> = _exploreCategory

    private val _exploreState = MutableLiveData("All States")
    val exploreState: LiveData<String> = _exploreState

    private val _exploreDistrict = MutableLiveData("All Districts")
    val exploreDistrict: LiveData<String> = _exploreDistrict

    private val _exploreSort = MutableLiveData("Featured")
    val exploreSort: LiveData<String> = _exploreSort

    init {
        preferencesStore?.let { applyStoredGlobalPreferences(it) }
        authListenerRemover = authRepository?.addAuthStateListener { user ->
            handleAuthStateChanged(user)
        }
    }

    fun attachPreferencesStore(store: PreferencesStore) {
        if (preferencesStore != null) return
        preferencesStore = store
        applyStoredGlobalPreferences(store)
        val uid = activeUid
        if (uid != null) {
            val cached = store.loadUserProfile(
                uid = uid,
                fallbackEmail = _profile.value?.email.orEmpty(),
                fallbackName = _profile.value?.name.orEmpty()
            )
            if (cached != null) {
                _profile.value = cached.copy(
                    emailVerified = _isEmailVerified.value == true,
                    photoLocalPath = store.getAvatarPath(uid)
                )
            }
            applyLocalUserCollections(store, uid)
        }
    }

    private fun applyLocalUserCollections(store: PreferencesStore, uid: String) {
        val savedDestIds = store.getSavedDestinationIds(uid)
        val savedPkgIds = store.getSavedPackageIds(uid)
        _destinations.value = _destinations.value.orEmpty().map {
            it.copy(isSaved = it.id in savedDestIds)
        }
        _holidayPackages.value = _holidayPackages.value.orEmpty().map {
            it.copy(isSaved = it.id in savedPkgIds)
        }
        _recentlyViewedIds.value = store.getRecentlyViewedDestinationIds(uid)
        _recentSearches.value = store.getRecentSearches(uid)
    }

    private fun applyStoredGlobalPreferences(store: PreferencesStore) {
        _onboardingCompleted.value = store.isOnboardingCompleted()
        val storedTheme = store.getThemeMode()
        val current = _profile.value ?: repository.getInitialProfile()
        _profile.value = current.copy(themeMode = storedTheme)
    }

    fun markOnboardingCompleted() {
        _onboardingCompleted.value = true
        preferencesStore?.setOnboardingCompleted(true)
    }

    fun completeAuthFlow() {
        _authFlowPending.value = false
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
            _authFlowPending.value = false
            _isEmailVerified.value = false
            val globalTheme = preferencesStore?.getThemeMode() ?: AppThemeMode.SYSTEM
            _profile.value = repository.getInitialProfile().copy(themeMode = globalTheme)
            _trips.value = repository.getInitialTrips()
            _notifications.value = repository.getInitialNotifications()
            _recentlyViewedIds.value = emptyList()
            _recentSearches.value = emptyList()
            _destinations.value = repository.getInitialDestinations()
            _holidayPackages.value = repository.getInitialPackages()
            _packageRequests.value = emptyList()
            _usingLiveDestinations.value = false
            _destinationsSyncError.value = null
            _profileSyncMessage.value = null
            _profileSyncFailed.value = false
            _isSyncingProfile.value = false
            return
        }

        val uidChanged = activeUid != user.uid
        activeUid = user.uid
        _currentUserUid.value = user.uid
        _isEmailVerified.value = user.isEmailVerified
        _isAuthenticated.value = true

        val cached = preferencesStore?.loadUserProfile(
            uid = user.uid,
            fallbackEmail = user.email,
            fallbackName = user.displayName
        )
        val base = cached ?: (_profile.value ?: repository.getInitialProfile())
        _profile.value = base.copy(
            name = user.displayName.ifBlank { base.name },
            email = user.email.ifBlank { base.email },
            emailVerified = user.isEmailVerified,
            photoLocalPath = preferencesStore?.getAvatarPath(user.uid) ?: base.photoLocalPath
        )

        preferencesStore?.let { applyLocalUserCollections(it, user.uid) }

        if (uidChanged) {
            syncUserDataFromFirestore(user)
        }
    }

    private fun syncUserDataFromFirestore(user: AuthUser) {
        val fs = firestoreRepository ?: return
        val uid = user.uid
        _isSyncingProfile.value = true
        _profileSyncMessage.value = null
        _profileSyncFailed.value = false

        fs.fetchUserProfile(
            uid = uid,
            fallbackName = user.displayName,
            fallbackEmail = user.email,
            onSuccess = { loaded ->
                if (activeUid != uid) return@fetchUserProfile
                val merged = loaded.copy(
                    emailVerified = _isEmailVerified.value == true,
                    photoLocalPath = preferencesStore?.getAvatarPath(uid)
                )
                _profile.value = merged
                preferencesStore?.saveUserProfile(uid, merged)
                _isSyncingProfile.value = false
                _profileSyncFailed.value = false
                _profileSyncMessage.value = "Synced with SafarGo cloud."
            },
            onError = { err ->
                if (activeUid != uid) return@fetchUserProfile
                _isSyncingProfile.value = false
                _profileSyncFailed.value = true
                _profileSyncMessage.value = "$err Showing cached data."
            }
        )

        fs.fetchPublishedDestinations(
            onSuccess = { remoteDestinations ->
                if (activeUid != uid) return@fetchPublishedDestinations
                _destinationsSyncError.value = null
                _isSyncingCatalog.value = false
                if (remoteDestinations.isNotEmpty()) {
                    val savedIds = preferencesStore?.getSavedDestinationIds(uid)
                        ?: _destinations.value.orEmpty().filter { it.isSaved }.map { it.id }.toSet()
                    _destinations.value = remoteDestinations.map {
                        it.copy(isSaved = it.id in savedIds)
                    }
                    _usingLiveDestinations.value = true
                }
            },
            onError = { err ->
                if (activeUid != uid) return@fetchPublishedDestinations
                _isSyncingCatalog.value = false
                _destinationsSyncError.value = "$err Showing offline curated India catalog."
            }
        )

        fs.fetchPublishedPackages(
            onSuccess = { remotePackages ->
                if (activeUid != uid) return@fetchPublishedPackages
                if (remotePackages.isNotEmpty()) {
                    val savedIds = preferencesStore?.getSavedPackageIds(uid)
                        ?: _holidayPackages.value.orEmpty().filter { it.isSaved }.map { it.id }.toSet()
                    _holidayPackages.value = remotePackages.map {
                        it.copy(isSaved = it.id in savedIds)
                    }
                }
            },
            onError = {
                // Keep offline curated demo packages when unavailable.
            }
        )

        fs.fetchUserFavorites(
            uid = uid,
            onSuccess = { destIds, pkgIds ->
                if (activeUid != uid) return@fetchUserFavorites
                val mergedDests = destIds + (preferencesStore?.getSavedDestinationIds(uid).orEmpty())
                val mergedPkgs = pkgIds + (preferencesStore?.getSavedPackageIds(uid).orEmpty())
                preferencesStore?.setSavedDestinationIds(uid, mergedDests)
                preferencesStore?.setSavedPackageIds(uid, mergedPkgs)
                _destinations.value = _destinations.value.orEmpty().map {
                    it.copy(isSaved = it.id in mergedDests)
                }
                _holidayPackages.value = _holidayPackages.value.orEmpty().map {
                    it.copy(isSaved = it.id in mergedPkgs)
                }
            },
            onError = {
                // Keep local saved items when offline.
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

        fs.fetchUserBudgets(
            uid = uid,
            onSuccess = { remoteBudgets ->
                if (activeUid != uid) return@fetchUserBudgets
                if (remoteBudgets.isNotEmpty()) {
                    _tripBudgets.value = remoteBudgets
                }
            },
            onError = {}
        )

        fs.fetchUserExpenses(
            uid = uid,
            onSuccess = { remoteExpenses ->
                if (activeUid != uid) return@fetchUserExpenses
                if (remoteExpenses.isNotEmpty()) {
                    _expenses.value = remoteExpenses
                }
            },
            onError = {}
        )

        fs.fetchUserBookingRequests(
            uid = uid,
            onSuccess = { remoteRequests ->
                if (activeUid != uid) return@fetchUserBookingRequests
                if (remoteRequests.isNotEmpty()) {
                    _bookingRequests.value = remoteRequests
                }
            },
            onError = {}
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
                _authFlowPending.value = false
                markOnboardingCompleted()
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
        _authFlowPending.value = true
        _authError.value = null
        _authStatusMessage.value = null

        auth.signUp(
            fullName = fullName,
            email = email,
            password = password,
            onSuccess = { user ->
                _authLoading.value = false
                markOnboardingCompleted()
                val newProfile = (_profile.value ?: repository.getInitialProfile()).copy(
                    name = fullName.trim().ifEmpty { user.displayName },
                    email = user.email.ifEmpty { email.trim() },
                    emailVerified = user.isEmailVerified,
                    updatedAtMs = System.currentTimeMillis()
                )
                activeUid = user.uid
                _currentUserUid.value = user.uid
                _isEmailVerified.value = user.isEmailVerified
                _isAuthenticated.value = true
                _profile.value = newProfile
                preferencesStore?.saveUserProfile(user.uid, newProfile)
                persistProfileToFirebase(newProfile, syncDisplayName = false)
                onRegistered()
            },
            onError = { err ->
                _authLoading.value = false
                _authFlowPending.value = false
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
        val auth = authRepository ?: run {
            _authError.value = "Firebase Authentication is not initialized."
            return
        }
        _authLoading.value = true
        _authError.value = null
        auth.sendEmailVerification(
            onSuccess = {
                _authLoading.value = false
                _authStatusMessage.value = "Verification email sent. Please check your inbox."
            },
            onError = { err ->
                _authLoading.value = false
                _authError.value = err
            }
        )
    }

    fun refreshEmailVerification(onResult: (Boolean) -> Unit = {}) {
        val auth = authRepository ?: run {
            _authError.value = "Firebase Authentication is not initialized."
            onResult(false)
            return
        }
        _authLoading.value = true
        _authError.value = null
        auth.reloadCurrentUser(
            onSuccess = { refreshed ->
                _authLoading.value = false
                _isEmailVerified.value = refreshed.isEmailVerified
                val current = _profile.value
                if (current != null) {
                    _profile.value = current.copy(emailVerified = refreshed.isEmailVerified)
                }
                _authStatusMessage.value = if (refreshed.isEmailVerified) {
                    "Email verified successfully."
                } else {
                    "Email not verified yet. Please open the link in your inbox and try again."
                }
                onResult(refreshed.isEmailVerified)
            },
            onError = { err ->
                _authLoading.value = false
                _authError.value = err
                onResult(false)
            }
        )
    }

    fun changePassword(
        currentPassword: String,
        newPassword: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val auth = authRepository ?: run {
            onError("Firebase Authentication is not initialized.")
            return
        }
        auth.reauthenticateAndUpdatePassword(currentPassword, newPassword, onSuccess, onError)
    }

    fun deleteAccount(
        currentPassword: String?,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val auth = authRepository ?: run {
            onError("Firebase Authentication is not initialized.")
            return
        }
        val uidToClear = activeUid
        _isDeletingAccount.value = true
        auth.deleteAccount(
            currentPassword = currentPassword,
            beforeDelete = { uid, onReady ->
                val fs = firestoreRepository
                if (fs != null) {
                    fs.redactUserProfileForDeletion(uid, onComplete = onReady)
                } else {
                    onReady()
                }
            },
            onSuccess = {
                _isDeletingAccount.value = false
                if (!uidToClear.isNullOrBlank()) {
                    preferencesStore?.clearUserData(uidToClear)
                }
                handleAuthStateChanged(null)
                onSuccess()
            },
            onError = { err ->
                _isDeletingAccount.value = false
                onError(err)
            }
        )
    }

    fun retryProfileSync() {
        val user = authRepository?.getCurrentUser() ?: return
        syncUserDataFromFirestore(user)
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

    fun setExploreState(state: String) {
        _exploreState.value = state
        _exploreDistrict.value = "All Districts"
    }

    fun setExploreDistrict(district: String) {
        _exploreDistrict.value = district
    }

    fun setExploreSort(sort: String) {
        _exploreSort.value = sort
    }

    fun resetExploreFilters() {
        _exploreQuery.value = ""
        _exploreCategory.value = "All"
        _exploreState.value = "All States"
        _exploreDistrict.value = "All Districts"
        _exploreSort.value = "Featured"
    }

    fun addRecentSearch(query: String) {
        val clean = query.trim()
        if (clean.length < 2) return
        val uid = activeUid
        if (!uid.isNullOrBlank() && preferencesStore != null) {
            preferencesStore?.pushRecentSearch(uid, clean)
            _recentSearches.value = preferencesStore?.getRecentSearches(uid).orEmpty()
        } else {
            val current = _recentSearches.value.orEmpty().filterNot { it.equals(clean, ignoreCase = true) }
            _recentSearches.value = (listOf(clean) + current).take(8)
        }
    }

    fun clearRecentSearches() {
        activeUid?.let { preferencesStore?.clearRecentSearches(it) }
        _recentSearches.value = emptyList()
    }

    fun retryCatalogSync() {
        val fs = firestoreRepository ?: return
        _isSyncingCatalog.value = true
        _destinationsSyncError.value = null
        fs.fetchPublishedDestinations(
            onSuccess = { remote ->
                _isSyncingCatalog.value = false
                if (remote.isNotEmpty()) {
                    val savedIds = _destinations.value.orEmpty().filter { it.isSaved }.map { it.id }.toSet()
                    _destinations.value = remote.map { it.copy(isSaved = it.id in savedIds) }
                    _usingLiveDestinations.value = true
                }
            },
            onError = { err ->
                _isSyncingCatalog.value = false
                _destinationsSyncError.value = "$err Showing offline curated India catalog."
            }
        )
        fs.fetchPublishedPackages(
            onSuccess = { remote ->
                if (remote.isNotEmpty()) {
                    val savedIds = _holidayPackages.value.orEmpty().filter { it.isSaved }.map { it.id }.toSet()
                    _holidayPackages.value = remote.map { it.copy(isSaved = it.id in savedIds) }
                }
            },
            onError = {}
        )
    }

    fun selectDestination(id: String) {
        _selectedDestinationId.value = id
        recordDestinationViewed(id)
    }

    fun recordDestinationViewed(id: String) {
        if (id.isBlank()) return
        val uid = activeUid
        if (!uid.isNullOrBlank() && preferencesStore != null) {
            preferencesStore?.pushRecentlyViewedDestinationId(uid, id)
            _recentlyViewedIds.value = preferencesStore?.getRecentlyViewedDestinationIds(uid).orEmpty()
        } else {
            val current = _recentlyViewedIds.value.orEmpty().filterNot { it == id }
            _recentlyViewedIds.value = (listOf(id) + current).take(10)
        }
    }

    fun toggleDestinationSaved(id: String) {
        var toggled: SafarDestination? = null
        val updatedList = _destinations.value.orEmpty().map {
            if (it.id == id) {
                val copy = it.copy(isSaved = !it.isSaved)
                toggled = copy
                copy
            } else it
        }
        _destinations.value = updatedList
        val target = toggled ?: return
        val uid = activeUid ?: return
        val savedIds = updatedList.filter { it.isSaved }.map { it.id }.toSet()
        preferencesStore?.setSavedDestinationIds(uid, savedIds)
        if (target.isSaved) {
            firestoreRepository?.saveFavorite(
                uid = uid,
                itemId = target.id,
                itemType = "destination",
                title = target.title,
                state = target.state,
                category = target.category,
                onSuccess = {},
                onError = {}
            )
        } else {
            firestoreRepository?.removeFavorite(uid, target.id, onSuccess = {}, onError = {})
        }
    }

    // Holiday Packages
    fun selectPackageCategory(category: PackageCategory?) {
        _selectedPackageCategory.value = category
    }

    fun selectPackage(packageId: String) {
        _selectedPackageId.value = packageId
    }

    fun togglePackageSaved(id: String) {
        var toggled: HolidayPackage? = null
        val updatedList = _holidayPackages.value.orEmpty().map {
            if (it.id == id) {
                val copy = it.copy(isSaved = !it.isSaved)
                toggled = copy
                copy
            } else it
        }
        _holidayPackages.value = updatedList
        val target = toggled ?: return
        val uid = activeUid ?: return
        val savedIds = updatedList.filter { it.isSaved }.map { it.id }.toSet()
        preferencesStore?.setSavedPackageIds(uid, savedIds)
        if (target.isSaved) {
            firestoreRepository?.saveFavorite(
                uid = uid,
                itemId = target.id,
                itemType = "package",
                title = target.title,
                state = target.state,
                category = target.category.label,
                onSuccess = {},
                onError = {}
            )
        } else {
            firestoreRepository?.removeFavorite(uid, target.id, onSuccess = {}, onError = {})
        }
    }

    fun submitPackageBookingRequest(
        pkg: HolidayPackage,
        preferredDate: String,
        travelersCount: Int,
        notes: String,
        onComplete: (Boolean, String) -> Unit = { _, _ -> }
    ) {
        val cleanCount = travelersCount.coerceIn(1, 20)
        val reqId = "pkgreq_${System.currentTimeMillis()}"
        val request = PackageBookingRequest(
            id = reqId,
            packageId = pkg.id,
            packageTitle = pkg.title,
            preferredDate = preferredDate.trim(),
            travelersCount = cleanCount,
            estimatedPriceInr = pkg.estimatedPriceInr * cleanCount,
            notes = notes.trim().take(500),
            status = "requested_demo",
            isDemoEstimate = true,
            createdAtMs = System.currentTimeMillis()
        )
        _packageRequests.value = listOf(request) + _packageRequests.value.orEmpty()

        val bookingEntry = BookingItem(
            id = reqId,
            title = pkg.title,
            provider = "SafarGo Demo Packages • ${pkg.state}",
            category = BookingCategory.PACKAGES,
            referenceCode = "DEMO-${pkg.id.takeLast(6).uppercase()}",
            dateLabel = preferredDate.trim().ifBlank { "Flexible date" } + " • $cleanCount traveler(s)",
            amountUsd = 0.0,
            statusLabel = "Requested (Demo)",
            isUpcoming = true,
            details = "Demo estimate: ₹${pkg.estimatedPriceInr * cleanCount} total (not a confirmed reservation or payment)."
        )
        _bookings.value = listOf(bookingEntry) + _bookings.value.orEmpty()

        val uid = activeUid
        val fs = firestoreRepository
        if (!uid.isNullOrBlank() && fs != null) {
            fs.submitPackageRequest(
                uid = uid,
                request = request,
                onSuccess = {
                    onComplete(true, "Package request saved to your account as a demo request (not a confirmed reservation).")
                },
                onError = { err ->
                    onComplete(true, "Saved locally in Bookings. Cloud sync pending: $err")
                }
            )
        } else {
            onComplete(true, "Saved in Bookings as a demo request (not a confirmed reservation).")
        }
    }

    /**
     * Deterministic rule-based recommendations based on profile travel style and home city.
     * Intentionally does NOT claim AI functionality.
     */
    fun getRecommendedDestinations(limit: Int = 5): List<SafarDestination> =
        computeRecommendations(
            destinations = _destinations.value.orEmpty(),
            travelStyle = _profile.value?.travelStyle.orEmpty(),
            homeCity = _profile.value?.homeCity.orEmpty(),
            limit = limit
        )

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
        notes: String,
        currency: String = "USD",
        budgetMinor: Long = 0L,
        accommodation: String = "",
        transportation: String = "",
        reminders: String = "",
        isDraft: Boolean = false
    ) {
        val list = _trips.value.orEmpty()
        val effectiveMinor = if (budgetMinor > 0L) budgetMinor else MoneyMath.doubleToMinorUnits(budgetUsd)
        val now = System.currentTimeMillis()
        if (editingId == null) {
            val created = Trip(
                id = "trip_$now",
                name = name.trim(),
                destination = destination.trim(),
                startDate = startDate.trim(),
                endDate = endDate.trim(),
                travelersCount = travelersCount.coerceAtLeast(1),
                budgetUsd = MoneyMath.minorToDouble(effectiveMinor),
                category = category.trim().ifEmpty { "Leisure" },
                status = status,
                notes = notes.trim(),
                members = listOf(_profile.value?.name ?: "You"),
                activities = emptyList(),
                currency = currency.trim().uppercase().ifEmpty { "USD" },
                budgetMinor = effectiveMinor,
                accommodation = accommodation.trim(),
                transportation = transportation.trim(),
                reminders = reminders.trim(),
                isDraft = isDraft,
                updatedAtMs = now
            )
            _trips.value = listOf(created) + list
            _selectedTripId.value = created.id
            _selectedBudgetTripId.value = created.id
            if (effectiveMinor > 0L) {
                saveTripBudget(created.id, created.currency, effectiveMinor, emptyMap())
            }
            activeUid?.let { uid ->
                firestoreRepository?.createTrip(
                    uid = uid,
                    trip = created,
                    onSuccess = {},
                    onError = {}
                )
            }
        } else {
            var updatedTrip: Trip? = null
            _trips.value = list.map {
                if (it.id == editingId) {
                    val copy = it.copy(
                        name = name.trim(),
                        destination = destination.trim(),
                        startDate = startDate.trim(),
                        endDate = endDate.trim(),
                        travelersCount = travelersCount.coerceAtLeast(1),
                        budgetUsd = MoneyMath.minorToDouble(effectiveMinor),
                        category = category.trim().ifEmpty { "Leisure" },
                        status = status,
                        notes = notes.trim(),
                        currency = currency.trim().uppercase().ifEmpty { it.currency },
                        budgetMinor = effectiveMinor,
                        accommodation = accommodation.trim(),
                        transportation = transportation.trim(),
                        reminders = reminders.trim(),
                        isDraft = isDraft,
                        updatedAtMs = now
                    )
                    updatedTrip = copy
                    copy
                } else it
            }
            updatedTrip?.let { trip ->
                activeUid?.let { uid ->
                    firestoreRepository?.updateTrip(uid, trip, onSuccess = {}, onError = {})
                }
            }
        }
    }

    fun updateTripStatus(tripId: String, status: TripStatus) {
        var changed: Trip? = null
        val now = System.currentTimeMillis()
        _trips.value = _trips.value.orEmpty().map {
            if (it.id == tripId) {
                val copy = it.copy(status = status, isDraft = false, updatedAtMs = now)
                changed = copy
                copy
            } else it
        }
        changed?.let { trip ->
            activeUid?.let { uid ->
                firestoreRepository?.updateTrip(uid, trip, onSuccess = {}, onError = {})
            }
        }
    }

    fun duplicateTrip(tripId: String, suffix: String = "(Copy)"): Trip? {
        val source = _trips.value.orEmpty().find { it.id == tripId } ?: return null
        val now = System.currentTimeMillis()
        val copy = source.copy(
            id = "trip_$now",
            name = "${source.name} $suffix".trim(),
            status = TripStatus.PLANNING,
            isDraft = true,
            activities = source.activities.mapIndexed { idx, act ->
                act.copy(id = "act_${now}_$idx")
            },
            packingList = source.packingList.mapIndexed { idx, item ->
                item.copy(id = "pack_${now}_$idx", isPacked = false)
            },
            updatedAtMs = now
        )
        _trips.value = listOf(copy) + _trips.value.orEmpty()
        _selectedTripId.value = copy.id
        activeUid?.let { uid ->
            firestoreRepository?.createTrip(uid, copy, onSuccess = {}, onError = {})
        }
        return copy
    }

    fun addPackingItem(tripId: String, label: String) {
        val clean = label.trim()
        if (clean.isEmpty()) return
        val newItem = PackingItem(id = "pack_${System.currentTimeMillis()}", label = clean, isPacked = false)
        _trips.value = _trips.value.orEmpty().map {
            if (it.id == tripId) it.copy(packingList = it.packingList + newItem, updatedAtMs = System.currentTimeMillis())
            else it
        }
    }

    fun togglePackingItem(tripId: String, itemId: String) {
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else trip.copy(
                packingList = trip.packingList.map { if (it.id == itemId) it.copy(isPacked = !it.isPacked) else it },
                updatedAtMs = System.currentTimeMillis()
            )
        }
    }

    fun deletePackingItem(tripId: String, itemId: String) {
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else trip.copy(
                packingList = trip.packingList.filterNot { it.id == itemId },
                updatedAtMs = System.currentTimeMillis()
            )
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
        var updatedTrip: Trip? = null
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else {
                val updated = if (activityId == null) {
                    val nextOrder = (trip.activities.maxOfOrNull { it.sortOrder } ?: trip.activities.size) + 1
                    trip.activities + ItineraryActivity(
                        id = "act_${System.currentTimeMillis()}",
                        dayNumber = dayNumber.coerceAtLeast(1),
                        timeLabel = timeLabel.trim().ifEmpty { "09:00 AM" },
                        title = title.trim(),
                        location = location.trim(),
                        category = category.trim().ifEmpty { "Sightseeing" },
                        sortOrder = nextOrder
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
                val copy = trip.copy(
                    activities = updated.sortedWith(compareBy({ it.dayNumber }, { it.sortOrder })),
                    updatedAtMs = System.currentTimeMillis()
                )
                updatedTrip = copy
                copy
            }
        }
        updatedTrip?.let { trip ->
            activeUid?.let { uid ->
                firestoreRepository?.updateTrip(uid, trip, onSuccess = {}, onError = {})
            }
        }
    }

    fun deleteItineraryActivity(tripId: String, activityId: String) {
        var updatedTrip: Trip? = null
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else {
                val copy = trip.copy(
                    activities = trip.activities.filterNot { it.id == activityId },
                    updatedAtMs = System.currentTimeMillis()
                )
                updatedTrip = copy
                copy
            }
        }
        updatedTrip?.let { trip ->
            activeUid?.let { uid ->
                firestoreRepository?.updateTrip(uid, trip, onSuccess = {}, onError = {})
            }
        }
    }

    fun moveItineraryActivity(tripId: String, activityId: String, direction: Int) {
        var updatedTrip: Trip? = null
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else {
                val list = trip.activities.toMutableList()
                val idx = list.indexOfFirst { it.id == activityId }
                val target = idx + direction
                if (idx >= 0 && target in list.indices) {
                    val temp = list[idx]
                    list[idx] = list[target]
                    list[target] = temp
                }
                val reindexed = list.mapIndexed { i, act -> act.copy(sortOrder = i) }
                val copy = trip.copy(activities = reindexed, updatedAtMs = System.currentTimeMillis())
                updatedTrip = copy
                copy
            }
        }
        updatedTrip?.let { trip ->
            activeUid?.let { uid ->
                firestoreRepository?.updateTrip(uid, trip, onSuccess = {}, onError = {})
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
    fun selectBudgetTrip(tripId: String?) {
        _selectedBudgetTripId.value = tripId
    }

    fun getBudgetForTrip(tripId: String): TripBudget {
        val existing = _tripBudgets.value.orEmpty()[tripId]
        if (existing != null) return existing
        val trip = _trips.value.orEmpty().find { it.id == tripId }
        val overall = trip?.effectiveBudgetMinor() ?: 0L
        val curr = trip?.currency ?: _profile.value?.preferredCurrency ?: "USD"
        return TripBudget(tripId = tripId, currency = curr, overallMinor = overall, allocations = emptyMap())
    }

    fun saveTripBudget(
        tripId: String,
        currency: String,
        overallMinor: Long,
        allocations: Map<String, Long>
    ) {
        val now = System.currentTimeMillis()
        val safeCurr = currency.trim().uppercase().take(3).ifEmpty { "INR" }
        val safeOverall = overallMinor.coerceAtLeast(0L)
        val safeAlloc = allocations.filterValues { it >= 0L }
        val budget = TripBudget(
            tripId = tripId,
            currency = safeCurr,
            overallMinor = safeOverall,
            allocations = safeAlloc,
            updatedAtMs = now
        )
        val map = _tripBudgets.value.orEmpty().toMutableMap()
        map[tripId] = budget
        _tripBudgets.value = map

        // Keep Trip.budgetMinor and currency aligned
        _trips.value = _trips.value.orEmpty().map {
            if (it.id == tripId) {
                it.copy(
                    currency = safeCurr,
                    budgetMinor = safeOverall,
                    budgetUsd = MoneyMath.minorToDouble(safeOverall),
                    updatedAtMs = now
                )
            } else it
        }

        activeUid?.let { uid ->
            firestoreRepository?.saveTripBudget(
                uid = uid,
                budget = budget,
                onSuccess = {
                    if (activeUid == uid) _financeSyncMessage.value = "Budget synced to SafarGo cloud."
                },
                onError = { err ->
                    if (activeUid == uid) _financeSyncMessage.value = "Saved locally. Sync pending: $err"
                }
            )
        }
    }

    fun saveExpense(
        editingId: String?,
        title: String,
        category: String,
        amountUsd: Double,
        paidBy: String,
        splitType: ExpenseSplitType,
        customShares: Map<String, Double> = emptyMap()
    ) {
        val tripId = _selectedBudgetTripId.value ?: _trips.value.orEmpty().firstOrNull()?.id ?: "trip_1"
        val minor = MoneyMath.doubleToMinorUnits(amountUsd)
        saveExpenseMinor(
            editingId = editingId,
            tripId = tripId,
            title = title,
            category = category,
            amountMinor = minor,
            currency = "USD",
            dateLabel = java.time.LocalDate.now().toString(),
            paymentMethod = "Card",
            paidBy = paidBy,
            isShared = true,
            splitType = splitType,
            customShares = customShares,
            idempotencyKey = "",
            notes = ""
        )
    }

    /**
     * Records or edits an expense using exact integer minor units.
     * Prevents duplicate creation when an identical idempotencyKey already exists.
     * Returns true if saved, false if skipped as duplicate or invalid.
     */
    fun saveExpenseMinor(
        editingId: String?,
        tripId: String,
        title: String,
        category: String,
        amountMinor: Long,
        currency: String,
        dateLabel: String,
        paymentMethod: String,
        paidBy: String,
        isShared: Boolean,
        splitType: ExpenseSplitType,
        customShares: Map<String, Double> = emptyMap(),
        idempotencyKey: String = "",
        notes: String = ""
    ): Boolean {
        if (title.trim().isEmpty() || amountMinor <= 0L) return false
        val now = System.currentTimeMillis()
        val safeCurr = currency.trim().uppercase().take(3).ifEmpty { "INR" }
        val safeDate = dateLabel.trim().ifEmpty { java.time.LocalDate.now().toString() }

        synchronized(financeLock) {
            val list = _expenses.value.orEmpty()
            if (editingId == null) {
                val idemKey = idempotencyKey.trim().ifEmpty { "idem_${tripId}_${now}_${title.hashCode()}" }
                if (list.any { it.idempotencyKey.isNotEmpty() && it.idempotencyKey == idemKey }) {
                    _financeSyncMessage.postValue("Duplicate expense ignored safely.")
                    return false
                }
                val item = ExpenseItem(
                    id = "exp_$now",
                    title = title.trim(),
                    category = category.trim().ifEmpty { BudgetCategory.MISCELLANEOUS.label },
                    amountUsd = MoneyMath.minorToDouble(amountMinor),
                    paidBy = paidBy.trim().ifEmpty { _profile.value?.name ?: "You" },
                    splitType = splitType,
                    customShares = customShares,
                    dateLabel = safeDate,
                    tripId = tripId,
                    amountMinor = amountMinor,
                    currency = safeCurr,
                    paymentMethod = paymentMethod.trim().ifEmpty { "UPI" },
                    isShared = isShared,
                    idempotencyKey = idemKey,
                    notes = notes.trim().take(500),
                    updatedAtMs = now
                )
                _expenses.postValue(listOf(item) + list)
                // Also update synchronously when called on main thread (tests/UI)
                runCatching { _expenses.value = listOf(item) + list }
                activeUid?.let { uid ->
                    firestoreRepository?.saveUserExpense(
                        uid = uid,
                        expense = item,
                        onSuccess = {
                            if (activeUid == uid) _financeSyncMessage.postValue("Expense synced to SafarGo cloud.")
                        },
                        onError = { err ->
                            if (activeUid == uid) _financeSyncMessage.postValue("Saved offline. Sync pending: $err")
                        }
                    )
                }
                return true
            } else {
                var updatedItem: ExpenseItem? = null
                val mapped = list.map {
                    if (it.id == editingId) {
                        val copy = it.copy(
                            tripId = tripId,
                            title = title.trim(),
                            category = category.trim().ifEmpty { it.category },
                            amountUsd = MoneyMath.minorToDouble(amountMinor),
                            amountMinor = amountMinor,
                            currency = safeCurr,
                            dateLabel = safeDate,
                            paymentMethod = paymentMethod.trim().ifEmpty { it.paymentMethod },
                            paidBy = paidBy.trim().ifEmpty { it.paidBy },
                            isShared = isShared,
                            splitType = splitType,
                            customShares = customShares,
                            notes = notes.trim().take(500),
                            updatedAtMs = now
                        )
                        updatedItem = copy
                        copy
                    } else it
                }
                runCatching { _expenses.value = mapped }
                updatedItem?.let { exp ->
                    activeUid?.let { uid ->
                        firestoreRepository?.saveUserExpense(uid, exp, onSuccess = {}, onError = {})
                    }
                }
                return true
            }
        }
    }

    // Batch 4 — Hotels & Transportation Booking Requests
    fun selectTransportMode(mode: TransportMode?) {
        _selectedTransportMode.value = mode
    }

    fun toggleHotelSaved(hotelId: String) {
        _hotels.value = _hotels.value.orEmpty().map {
            if (it.id == hotelId) it.copy(isSaved = !it.isSaved) else it
        }
    }

    fun toggleTransportSaved(optionId: String) {
        _transportOptions.value = _transportOptions.value.orEmpty().map {
            if (it.id == optionId) it.copy(isSaved = !it.isSaved) else it
        }
    }

    /**
     * Thread-safe, idempotent booking-request creation.
     * Strictly enforces REQUESTED_DEMO + UNPAID + isDemoEstimate=true (never confirmed/paid).
     * Does NOT record an unpaid booking request as an actual expense.
     */
    fun submitBookingRequest(
        request: UnifiedBookingRequest,
        onComplete: (Boolean, String) -> Unit = { _, _ -> }
    ): Boolean {
        synchronized(bookingLock) {
            val current = _bookingRequests.value.orEmpty()
            if (current.any { it.idempotencyKey.isNotEmpty() && it.idempotencyKey == request.idempotencyKey }) {
                onComplete(false, "Duplicate booking request ignored safely.")
                return false
            }
            val safeRequest = request.copy(
                status = BookingRequestStatus.REQUESTED_DEMO,
                paymentStatus = PaymentStatus.UNPAID,
                refundStatus = RefundStatus.NOT_APPLICABLE,
                isDemoEstimate = true,
                syncState = if (activeUid != null) SyncState.PENDING_SYNC else SyncState.LOCAL_ONLY
            )
            _bookingRequests.value = listOf(safeRequest) + current

            // Reflect in unified Bookings tab with amountUsd = 0.0 (unpaid demo request)
            val bookingCat = when (safeRequest.bookingType) {
                "hotel" -> BookingCategory.HOTELS
                "flight" -> BookingCategory.FLIGHTS
                "train" -> BookingCategory.TRAINS
                "bus" -> BookingCategory.BUSES
                "car_rental" -> BookingCategory.CARS
                else -> BookingCategory.ACTIVITIES
            }
            val dateLine = if (safeRequest.endDate.isNotBlank()) {
                "${safeRequest.startDate} → ${safeRequest.endDate}"
            } else {
                safeRequest.startDate
            }
            val entry = BookingItem(
                id = safeRequest.id,
                title = safeRequest.title,
                provider = "${safeRequest.providerName.ifBlank { "SafarGo Demo" }} • ${safeRequest.referenceCode}",
                category = bookingCat,
                referenceCode = safeRequest.referenceCode,
                dateLabel = dateLine,
                amountUsd = 0.0,
                statusLabel = "Requested (Demo) • Unpaid",
                isUpcoming = true,
                details = "Demo estimate total: ${MoneyMath.formatMinor(safeRequest.breakdown.totalMinor, safeRequest.breakdown.currency)} " +
                    "(Subtotal ${MoneyMath.formatMinor(safeRequest.breakdown.subtotalMinor, safeRequest.breakdown.currency)}, " +
                    "Taxes ${MoneyMath.formatMinor(safeRequest.breakdown.taxesMinor, safeRequest.breakdown.currency)}, " +
                    "Fees ${MoneyMath.formatMinor(safeRequest.breakdown.feesMinor, safeRequest.breakdown.currency)}). " +
                    "Not a live reservation or payment."
            )
            _bookings.value = listOf(entry) + _bookings.value.orEmpty()

            if (safeRequest.tripId.isNotBlank()) {
                attachBookingToTrip(safeRequest.tripId, safeRequest)
            }

            val uid = activeUid
            val fs = firestoreRepository
            if (!uid.isNullOrBlank() && fs != null) {
                fs.createBookingRequest(
                    uid = uid,
                    request = safeRequest,
                    onSuccess = {
                        _bookingRequests.value = _bookingRequests.value.orEmpty().map {
                            if (it.id == safeRequest.id) it.copy(syncState = SyncState.SYNCED) else it
                        }
                        onComplete(true, "Demo booking request saved (${safeRequest.referenceCode}). Not a confirmed reservation.")
                    },
                    onError = { err ->
                        _bookingRequests.value = _bookingRequests.value.orEmpty().map {
                            if (it.id == safeRequest.id) it.copy(syncState = SyncState.SYNC_FAILED) else it
                        }
                        onComplete(true, "Saved locally (${safeRequest.referenceCode}). Cloud sync failed: $err")
                    }
                )
            } else {
                onComplete(true, "Demo booking request saved locally (${safeRequest.referenceCode}). Not a confirmed reservation.")
            }
            return true
        }
    }

    fun requestBookingCancellation(requestId: String) {
        val now = System.currentTimeMillis()
        _bookingRequests.value = _bookingRequests.value.orEmpty().map {
            if (it.id == requestId && it.status == BookingRequestStatus.REQUESTED_DEMO) {
                it.copy(status = BookingRequestStatus.CANCELLATION_REQUESTED, updatedAtMs = now)
            } else it
        }
        _bookings.value = _bookings.value.orEmpty().map {
            if (it.id == requestId) it.copy(statusLabel = "Cancellation Requested", isUpcoming = false) else it
        }
        activeUid?.let { uid ->
            firestoreRepository?.requestBookingCancellation(uid, requestId, onSuccess = {}, onError = {})
        }
    }

    fun attachBookingToTrip(tripId: String, req: UnifiedBookingRequest) {
        val summary = "${req.title} (${req.referenceCode}, ${req.startDate})"
        _trips.value = _trips.value.orEmpty().map { trip ->
            if (trip.id != tripId) trip
            else if (req.bookingType == "hotel") {
                trip.copy(accommodation = summary, updatedAtMs = System.currentTimeMillis())
            } else {
                trip.copy(transportation = summary, updatedAtMs = System.currentTimeMillis())
            }
        }
    }

    fun deleteExpense(expenseId: String) {
        _expenses.value = _expenses.value.orEmpty().filterNot { it.id == expenseId }
        activeUid?.let { uid ->
            firestoreRepository?.deleteUserExpense(uid, expenseId, onSuccess = {}, onError = {})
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
        updateProfileDetails(
            name = name,
            phoneNumber = current.phoneNumber,
            homeCity = homeCity,
            travelStyle = travelStyle,
            language = language,
            preferredCurrency = current.preferredCurrency,
            bio = current.bio
        )
    }

    fun updateProfileDetails(
        name: String,
        phoneNumber: String,
        homeCity: String,
        travelStyle: String,
        language: String,
        preferredCurrency: String,
        bio: String
    ) {
        val current = _profile.value ?: return
        val updated = current.copy(
            name = name.trim().ifEmpty { current.name },
            phoneNumber = phoneNumber.trim(),
            homeCity = homeCity.trim().ifEmpty { current.homeCity },
            travelStyle = travelStyle.trim().ifEmpty { current.travelStyle },
            language = language.trim().ifEmpty { current.language },
            preferredCurrency = preferredCurrency.trim().ifEmpty { current.preferredCurrency },
            bio = bio.trim().take(300),
            updatedAtMs = System.currentTimeMillis()
        )
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = true)
    }

    fun updateProfilePhoto(localPath: String?) {
        val uid = activeUid
        if (!uid.isNullOrBlank()) {
            preferencesStore?.setAvatarPath(uid, localPath)
        }
        val current = _profile.value ?: return
        val updated = current.copy(photoLocalPath = localPath)
        _profile.value = updated
        if (!uid.isNullOrBlank()) {
            preferencesStore?.saveUserProfile(uid, updated)
        }
    }

    fun setLanguage(language: String) {
        val clean = language.trim().ifEmpty { "English" }
        val updated = _profile.value?.copy(language = clean, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setPreferredCurrency(currency: String) {
        val clean = currency.trim().ifEmpty { "INR" }
        val updated = _profile.value?.copy(preferredCurrency = clean, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setNotificationsEnabled(enabled: Boolean) {
        val updated = _profile.value?.copy(notificationsEnabled = enabled, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setLocationSharingEnabled(enabled: Boolean) {
        val updated = _profile.value?.copy(locationSharingEnabled = enabled, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setPrivacyConsentAccepted(accepted: Boolean) {
        val updated = _profile.value?.copy(privacyConsentAccepted = accepted, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setAnalyticsOptIn(optIn: Boolean) {
        val updated = _profile.value?.copy(analyticsOptIn = optIn, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    fun setThemeMode(mode: AppThemeMode) {
        preferencesStore?.setThemeMode(mode)
        val updated = _profile.value?.copy(themeMode = mode, updatedAtMs = System.currentTimeMillis()) ?: return
        _profile.value = updated
        activeUid?.let { preferencesStore?.saveUserProfile(it, updated) }
        persistProfileToFirebase(updated, syncDisplayName = false)
    }

    private fun persistProfileToFirebase(updated: UserProfile, syncDisplayName: Boolean) {
        val uid = activeUid ?: return
        if (syncDisplayName) {
            authRepository?.updateDisplayName(updated.name, onSuccess = {}, onError = {})
        }
        _isSyncingProfile.value = true
        _profileSyncMessage.value = null
        _profileSyncFailed.value = false
        firestoreRepository?.saveUserProfile(
            uid = uid,
            profile = updated,
            onSuccess = {
                if (activeUid != uid) return@saveUserProfile
                _isSyncingProfile.value = false
                _profileSyncFailed.value = false
                _profileSyncMessage.value = "Profile saved to SafarGo cloud."
            },
            onError = { err ->
                if (activeUid != uid) return@saveUserProfile
                _isSyncingProfile.value = false
                _profileSyncFailed.value = true
                _profileSyncMessage.value = "$err Changes kept locally on device."
            }
        )
    }

    companion object {
        fun computeRecommendations(
            destinations: List<SafarDestination>,
            travelStyle: String,
            homeCity: String,
            limit: Int = 5
        ): List<SafarDestination> {
            val style = travelStyle.lowercase()
            val city = homeCity.lowercase()
            return destinations
                .sortedByDescending { dest ->
                    var score = 0
                    val cat = dest.category.lowercase()
                    if (style.contains("heritage") && cat.contains("heritage")) score += 4
                    if (style.contains("culture") && (cat.contains("culture") || cat.contains("heritage"))) score += 3
                    if ((style.contains("beach") || style.contains("coast")) && cat.contains("beach")) score += 4
                    if ((style.contains("mountain") || style.contains("rail") || style.contains("trek")) &&
                        (cat.contains("mountain") || cat.contains("hill"))
                    ) score += 3
                    if ((style.contains("spirit") || style.contains("temple")) && cat.contains("spirit")) score += 4
                    if ((style.contains("wild") || style.contains("nature")) && cat.contains("wild")) score += 4
                    if (city.contains("mumbai") || city.contains("pune")) {
                        if (dest.state.equals("Maharashtra", ignoreCase = true) || dest.state.equals("Goa", ignoreCase = true)) {
                            score += 2
                        }
                    }
                    if (dest.isFeatured) score += 1
                    if (dest.isTrending) score += 1
                    score
                }
                .take(limit.coerceAtLeast(1))
        }

        fun filterAndSortDestinations(
            destinations: List<SafarDestination>,
            query: String,
            scopeFilter: String,
            category: String,
            state: String,
            district: String,
            sortBy: String
        ): List<SafarDestination> {
            val q = query.trim().lowercase()
            val filtered = destinations.filter { dest ->
                val matchScope = when (scopeFilter) {
                    "Nearby" -> dest.isNearby
                    "Saved" -> dest.isSaved
                    else -> true
                }
                val matchCat = category == "All" || dest.category.equals(category, ignoreCase = true)
                val matchState = state == "All States" || dest.state.equals(state, ignoreCase = true)
                val matchDistrict = district == "All Districts" || dest.district.equals(district, ignoreCase = true)
                val matchQuery = q.isEmpty() ||
                    dest.title.lowercase().contains(q) ||
                    dest.location.lowercase().contains(q) ||
                    dest.state.lowercase().contains(q) ||
                    dest.district.lowercase().contains(q) ||
                    dest.category.lowercase().contains(q) ||
                    dest.highlights.any { it.lowercase().contains(q) }
                matchScope && matchCat && matchState && matchDistrict && matchQuery
            }
            return when (sortBy) {
                "Name A-Z" -> filtered.sortedBy { it.title }
                "State A-Z" -> filtered.sortedBy { "${it.state} ${it.title}" }
                "Duration" -> filtered.sortedBy {
                    Regex("\\d+").find(it.durationLabel)?.value?.toIntOrNull() ?: 99
                }
                else -> filtered.sortedByDescending {
                    (if (it.isFeatured) 2 else 0) + (if (it.isTrending) 1 else 0)
                }
            }
        }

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
