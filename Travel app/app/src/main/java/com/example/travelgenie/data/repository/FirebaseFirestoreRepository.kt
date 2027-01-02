package com.example.travelgenie.data.repository

import com.example.travelgenie.data.booking.BookingRequestStatus
import com.example.travelgenie.data.booking.PaymentStatus
import com.example.travelgenie.data.booking.PriceBreakdown
import com.example.travelgenie.data.booking.RefundStatus
import com.example.travelgenie.data.booking.SyncState
import com.example.travelgenie.data.booking.UnifiedBookingRequest
import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.BannerStyle
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.HolidayPackage
import com.example.travelgenie.data.model.NotificationCategory
import com.example.travelgenie.data.model.PackageBookingRequest
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.data.model.PackageDayPlan
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripBudget
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.model.UserProfile
import com.google.android.gms.tasks.Tasks
import com.google.firebase.firestore.DocumentSnapshot
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.FirebaseFirestoreException
import com.google.firebase.firestore.FirebaseFirestoreSettings
import com.google.firebase.firestore.PersistentCacheSettings
import com.google.firebase.firestore.QuerySnapshot

interface FirestoreRepository {
    fun fetchUserProfile(
        uid: String,
        fallbackName: String,
        fallbackEmail: String,
        onSuccess: (UserProfile) -> Unit,
        onError: (String) -> Unit
    )

