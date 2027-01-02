package com.example.travelgenie.data.booking

enum class AccommodationType(val label: String) {
    HOTEL("Hotel"),
    RESORT("Resort"),
    HOMESTAY("Homestay"),
    VILLA("Villa"),
    HOSTEL("Hostel"),
    GUESTHOUSE("Guesthouse")
}

data class RoomCategory(
    val id: String,
    val label: String,
    val nightlyEstimateMinor: Long,
    val maxGuests: Int,
    val cancellationPolicy: String
)

data class HotelListing(
    val id: String,
    val name: String,
    val destination: String,
    val state: String,
    val type: AccommodationType,
    val description: String,
    val amenities: List<String>,
    val checkInInfo: String,
    val checkOutInfo: String,
    val cancellationPolicy: String,
    val rooms: List<RoomCategory>,
    val nearbyHighlights: List<String>,
    val latitude: Double? = null,
    val longitude: Double? = null,
    val coverKey: String = "heritage",
    val currency: String = "INR",
    val isDemoListing: Boolean = true,
    val isSaved: Boolean = false
)

enum class TransportMode(val label: String, val ruleKey: String) {
    FLIGHT("Flights", "flight"),
    TRAIN("Trains", "train"),
    BUS("Buses", "bus"),
    CAB("Cabs & Taxis", "cab"),
    CAR_RENTAL("Car Rentals", "car_rental"),
    OTHER("Other", "other")
}

data class TransportOption(
    val id: String,
    val mode: TransportMode,
    val providerName: String,
    val title: String,
    val source: String,
    val destination: String,
    val departureLabel: String,
    val arrivalLabel: String,
    val durationLabel: String,
    val travelClassOrVehicle: String,
    val capacityLabel: String,
    val estimatedFareMinor: Long,
    val currency: String = "INR",
    val policySummary: String,
    val routeSummary: String,
    val isDemoListing: Boolean = true,
    val isSaved: Boolean = false
)

// Payment readiness models (NO card numbers, CVV, UPI PINs, or banking credentials!)
enum class PaymentStatus(val label: String, val ruleKey: String) {
    UNPAID("Unpaid", "unpaid"),
    PENDING_VERIFICATION("Pending Verification", "pending_verification"),
    PAID("Paid", "paid"),
    FAILED("Failed", "failed")
}

enum class RefundStatus(val label: String, val ruleKey: String) {
    NOT_APPLICABLE("Not Applicable", "not_applicable"),
    REQUESTED("Requested", "requested"),
    PROCESSED("Processed", "processed")
}

data class PriceBreakdown(
    val currency: String,
    val subtotalMinor: Long,
    val taxesMinor: Long,
    val feesMinor: Long,
    val totalMinor: Long
) {
    init {
        require(subtotalMinor >= 0L && taxesMinor >= 0L && feesMinor >= 0L) {
            "Price breakdown components must be non-negative."
        }
        require(totalMinor == subtotalMinor + taxesMinor + feesMinor) {
            "Total must equal subtotal + taxes + fees."
        }
    }
}

/**
 * Contract for future trusted server-side payment verification.
 * Intentionally unimplemented in Batch 4 Spark-plan request-only flow.
 */
interface PaymentVerificationGateway {
    fun verifyPaymentReference(
        bookingRequestId: String,
        providerReference: String,
        onResult: (PaymentStatus) -> Unit
    )
}

enum class BookingRequestStatus(val label: String, val ruleKey: String) {
    REQUESTED_DEMO("Requested (Demo)", "requested_demo"),
    CANCELLATION_REQUESTED("Cancellation Requested", "cancellation_requested"),
    CANCELLED("Cancelled", "cancelled"),
    CONFIRMED("Confirmed", "confirmed"),
    COMPLETED("Completed", "completed")
}

enum class SyncState(val label: String) {
    LOCAL_ONLY("Local Only"),
    PENDING_SYNC("Sync Pending"),
    SYNCED("Synced"),
    SYNC_FAILED("Sync Failed")
}

data class UnifiedBookingRequest(
    val id: String,
    val bookingType: String, // hotel | flight | train | bus | cab | car_rental | other
    val tripId: String = "",
    val title: String,
    val providerName: String = "",
    val referenceCode: String,
    val source: String = "",
    val destination: String = "",
    val startDate: String,
    val endDate: String = "",
    val guestsOrPassengers: Int,
    val roomCount: Int = 1,
    val selectionLabel: String = "",
    val breakdown: PriceBreakdown,
    val status: BookingRequestStatus = BookingRequestStatus.REQUESTED_DEMO,
    val paymentStatus: PaymentStatus = PaymentStatus.UNPAID,
    val refundStatus: RefundStatus = RefundStatus.NOT_APPLICABLE,
    val isDemoEstimate: Boolean = true,
    val idempotencyKey: String,
    val notes: String = "",
    val syncState: SyncState = SyncState.LOCAL_ONLY,
    val createdAtMs: Long = System.currentTimeMillis(),
    val updatedAtMs: Long = System.currentTimeMillis()
)
