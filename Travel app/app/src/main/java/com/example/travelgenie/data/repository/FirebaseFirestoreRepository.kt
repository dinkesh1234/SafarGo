package com.example.travelgenie.data.repository

import com.example.travelgenie.data.model.AppNotification
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.BannerStyle
import com.example.travelgenie.data.model.NotificationCategory
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.model.UserProfile
import com.google.android.gms.tasks.Tasks
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.FirebaseFirestoreException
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

    fun fetchPublishedDestinations(
        onSuccess: (List<SafarDestination>) -> Unit,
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
    private val db: FirebaseFirestore = FirebaseFirestore.getInstance()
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
        val updates = buildAllowedProfileUpdateMap(profile, System.currentTimeMillis())
        db.collection("users").document(uid).update(updates)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapFirestoreError(error)) }
    }

    override fun fetchPublishedDestinations(
        onSuccess: (List<SafarDestination>) -> Unit,
        onError: (String) -> Unit
    ) {
        db.collection("destinations")
            .whereEqualTo("isPublished", true)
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
            val preferences = mapOf(
                "homeCity" to profile.homeCity.trim(),
                "travelStyle" to profile.travelStyle.trim(),
                "language" to profile.language.trim().ifEmpty { "English" },
                "notificationsEnabled" to profile.notificationsEnabled,
                "locationSharingEnabled" to profile.locationSharingEnabled,
                "themeMode" to profile.themeMode.name
            )
            return mapOf(
                "displayName" to safeName,
                "preferences" to preferences,
                "updatedAt" to safeUpdatedAt
            )
        }

        fun mapUserDataToProfile(
            data: Map<String, Any?>,
            fallbackName: String,
            fallbackEmail: String
        ): UserProfile {
            val prefs = (data["preferences"] as? Map<*, *>).orEmpty()
            val themeRaw = prefs["themeMode"] as? String
            val themeMode = AppThemeMode.values().firstOrNull { it.name == themeRaw } ?: AppThemeMode.SYSTEM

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
                themeMode = themeMode
            )
        }

        fun mapDestinationData(id: String, data: Map<String, Any?>): SafarDestination? {
            val title = ((data["name"] ?: data["title"]) as? String)?.trim().orEmpty()
            if (title.isEmpty()) return null
            val country = (data["country"] as? String)?.trim().orEmpty().ifEmpty { "Global" }
            val location = (data["location"] as? String)?.trim().orEmpty().ifEmpty { country }
            val category = (data["category"] as? String)?.trim().orEmpty().ifEmpty { "Featured" }
            val description = ((data["description"] ?: data["summary"]) as? String)?.trim().orEmpty()
                .ifEmpty { "Published SafarGo destination." }
            val priceNum = (data["basePrice"] as? Number)?.toInt()
                ?: (data["estimatedBudgetUsd"] as? Number)?.toInt()
                ?: 0
            val rating = (data["rating"] as? Number)?.toDouble() ?: 4.7
            val durationLabel = (data["durationLabel"] as? String)?.trim().orEmpty().ifEmpty { "4 Days" }
            val bannerStyle = BannerStyle.values().firstOrNull {
                it.name == (data["bannerStyle"] as? String)?.uppercase()
            } ?: BannerStyle.OCEAN
            val highlightsRaw = (data["highlights"] ?: data["tags"]) as? List<*>
            val highlights = highlightsRaw?.mapNotNull { (it as? String)?.trim()?.takeIf(String::isNotEmpty) }
                ?: emptyList()

            return SafarDestination(
                id = id,
                title = title,
                location = location,
                country = country,
                category = category,
                rating = rating,
                estimatedBudgetUsd = priceNum.coerceAtLeast(0),
                durationLabel = durationLabel,
                bannerStyle = bannerStyle,
                highlights = highlights,
                description = description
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
            val statusStr = when (trip.status) {
                TripStatus.PLANNING -> "planning"
                TripStatus.UPCOMING -> "upcoming"
                TripStatus.ACTIVE -> "active"
                TripStatus.COMPLETED -> "completed"
            }
            return mapOf(
                "ownerId" to uid,
                "participants" to listOf(uid),
                "title" to trip.name.trim().ifEmpty { "SafarGo Trip" },
                "destinationName" to trip.destination.trim().ifEmpty { "Destination" },
                "startDate" to trip.startDate.trim().ifEmpty { "2026-06-01" },
                "endDate" to trip.endDate.trim().ifEmpty { "2026-06-05" },
                "budgetUsd" to trip.budgetUsd.coerceAtLeast(0.0),
                "category" to trip.category.trim().ifEmpty { "Leisure" },
                "status" to statusStr,
                "visibility" to "private",
                "notes" to trip.notes.trim(),
                "createdAt" to safeNow,
                "updatedAt" to safeNow
            )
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