    fun saveUserProfile(
        uid: String,
        profile: UserProfile,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun redactUserProfileForDeletion(
        uid: String,
        onComplete: () -> Unit
    )

    fun fetchPublishedDestinations(
        onSuccess: (List<SafarDestination>) -> Unit,
        onError: (String) -> Unit
    )

    fun fetchPublishedDestinationsPage(
        pageSize: Long = 20,
        lastVisible: DocumentSnapshot? = null,
        onSuccess: (List<SafarDestination>, DocumentSnapshot?) -> Unit,
        onError: (String) -> Unit
    )

    fun fetchPublishedPackages(
        onSuccess: (List<HolidayPackage>) -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserFavorites(
        uid: String,
        onSuccess: (destIds: Set<String>, packageIds: Set<String>) -> Unit,
        onError: (String) -> Unit
    )

    fun saveFavorite(
        uid: String,
        itemId: String,
        itemType: String,
        title: String,
        state: String,
        category: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun removeFavorite(
        uid: String,
        itemId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun submitPackageRequest(
        uid: String,
        request: PackageBookingRequest,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserBookingRequests(
        uid: String,
        onSuccess: (List<UnifiedBookingRequest>) -> Unit,
        onError: (String) -> Unit
    )

    fun createBookingRequest(
        uid: String,
        request: UnifiedBookingRequest,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun requestBookingCancellation(
        uid: String,
        requestId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserTrips(
        uid: String,
        onSuccess: (List<Trip>) -> Unit,
        onError: (String) -> Unit
    )

    fun createTrip(
        uid: String,
        trip: Trip,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun updateTrip(
        uid: String,
        trip: Trip,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserBudgets(
        uid: String,
        onSuccess: (Map<String, TripBudget>) -> Unit,
        onError: (String) -> Unit
    )

    fun saveTripBudget(
        uid: String,
        budget: TripBudget,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserExpenses(
        uid: String,
        onSuccess: (List<ExpenseItem>) -> Unit,
        onError: (String) -> Unit
    )

    fun saveUserExpense(
        uid: String,
        expense: ExpenseItem,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun deleteUserExpense(
        uid: String,
        expenseId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun fetchUserNotifications(
        uid: String,
        onSuccess: (List<AppNotification>) -> Unit,
        onError: (String) -> Unit
    )

    fun markNotificationRead(
        notificationId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )
}

class FirebaseFirestoreRepository(
    private val db: FirebaseFirestore = createDefaultFirestore()
) : FirestoreRepository {

    override fun fetchUserProfile(
        uid: String,
        fallbackName: String,
        fallbackEmail: String,
        onSuccess: (UserProfile) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).get()
            .addOnSuccessListener { doc ->
                if (!doc.exists()) {
                    onSuccess(
                        UserProfile(
                            name = fallbackName.ifBlank { "SafarGo Traveler" },
                            email = fallbackEmail,
                            homeCity = "Mumbai, India",
                            travelStyle = "Culture & Scenic Rail",
                            language = "English"
                        )
                    )
                    return@addOnSuccessListener
                }
                onSuccess(
                    mapUserDataToProfile(
                        data = doc.data.orEmpty(),
                        fallbackName = fallbackName,
                        fallbackEmail = fallbackEmail
                    )
                )
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun saveUserProfile(
        uid: String,
        profile: UserProfile,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val nowMs = System.currentTimeMillis()
        val updates = buildAllowedProfileUpdateMap(profile, nowMs)
        val docRef = db.collection("users").document(uid)
        docRef.update(updates)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error ->
                val isNotFound = error is FirebaseFirestoreException &&
                    error.code == FirebaseFirestoreException.Code.NOT_FOUND
                if (isNotFound && profile.email.isNotBlank()) {
                    val createPayload = buildAllowedProfileCreateMap(uid, profile, nowMs)
                    docRef.set(createPayload)
                        .addOnSuccessListener { onSuccess() }
                        .addOnFailureListener { createError -> onError(mapFirestoreError(createError)) }
                } else {
                    onError(mapFirestoreError(error))
                }
            }
    }

    override fun redactUserProfileForDeletion(
        uid: String,
        onComplete: () -> Unit
    ) {
        if (uid.isBlank()) {
            onComplete()
            return
        }
        val updates = buildRedactedProfileUpdateMap(System.currentTimeMillis())
        db.collection("users").document(uid)
            .update(updates)
            .addOnCompleteListener { onComplete() }
    }

    override fun fetchPublishedDestinations(
        onSuccess: (List<SafarDestination>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("destinations")
            .whereEqualTo("isPublished", true)
            .limit(40)
            .get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.mapNotNull { doc ->
                    mapDestinationData(doc.id, doc.data.orEmpty())
                }
                onSuccess(list)
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun fetchPublishedDestinationsPage(
        pageSize: Long,
        lastVisible: DocumentSnapshot?,
        onSuccess: (List<SafarDestination>, DocumentSnapshot?) -> Unit,
        onError: (String) -> Unit
    ) {
        var query = db.collection("destinations")
            .whereEqualTo("isPublished", true)
            .limit(pageSize.coerceIn(1, 50))
        if (lastVisible != null) {
            query = query.startAfter(lastVisible)
        }
        query.get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.mapNotNull { doc ->
                    mapDestinationData(doc.id, doc.data.orEmpty())
                }
                val cursor = snapshot.documents.lastOrNull()
                onSuccess(list, cursor)
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun fetchPublishedPackages(
        onSuccess: (List<HolidayPackage>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("travel_packages")
            .whereEqualTo("isPublished", true)
            .limit(40)
            .get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.mapNotNull { doc ->
                    mapPackageData(doc.id, doc.data.orEmpty())
                }
                onSuccess(list)
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun fetchUserFavorites(
        uid: String,
        onSuccess: (destIds: Set<String>, packageIds: Set<String>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("favorites")
            .get()
            .addOnSuccessListener { snapshot ->
                val destIds = mutableSetOf<String>()
                val pkgIds = mutableSetOf<String>()
                snapshot.documents.forEach { doc ->
                    val type = (doc.getString("itemType") ?: "").lowercase()
                    when (type) {
                        "destination" -> destIds.add(doc.id)
                        "package" -> pkgIds.add(doc.id)
                    }
                }
                onSuccess(destIds, pkgIds)
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun saveFavorite(
        uid: String,
        itemId: String,
        itemType: String,
        title: String,
        state: String,
        category: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val payload = buildFavoriteMap(itemId, itemType, title, state, category, System.currentTimeMillis())
        db.collection("users").document(uid).collection("favorites").document(itemId)
            .set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun removeFavorite(
        uid: String,
        itemId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("favorites").document(itemId)
            .delete()
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun submitPackageRequest(
        uid: String,
        request: PackageBookingRequest,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val payload = buildPackageRequestMap(uid, request)
        db.collection("users").document(uid).collection("package_requests").document(request.id)
            .set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun fetchUserBookingRequests(
        uid: String,
        onSuccess: (List<UnifiedBookingRequest>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("booking_requests")
            .get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.mapNotNull { doc ->
                    mapBookingRequestData(doc.id, doc.data.orEmpty())
                }
                onSuccess(list)
            }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun createBookingRequest(
        uid: String,
        request: UnifiedBookingRequest,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val docId = deterministicDocId(request.idempotencyKey, request.id)
        val normalized = request.copy(id = docId)
        val payload = buildBookingRequestMap(uid, normalized, System.currentTimeMillis())
        db.collection("users").document(uid).collection("booking_requests").document(docId)
            .set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun requestBookingCancellation(
        uid: String,
        requestId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val updates = mapOf<String, Any>(
            "status" to BookingRequestStatus.CANCELLATION_REQUESTED.ruleKey,
            "refundStatus" to RefundStatus.NOT_APPLICABLE.ruleKey,
            "updatedAt" to System.currentTimeMillis()
        )
        db.collection("users").document(uid).collection("booking_requests").document(requestId)
            .update(updates)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun fetchUserTrips(
        uid: String,
        onSuccess: (List<Trip>) -> Unit,
        onError: (String) -> Unit
    ) {
        val ownerTask = db.collection("trips").whereEqualTo("ownerId", uid).get()
        val participantTask = db.collection("trips").whereArrayContains("participants", uid).get()

        Tasks.whenAllComplete(ownerTask, participantTask)
            .addOnSuccessListener {
                val merged = LinkedHashMap<String, Trip>()
                fun collect(taskResult: QuerySnapshot?) {
                    taskResult?.documents?.forEach { doc ->
                        val mapped = mapTripData(doc.id, doc.data.orEmpty())
                        if (mapped != null) {
                            merged[mapped.id] = mapped
                        }
                    }
                }
                if (ownerTask.isSuccessful) {
                    collect(ownerTask.result)
                }
                if (participantTask.isSuccessful) {
                    collect(participantTask.result)
                }
                if (!ownerTask.isSuccessful && !participantTask.isSuccessful) {
                    onError(mapFirestoreError(ownerTask.exception ?: participantTask.exception))
                    return@addOnSuccessListener
                }
                onSuccess(merged.values.toList())
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun createTrip(
        uid: String,
        trip: Trip,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val payload = buildTripCreateMap(uid, trip, System.currentTimeMillis())
        val docRef = if (trip.id.isNotBlank()) {
            db.collection("trips").document(trip.id)
        } else {
            db.collection("trips").document()
        }
        docRef.set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun updateTrip(
        uid: String,
        trip: Trip,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (trip.id.isBlank()) {
            onError("Invalid trip ID.")
            return
        }
        val updates = buildTripUpdateMap(trip, System.currentTimeMillis())
        db.collection("trips").document(trip.id)
            .update(updates)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error ->
                val isNotFound = error is FirebaseFirestoreException &&
                    error.code == FirebaseFirestoreException.Code.NOT_FOUND
                if (isNotFound) {
                    createTrip(uid, trip, onSuccess, onError)
                } else {
                    onError(mapFirestoreError(error))
                }
            }
    }

    override fun fetchUserBudgets(
        uid: String,
        onSuccess: (Map<String, TripBudget>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("budgets")
            .get()
            .addOnSuccessListener { snapshot ->
                val map = LinkedHashMap<String, TripBudget>()
                snapshot.documents.forEach { doc ->
                    val parsed = mapTripBudgetData(doc.id, doc.data.orEmpty())
                    if (parsed != null) map[parsed.tripId] = parsed
                }
                onSuccess(map)
            }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun saveTripBudget(
        uid: String,
        budget: TripBudget,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val payload = buildTripBudgetMap(budget, System.currentTimeMillis())
        db.collection("users").document(uid).collection("budgets").document(budget.tripId)
            .set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun fetchUserExpenses(
        uid: String,
        onSuccess: (List<ExpenseItem>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("expenses")
            .get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.mapNotNull { doc ->
                    mapUserExpenseData(doc.id, doc.data.orEmpty())
                }
                onSuccess(list)
            }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun saveUserExpense(
        uid: String,
        expense: ExpenseItem,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val now = System.currentTimeMillis()
        val docId = deterministicDocId(expense.idempotencyKey, expense.id)
        val normalized = expense.copy(id = docId)
        val payload = buildUserExpenseMap(normalized, now)
        db.collection("users").document(uid).collection("expenses").document(docId)
            .set(payload)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun deleteUserExpense(
        uid: String,
        expenseId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("users").document(uid).collection("expenses").document(expenseId)
            .delete()
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun fetchUserNotifications(
        uid: String,
        onSuccess: (List<AppNotification>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("notifications")
            .whereEqualTo("recipientUid", uid)
            .get()
            .addOnSuccessListener { snapshot ->
                val list = snapshot.documents.map { doc ->
                    mapNotificationData(doc.id, doc.data.orEmpty())
                }
                onSuccess(list)
            }
            .addOnFailureListener { error ->
                onError(mapFirestoreError(error))
            }
    }

    override fun markNotificationRead(
        notificationId: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (notificationId.isBlank()) {
            onError("Invalid notification ID.")
            return
        }
        db.collection("notifications").document(notificationId)
            .update(mapOf("read" to true))
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    companion object {
        private var persistenceConfigured = false

        private fun createDefaultFirestore(): FirebaseFirestore {
            val instance = FirebaseFirestore.getInstance()
            if (!persistenceConfigured) {
                runCatching {
                    val settings = FirebaseFirestoreSettings.Builder()
                        .setLocalCacheSettings(PersistentCacheSettings.newBuilder().build())
                        .build()
                    instance.firestoreSettings = settings
                }
                persistenceConfigured = true
            }
            return instance
        }

        /**
         * Derives a safe, deterministic Firestore document ID from an idempotency key
         * so retries across restarts/devices converge on the same document path.
         */
        fun deterministicDocId(idempotencyKey: String, fallbackId: String): String {
            val cleaned = idempotencyKey.trim()
                .replace(Regex("[^A-Za-z0-9_-]"), "_")
                .take(120)
            return cleaned.ifEmpty {
                fallbackId.trim().replace(Regex("[^A-Za-z0-9_-]"), "_").take(120).ifEmpty { "doc_${System.currentTimeMillis()}" }
            }
        }

        private val PHONE_REGEX = Regex("^\\+?[1-9]\\d{6,14}$")

        private fun buildPreferencesMap(profile: UserProfile): Map<String, Any> = mapOf(
            "homeCity" to profile.homeCity.trim().take(120),
            "travelStyle" to profile.travelStyle.trim().take(120),
            "language" to profile.language.trim().ifEmpty { "English" }.take(40),
            "currency" to profile.preferredCurrency.trim().ifEmpty { "INR" }.take(5),
            "bio" to profile.bio.trim().take(300),
            "notificationsEnabled" to profile.notificationsEnabled,
            "locationSharingEnabled" to profile.locationSharingEnabled,
            "privacyConsentAccepted" to profile.privacyConsentAccepted,
            "analyticsOptIn" to profile.analyticsOptIn,
            "themeMode" to profile.themeMode.name
        )

        /**
         * Builds an update map strictly conforming to Database/firestore.rules users/{userId} allowlist:
         * ['displayName', 'phoneNumber', 'preferences', 'emergencyContacts', 'updatedAt'].
         */
        fun buildAllowedProfileUpdateMap(profile: UserProfile, updatedAtMs: Long): Map<String, Any> {
            val safeName = profile.name.trim().let {
                when {
                    it.length < 2 -> "SafarGo Traveler"
                    it.length > 100 -> it.take(100)
                    else -> it
                }
            }
            val safeUpdatedAt = if (updatedAtMs > 0L) updatedAtMs else System.currentTimeMillis()
            val result = mutableMapOf<String, Any>(
                "displayName" to safeName,
                "preferences" to buildPreferencesMap(profile),
                "updatedAt" to safeUpdatedAt
            )
            val cleanPhone = profile.phoneNumber.trim()
            if (cleanPhone.isNotEmpty() && PHONE_REGEX.matches(cleanPhone)) {
                result["phoneNumber"] = cleanPhone
            }
            return result
        }

        /**
         * Builds a safe customer self-create map conforming to Database/firestore.rules
         * users/{userId} allow create (role='customer', disabled=false, no agencyId).
         */
        fun buildAllowedProfileCreateMap(uid: String, profile: UserProfile, nowMs: Long): Map<String, Any> {
            val safeNow = if (nowMs > 0L) nowMs else System.currentTimeMillis()
            val safeName = profile.name.trim().let {
                when {
                    it.length < 2 -> "SafarGo Traveler"
                    it.length > 100 -> it.take(100)
                    else -> it
                }
            }
            val result = mutableMapOf<String, Any>(
                "uid" to uid,
                "email" to profile.email.trim(),
                "displayName" to safeName,
                "role" to "customer",
                "disabled" to false,
                "preferences" to buildPreferencesMap(profile),
                "emergencyContacts" to emptyList<Map<String, Any>>(),
                "createdAt" to safeNow,
                "updatedAt" to safeNow
            )
            val cleanPhone = profile.phoneNumber.trim()
            if (cleanPhone.isNotEmpty() && PHONE_REGEX.matches(cleanPhone)) {
                result["phoneNumber"] = cleanPhone
            }
            return result
        }

        fun mapUserDataToProfile(
            data: Map<String, Any?>,
            fallbackName: String,
            fallbackEmail: String
        ): UserProfile {
            val prefs = (data["preferences"] as? Map<*, *>).orEmpty()
            val themeRaw = prefs["themeMode"] as? String
            val themeMode = AppThemeMode.values().firstOrNull { it.name == themeRaw } ?: AppThemeMode.SYSTEM
            val updatedAt = (data["updatedAt"] as? Number)?.toLong() ?: 0L

            return UserProfile(
                name = (data["displayName"] as? String)?.trim().orEmpty()
                    .ifEmpty { fallbackName.ifBlank { "SafarGo Traveler" } },
                email = (data["email"] as? String)?.trim().orEmpty()
                    .ifEmpty { fallbackEmail },
                homeCity = (prefs["homeCity"] as? String)?.trim().orEmpty()
                    .ifEmpty { "Mumbai, India" },
                travelStyle = (prefs["travelStyle"] as? String)?.trim().orEmpty()
                    .ifEmpty { "Culture & Scenic Rail" },
                language = (prefs["language"] as? String)?.trim().orEmpty()
                    .ifEmpty { "English" },
                notificationsEnabled = (prefs["notificationsEnabled"] as? Boolean) ?: true,
                locationSharingEnabled = (prefs["locationSharingEnabled"] as? Boolean) ?: false,
                themeMode = themeMode,
                phoneNumber = (data["phoneNumber"] as? String)?.trim().orEmpty(),
                bio = (prefs["bio"] as? String)?.trim().orEmpty(),
                preferredCurrency = (prefs["currency"] as? String)?.trim().orEmpty()
                    .ifEmpty { "INR" },
                privacyConsentAccepted = (prefs["privacyConsentAccepted"] as? Boolean) ?: false,
                analyticsOptIn = (prefs["analyticsOptIn"] as? Boolean) ?: false,
                updatedAtMs = updatedAt
            )
        }

        /**
         * Redacts writable profile fields prior to Firebase Auth deletion on the Spark plan
         * (where client-side delete on users/{uid} is disallowed by rules).
         */
        fun buildRedactedProfileUpdateMap(updatedAtMs: Long): Map<String, Any> = mapOf(
            "displayName" to "Deleted User",
            "preferences" to emptyMap<String, Any>(),
            "emergencyContacts" to emptyList<Map<String, Any>>(),
            "updatedAt" to if (updatedAtMs > 0L) updatedAtMs else System.currentTimeMillis()
        )

        /**
         * Strictly matches Database/firestore.rules users/{userId}/favorites/{itemId} allowlist.
         */
        fun buildFavoriteMap(
            itemId: String,
            itemType: String,
            title: String,
            state: String,
            category: String,
            createdAtMs: Long
        ): Map<String, Any> {
            val safeType = if (itemType == "package") "package" else "destination"
            val result = mutableMapOf<String, Any>(
                "id" to itemId.trim().take(120),
                "itemType" to safeType,
                "title" to title.trim().ifEmpty { "Saved Item" }.take(150),
                "createdAt" to if (createdAtMs > 0L) createdAtMs else System.currentTimeMillis()
            )
            if (state.isNotBlank()) result["state"] = state.trim().take(80)
            if (category.isNotBlank()) result["category"] = category.trim().take(80)
            return result
        }

        /**
         * Strictly matches Database/firestore.rules users/{userId}/package_requests/{requestId}.
         */
        fun buildPackageRequestMap(uid: String, req: PackageBookingRequest): Map<String, Any> {
            val result = mutableMapOf<String, Any>(
                "id" to req.id.trim().take(120),
                "userId" to uid,
                "packageId" to req.packageId.trim().take(120),
                "packageTitle" to req.packageTitle.trim().ifEmpty { "Holiday Package" }.take(150),
                "travelersCount" to req.travelersCount.coerceIn(1, 20),
                "status" to "requested_demo",
                "isDemoEstimate" to true,
                "createdAt" to if (req.createdAtMs > 0L) req.createdAtMs else System.currentTimeMillis()
            )
            if (req.preferredDate.isNotBlank()) result["preferredDate"] = req.preferredDate.trim().take(20)
            if (req.estimatedPriceInr >= 0) result["estimatedPriceInr"] = req.estimatedPriceInr
            if (req.notes.isNotBlank()) result["notes"] = req.notes.trim().take(500)
            return result
        }

        fun mapPackageData(id: String, data: Map<String, Any?>): HolidayPackage? {
            val title = (data["title"] as? String)?.trim().orEmpty()
            if (title.isEmpty()) return null
            val catRaw = (data["category"] as? String)?.trim()?.uppercase().orEmpty()
            val category = PackageCategory.values().firstOrNull {
                it.name == catRaw || it.label.equals(catRaw, ignoreCase = true)
            } ?: PackageCategory.HERITAGE
            val state = (data["state"] as? String)?.trim().orEmpty().ifEmpty { "India" }
            val durationDays = (data["durationDays"] as? Number)?.toInt()?.coerceAtLeast(1) ?: 3
            val durationLabel = (data["durationLabel"] as? String)?.trim().orEmpty()
                .ifEmpty { "$durationDays Days / ${(durationDays - 1).coerceAtLeast(1)} Nights" }
            val estimatedPriceInr = (data["estimatedPriceInr"] as? Number)?.toInt()?.coerceAtLeast(0) ?: 0
            val summary = (data["summary"] as? String)?.trim().orEmpty()
                .ifEmpty { "Curated holiday package." }
            val inclusions = ((data["inclusions"] as? List<*>) ?: emptyList<Any>())
                .mapNotNull { (it as? String)?.trim()?.takeIf(String::isNotEmpty) }
            val exclusions = ((data["exclusions"] as? List<*>) ?: emptyList<Any>())
                .mapNotNull { (it as? String)?.trim()?.takeIf(String::isNotEmpty) }
            val destinationIds = ((data["destinationIds"] as? List<*>) ?: emptyList<Any>())
                .mapNotNull { (it as? String)?.trim()?.takeIf(String::isNotEmpty) }
            val rawItinerary = (data["itinerary"] as? List<*>) ?: emptyList<Any>()
            val itinerary = rawItinerary.mapIndexedNotNull { idx, item ->
                val map = item as? Map<*, *> ?: return@mapIndexedNotNull null
                val day = (map["day"] as? Number)?.toInt() ?: (idx + 1)
                val dayTitle = (map["title"] as? String)?.trim().orEmpty().ifEmpty { "Day $day" }
                val dayDesc = (map["description"] as? String)?.trim().orEmpty()
                PackageDayPlan(day, dayTitle, dayDesc)
            }
            return HolidayPackage(
                id = id,
                title = title,
                category = category,
                state = state,
                destinationIds = destinationIds,
                durationDays = durationDays,
                durationLabel = durationLabel,
                estimatedPriceInr = estimatedPriceInr,
                isDemoEstimate = (data["isDemoEstimate"] as? Boolean) ?: true,
                summary = summary,
                itinerary = itinerary,
                inclusions = inclusions,
                exclusions = exclusions
            )
        }

        fun mapDestinationData(id: String, data: Map<String, Any?>): SafarDestination? {
            val title = ((data["name"] ?: data["title"]) as? String)?.trim().orEmpty()
            if (title.isEmpty()) return null
            val country = (data["country"] as? String)?.trim().orEmpty().ifEmpty { "India" }
            val state = (data["state"] as? String)?.trim().orEmpty()
            val district = (data["district"] as? String)?.trim().orEmpty()
            val location = (data["location"] as? String)?.trim().orEmpty().ifEmpty { country }
            val category = (data["category"] as? String)?.trim().orEmpty().ifEmpty { "Heritage" }
            val description = ((data["description"] ?: data["summary"]) as? String)?.trim().orEmpty()
                .ifEmpty { "Published SafarGo destination." }
            val priceNum = (data["basePrice"] as? Number)?.toInt()
                ?: (data["estimatedBudgetUsd"] as? Number)?.toInt()
                ?: 0
            val ratingNum = (data["rating"] as? Number)?.toDouble()
            val hasVerifiedRating = (data["hasVerifiedRating"] as? Boolean) ?: false
            val durationLabel = (data["durationLabel"] as? String)?.trim().orEmpty().ifEmpty { "3 Days" }
            val bannerStyle = BannerStyle.values().firstOrNull {
                it.name == (data["bannerStyle"] as? String)?.uppercase()
            } ?: BannerStyle.OCEAN
            val highlightsRaw = (data["highlights"] ?: data["tags"]) as? List<*>
            val highlights = highlightsRaw?.mapNotNull { (it as? String)?.trim()?.takeIf(String::isNotEmpty) }
                ?: emptyList()
            val lat = (data["latitude"] as? Number)?.toDouble()
            val lon = (data["longitude"] as? Number)?.toDouble()
            val sourceAttr = (data["sourceAttribution"] as? String)?.trim().orEmpty()
                .ifEmpty { "SafarGo published catalog" }
            val verificationStatus = (data["verificationStatus"] as? String)?.trim().orEmpty()
                .ifEmpty { "PUBLISHED_CATALOG" }
            val bestSeason = (data["bestVisitingSeason"] as? String)?.trim().orEmpty()
            val coverKey = (data["coverKey"] as? String)?.trim().orEmpty()
                .ifEmpty { category.lowercase() }

            return SafarDestination(
                id = id,
                title = title,
                location = location,
                country = country,
                category = category,
                rating = ratingNum ?: 0.0,
                estimatedBudgetUsd = priceNum.coerceAtLeast(0),
                durationLabel = durationLabel,
                bannerStyle = bannerStyle,
                highlights = highlights,
                description = description,
                state = state,
                district = district,
                latitude = lat,
                longitude = lon,
                sourceAttribution = sourceAttr,
                verificationStatus = verificationStatus,
                bestVisitingSeason = bestSeason,
                hasVerifiedRating = hasVerifiedRating,
                coverKey = coverKey
            )
        }

        fun mapTripData(id: String, data: Map<String, Any?>): Trip? {
            val name = (data["title"] as? String)?.trim().orEmpty()
            if (name.isEmpty()) return null
            val destination = ((data["destinationName"] ?: data["destination"]) as? String)?.trim().orEmpty()
                .ifEmpty { "SafarGo Trip" }
            val startDate = (data["startDate"] as? String)?.trim().orEmpty().ifEmpty { "TBD" }
            val endDate = (data["endDate"] as? String)?.trim().orEmpty().ifEmpty { startDate }
            val budgetUsd = (data["budgetUsd"] as? Number)?.toDouble() ?: 0.0
            val participants = (data["participants"] as? List<*>)
                ?.mapNotNull { (it as? String)?.takeIf(String::isNotBlank) }
                ?: emptyList()
            val statusRaw = (data["status"] as? String)?.trim()?.lowercase()
            val status = when (statusRaw) {
                "upcoming" -> TripStatus.UPCOMING
                "active", "in_progress" -> TripStatus.ACTIVE
                "completed" -> TripStatus.COMPLETED
                else -> TripStatus.PLANNING
            }
            val category = (data["category"] as? String)?.trim().orEmpty().ifEmpty { "Leisure" }
            val notes = (data["notes"] as? String)?.trim().orEmpty()

            return Trip(
                id = id,
                name = name,
                destination = destination,
                startDate = startDate,
                endDate = endDate,
                travelersCount = participants.size.coerceAtLeast(1),
                budgetUsd = budgetUsd.coerceAtLeast(0.0),
                category = category,
                status = status,
                notes = notes,
                members = if (participants.isNotEmpty()) participants else listOf("You"),
                activities = emptyList()
            )
        }

        fun buildTripCreateMap(uid: String, trip: Trip, nowMs: Long): Map<String, Any> {
            val safeNow = if (nowMs > 0L) nowMs else System.currentTimeMillis()
            val dateRegex = Regex("^\\d{4}-\\d{2}-\\d{2}$")
            val safeStart = trip.startDate.trim().takeIf { dateRegex.matches(it) } ?: "2027-01-01"
            val safeEnd = trip.endDate.trim().takeIf { dateRegex.matches(it) } ?: safeStart
            val payload = mutableMapOf<String, Any>(
                "ownerId" to uid,
                "participants" to listOf(uid),
                "title" to trip.name.trim().ifEmpty { "SafarGo Trip" }.take(120),
                "destination" to trip.destination.trim().ifEmpty { "Destination" }.take(100),
                "startDate" to safeStart,
                "endDate" to safeEnd,
                "visibility" to "private",
                "itinerary" to emptyList<Map<String, Any>>(),
                "createdAt" to safeNow,
                "updatedAt" to safeNow
            )
            val desc = trip.notes.trim().take(1000)
            if (desc.isNotEmpty()) {
                payload["description"] = desc
            }
            return payload
        }

        fun buildTripUpdateMap(trip: Trip, nowMs: Long): Map<String, Any> {
            val safeNow = if (nowMs > 0L) nowMs else System.currentTimeMillis()
            val dateRegex = Regex("^\\d{4}-\\d{2}-\\d{2}$")
            val safeStart = trip.startDate.trim().takeIf { dateRegex.matches(it) } ?: "2027-01-01"
            val safeEnd = trip.endDate.trim().takeIf { dateRegex.matches(it) } ?: safeStart
            val itineraryMaps = trip.activities.map { act ->
                mapOf(
                    "id" to act.id,
                    "dayNumber" to act.dayNumber.coerceAtLeast(1),
                    "timeLabel" to act.timeLabel.take(40),
                    "title" to act.title.take(120),
                    "location" to act.location.take(120),
                    "category" to act.category.take(40)
                )
            }
            val payload = mutableMapOf<String, Any>(
                "title" to trip.name.trim().ifEmpty { "SafarGo Trip" }.take(120),
                "destination" to trip.destination.trim().ifEmpty { "Destination" }.take(100),
                "startDate" to safeStart,
                "endDate" to safeEnd,
                "itinerary" to itineraryMaps,
                "updatedAt" to safeNow
            )
            val desc = trip.notes.trim().take(1000)
            if (desc.isNotEmpty()) {
                payload["description"] = desc
            }
            return payload
        }

        /**
         * Strictly matches Database/firestore.rules users/{userId}/budgets/{tripId}.
         */
        fun buildTripBudgetMap(budget: TripBudget, nowMs: Long): Map<String, Any> {
            val safeCurr = budget.currency.trim().uppercase().take(3).ifEmpty { "INR" }
            val safeAlloc = LinkedHashMap<String, Long>()
            budget.allocations.entries.take(12).forEach { (k, v) ->
                if (k.isNotBlank() && v >= 0L) safeAlloc[k.trim().take(40)] = v
            }
            return mapOf(
                "tripId" to budget.tripId.trim().take(120),
                "currency" to safeCurr,
                "overallMinor" to budget.overallMinor.coerceAtLeast(0L),
                "allocations" to safeAlloc,
                "updatedAt" to if (nowMs > 0L) nowMs else System.currentTimeMillis()
            )
        }

        fun mapTripBudgetData(id: String, data: Map<String, Any?>): TripBudget? {
            val tripId = (data["tripId"] as? String)?.trim().orEmpty().ifEmpty { id }
            if (tripId.isEmpty()) return null
            val currency = (data["currency"] as? String)?.trim()?.uppercase().orEmpty().ifEmpty { "INR" }
            val overallMinor = (data["overallMinor"] as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
            val allocRaw = (data["allocations"] as? Map<*, *>).orEmpty()
            val allocations = LinkedHashMap<String, Long>()
            allocRaw.forEach { (k, v) ->
                val key = (k as? String)?.trim().orEmpty()
                val value = (v as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
                if (key.isNotEmpty()) allocations[key] = value
            }
            val updatedAt = (data["updatedAt"] as? Number)?.toLong() ?: 0L
            return TripBudget(tripId, currency, overallMinor, allocations, updatedAt)
        }

        /**
         * Strictly matches Database/firestore.rules users/{userId}/expenses/{expenseId}.
         */
        fun buildUserExpenseMap(expense: ExpenseItem, nowMs: Long): Map<String, Any> {
            val safeNow = if (nowMs > 0L) nowMs else System.currentTimeMillis()
            val safeCurr = expense.currency.trim().uppercase().take(3).ifEmpty { "INR" }
            val safeMinor = expense.effectiveAmountMinor().coerceAtLeast(1L)
            val safeIdem = expense.idempotencyKey.trim().ifEmpty { expense.id }.take(120)
            val payload = mutableMapOf<String, Any>(
                "id" to expense.id.trim().take(120),
                "tripId" to expense.tripId.trim().ifEmpty { "trip_1" }.take(120),
                "title" to expense.title.trim().ifEmpty { "Expense" }.take(120),
                "category" to expense.category.trim().ifEmpty { "Miscellaneous" }.take(40),
                "amountMinor" to safeMinor,
                "currency" to safeCurr,
                "expenseDate" to expense.dateLabel.trim().ifEmpty { "2027-01-01" }.take(20),
                "paidBy" to expense.paidBy.trim().ifEmpty { "You" }.take(80),
                "paymentMethod" to expense.paymentMethod.trim().ifEmpty { "Card" }.take(40),
                "isShared" to expense.isShared,
                "splitType" to expense.splitType.name,
                "idempotencyKey" to safeIdem,
                "createdAt" to if (expense.updatedAtMs > 0L) expense.updatedAtMs else safeNow,
                "updatedAt" to safeNow
            )
            val note = expense.notes.trim().take(500)
            if (note.isNotEmpty()) {
                payload["notes"] = note
            }
            return payload
        }

        fun mapUserExpenseData(id: String, data: Map<String, Any?>): ExpenseItem? {
            val title = (data["title"] as? String)?.trim().orEmpty()
            if (title.isEmpty()) return null
            val amountMinor = (data["amountMinor"] as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
            val currency = (data["currency"] as? String)?.trim()?.uppercase().orEmpty().ifEmpty { "INR" }
            val splitRaw = (data["splitType"] as? String)?.trim()?.uppercase()
            val splitType = if (splitRaw == "CUSTOM") ExpenseSplitType.CUSTOM else ExpenseSplitType.EQUAL
            return ExpenseItem(
                id = (data["id"] as? String)?.trim().orEmpty().ifEmpty { id },
                title = title,
                category = (data["category"] as? String)?.trim().orEmpty().ifEmpty { "Miscellaneous" },
                amountUsd = amountMinor / 100.0,
                paidBy = (data["paidBy"] as? String)?.trim().orEmpty().ifEmpty { "You" },
                splitType = splitType,
                dateLabel = (data["expenseDate"] as? String)?.trim().orEmpty().ifEmpty { "2027-01-01" },
                tripId = (data["tripId"] as? String)?.trim().orEmpty().ifEmpty { "trip_1" },
                amountMinor = amountMinor,
                currency = currency,
                paymentMethod = (data["paymentMethod"] as? String)?.trim().orEmpty().ifEmpty { "Card" },
                isShared = (data["isShared"] as? Boolean) ?: false,
                idempotencyKey = (data["idempotencyKey"] as? String)?.trim().orEmpty(),
                notes = (data["notes"] as? String)?.trim().orEmpty(),
                updatedAtMs = (data["updatedAt"] as? Number)?.toLong() ?: 0L
            )
        }

        /**
         * Strictly matches Database/firestore.rules users/{userId}/booking_requests/{requestId}.
         * Forces status='requested_demo', paymentStatus='unpaid', refundStatus='not_applicable', isDemoEstimate=true.
         */
        fun buildBookingRequestMap(
            uid: String,
            req: UnifiedBookingRequest,
            nowMs: Long
        ): Map<String, Any> {
            val safeNow = if (nowMs > 0L) nowMs else System.currentTimeMillis()
            val safeType = req.bookingType.lowercase().let {
                if (it in setOf("hotel", "flight", "train", "bus", "cab", "car_rental", "other")) it else "other"
            }
            val dateRegex = Regex("^\\d{4}-\\d{2}-\\d{2}$")
            val safeStart = req.startDate.trim().takeIf { dateRegex.matches(it) } ?: "2027-02-01"
            val sub = req.breakdown.subtotalMinor.coerceAtLeast(0L)
            val tax = req.breakdown.taxesMinor.coerceAtLeast(0L)
            val fee = req.breakdown.feesMinor.coerceAtLeast(0L)
            val payload = mutableMapOf<String, Any>(
                "id" to req.id.trim().take(120),
                "userId" to uid,
                "bookingType" to safeType,
                "title" to req.title.trim().ifEmpty { "Booking Request" }.take(150),
                "referenceCode" to req.referenceCode.trim().ifEmpty { "DEMO-0000" }.take(60),
                "startDate" to safeStart,
                "guestsOrPassengers" to req.guestsOrPassengers.coerceIn(1, 20),
                "currency" to req.breakdown.currency.trim().uppercase().take(3).ifEmpty { "INR" },
                "subtotalMinor" to sub,
                "taxesMinor" to tax,
                "feesMinor" to fee,
                "totalMinor" to (sub + tax + fee),
                "status" to "requested_demo",
                "paymentStatus" to "unpaid",
                "refundStatus" to "not_applicable",
                "isDemoEstimate" to true,
                "idempotencyKey" to req.idempotencyKey.trim().ifEmpty { req.id }.take(120),
                "createdAt" to if (req.createdAtMs > 0L) req.createdAtMs else safeNow,
                "updatedAt" to safeNow
            )
            if (req.tripId.isNotBlank()) payload["tripId"] = req.tripId.trim().take(120)
            if (req.providerName.isNotBlank()) payload["providerName"] = req.providerName.trim().take(100)
            if (req.source.isNotBlank()) payload["source"] = req.source.trim().take(100)
            if (req.destination.isNotBlank()) payload["destination"] = req.destination.trim().take(100)
            if (dateRegex.matches(req.endDate.trim())) payload["endDate"] = req.endDate.trim()
            if (safeType == "hotel") payload["roomCount"] = req.roomCount.coerceIn(1, 10)
            if (req.selectionLabel.isNotBlank()) payload["selectionLabel"] = req.selectionLabel.trim().take(100)
            if (req.notes.isNotBlank()) payload["notes"] = req.notes.trim().take(500)
            return payload
        }

        fun mapBookingRequestData(id: String, data: Map<String, Any?>): UnifiedBookingRequest? {
            val title = (data["title"] as? String)?.trim().orEmpty()
            if (title.isEmpty()) return null
            val sub = (data["subtotalMinor"] as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
            val tax = (data["taxesMinor"] as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
            val fee = (data["feesMinor"] as? Number)?.toLong()?.coerceAtLeast(0L) ?: 0L
            val currency = (data["currency"] as? String)?.trim()?.uppercase().orEmpty().ifEmpty { "INR" }
            val statusRaw = (data["status"] as? String)?.lowercase().orEmpty()
            val status = BookingRequestStatus.values().firstOrNull { it.ruleKey == statusRaw }
                ?: BookingRequestStatus.REQUESTED_DEMO
            val payRaw = (data["paymentStatus"] as? String)?.lowercase().orEmpty()
            val payStatus = PaymentStatus.values().firstOrNull { it.ruleKey == payRaw } ?: PaymentStatus.UNPAID
            val refRaw = (data["refundStatus"] as? String)?.lowercase().orEmpty()
            val refStatus = RefundStatus.values().firstOrNull { it.ruleKey == refRaw } ?: RefundStatus.NOT_APPLICABLE

            return UnifiedBookingRequest(
                id = (data["id"] as? String)?.trim().orEmpty().ifEmpty { id },
                bookingType = (data["bookingType"] as? String)?.trim().orEmpty().ifEmpty { "other" },
                tripId = (data["tripId"] as? String)?.trim().orEmpty(),
                title = title,
                providerName = (data["providerName"] as? String)?.trim().orEmpty(),
                referenceCode = (data["referenceCode"] as? String)?.trim().orEmpty().ifEmpty { "DEMO-REF" },
                source = (data["source"] as? String)?.trim().orEmpty(),
                destination = (data["destination"] as? String)?.trim().orEmpty(),
                startDate = (data["startDate"] as? String)?.trim().orEmpty().ifEmpty { "2027-02-01" },
                endDate = (data["endDate"] as? String)?.trim().orEmpty(),
                guestsOrPassengers = (data["guestsOrPassengers"] as? Number)?.toInt()?.coerceIn(1, 20) ?: 1,
                roomCount = (data["roomCount"] as? Number)?.toInt()?.coerceIn(1, 10) ?: 1,
                selectionLabel = (data["selectionLabel"] as? String)?.trim().orEmpty(),
                breakdown = PriceBreakdown(currency, sub, tax, fee, sub + tax + fee),
                status = status,
                paymentStatus = payStatus,
                refundStatus = refStatus,
                isDemoEstimate = (data["isDemoEstimate"] as? Boolean) ?: true,
                idempotencyKey = (data["idempotencyKey"] as? String)?.trim().orEmpty(),
                notes = (data["notes"] as? String)?.trim().orEmpty(),
                syncState = SyncState.SYNCED,
                createdAtMs = (data["createdAt"] as? Number)?.toLong() ?: 0L,
                updatedAtMs = (data["updatedAt"] as? Number)?.toLong() ?: 0L
            )
        }

        /**
         * Strictly matches Database/firestore.rules /travel_groups/{groupId}.
         */
        fun buildTravelGroupMap(
            groupId: String,
            name: String,
            destination: String,
            description: String,
            organizerUid: String,
            memberUids: List<String>,
            inviteCode: String,
            sharedActivities: List<String>,
            announcements: List<String>,
            nowMs: Long
        ): Map<String, Any> {
            val safeMembers = (listOf(organizerUid) + memberUids)
                .filter { it.isNotBlank() }
                .distinct()
                .take(30)
            val result = mutableMapOf<String, Any>(
                "id" to groupId.trim().take(120),
                "name" to name.trim().ifEmpty { "Travel Group" }.take(100),
                "destination" to destination.trim().ifEmpty { "India" }.take(120),
                "organizerUid" to organizerUid.trim(),
                "memberUids" to safeMembers,
                "inviteCode" to inviteCode.trim().take(24).ifEmpty { "SAFAR1" },
                "sharedActivities" to sharedActivities.take(50),
                "announcements" to announcements.take(50),
                "updatedAt" to if (nowMs > 0L) nowMs else System.currentTimeMillis()
            )
            if (description.isNotBlank()) {
                result["description"] = description.trim().take(400)
            }
            return result
        }

        fun mapNotificationData(id: String, data: Map<String, Any?>): AppNotification {
            val title = (data["title"] as? String)?.trim().orEmpty().ifEmpty { "SafarGo Update" }
            val body = (data["body"] as? String)?.trim().orEmpty()
            val isRead = (data["read"] as? Boolean) ?: false
            val categoryRaw = (data["category"] as? String)?.trim()?.lowercase()
            val category = when (categoryRaw) {
                "booking" -> NotificationCategory.BOOKING
                "trip" -> NotificationCategory.TRIP
                "group" -> NotificationCategory.GROUP
                "expense" -> NotificationCategory.EXPENSE
                else -> NotificationCategory.TRAVEL_INFO
            }
            return AppNotification(
                id = id,
                title = title,
                body = body,
                category = category,
                timestamp = "Cloud",
                isRead = isRead
            )
        }

        fun mapFirestoreError(error: Throwable?): String {
            if (error is FirebaseFirestoreException) {
                return when (error.code.name) {
                    "PERMISSION_DENIED" ->
                        "Permission denied while accessing SafarGo data."
                    "UNAVAILABLE" ->
                        "SafarGo cloud service is temporarily unavailable."
                    "NOT_FOUND" ->
                        "Requested record was not found."
                    else -> "Cloud sync failed (${error.code.name})."
                }
            }
            return error?.message?.takeIf { it.isNotBlank() } ?: "Cloud sync failed."
        }
    }
}
