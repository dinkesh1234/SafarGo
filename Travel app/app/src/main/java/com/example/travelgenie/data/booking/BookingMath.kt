package com.example.travelgenie.data.booking

import com.example.travelgenie.data.finance.MoneyMath
import java.time.LocalDate
import java.time.temporal.ChronoUnit

/**
 * Exact integer minor-unit pricing & validation helpers for Hotel & Transportation requests.
 * Zero floating-point math. Taxes/fees shown here are illustrative demo estimates only.
 */
object BookingMath {

    private const val DEMO_TAX_PERCENT = 12L // Illustrative demo GST estimate (not a live tax quote)
    private const val DEMO_CONVENIENCE_FEE_MINOR = 9900L // ₹99.00 illustrative demo fee

    fun computeHotelBreakdown(
        currency: String,
        nightlyMinor: Long,
        nights: Long,
        roomCount: Int
    ): PriceBreakdown {
        val safeNights = nights.coerceAtLeast(1L)
        val safeRooms = roomCount.coerceIn(1, 10).toLong()
        val subtotal = nightlyMinor.coerceAtLeast(0L) * safeNights * safeRooms
        val taxes = (subtotal * DEMO_TAX_PERCENT) / 100L
        val fees = if (subtotal > 0L) DEMO_CONVENIENCE_FEE_MINOR else 0L
        return PriceBreakdown(
            currency = currency.uppercase(),
            subtotalMinor = subtotal,
            taxesMinor = taxes,
            feesMinor = fees,
            totalMinor = subtotal + taxes + fees
        )
    }

    fun computeTransportBreakdown(
        currency: String,
        unitFareMinor: Long,
        passengers: Int,
        isPerVehicle: Boolean,
        isRoundTrip: Boolean
    ): PriceBreakdown {
        val multiplier = if (isPerVehicle) 1L else passengers.coerceIn(1, 20).toLong()
        val tripFactor = if (isRoundTrip) 2L else 1L
        val subtotal = unitFareMinor.coerceAtLeast(0L) * multiplier * tripFactor
        val taxes = (subtotal * 5L) / 100L // Illustrative 5% demo estimate
        val fees = if (subtotal > 0L) DEMO_CONVENIENCE_FEE_MINOR else 0L
        return PriceBreakdown(
            currency = currency.uppercase(),
            subtotalMinor = subtotal,
            taxesMinor = taxes,
            feesMinor = fees,
            totalMinor = subtotal + taxes + fees
        )
    }

    fun nightsBetween(checkIn: String, checkOut: String): Long? {
        val err = MoneyMath.validateDateRange(checkIn, checkOut)
        if (err != null) return null
        return try {
            val s = LocalDate.parse(checkIn.trim())
            val e = LocalDate.parse(checkOut.trim())
            val diff = ChronoUnit.DAYS.between(s, e)
            if (diff <= 0L) null else diff
        } catch (_: Exception) {
            null
        }
    }

    fun validateHotelRequest(
        checkIn: String,
        checkOut: String,
        guests: Int,
        roomCount: Int,
        guestName: String
    ): String? {
        if (guestName.trim().length < 2) return "Enter primary guest name (min 2 chars)."
        if (guests !in 1..20) return "Guests must be between 1 and 20."
        if (roomCount !in 1..10) return "Rooms must be between 1 and 10."
        val nights = nightsBetween(checkIn, checkOut)
        if (nights == null) return "Check-out date must be at least 1 day after check-in (YYYY-MM-DD)."
        return null
    }

    fun validateTransportRequest(
        departureDate: String,
        returnDate: String?,
        isRoundTrip: Boolean,
        passengers: Int,
        passengerName: String
    ): String? {
        if (passengerName.trim().length < 2) return "Enter primary passenger name (min 2 chars)."
        if (passengers !in 1..20) return "Passengers must be between 1 and 20."
        val depErr = MoneyMath.validateDateRange(departureDate, departureDate)
        if (depErr != null) return "Departure date must use valid YYYY-MM-DD format."
        if (isRoundTrip) {
            if (returnDate.isNullOrBlank()) return "Return date required for round-trip."
            val err = MoneyMath.validateDateRange(departureDate, returnDate)
            if (err != null) return err
        }
        return null
    }

    fun generateReferenceCode(bookingType: String, nowMs: Long): String {
        val prefix = when (bookingType.lowercase()) {
            "hotel" -> "HTL"
            "flight" -> "FLT"
            "train" -> "TRN"
            "bus" -> "BUS"
            "cab" -> "CAB"
            "car_rental" -> "CAR"
            else -> "TRV"
        }
        val suffix = (nowMs % 1_000_000L).toString().padStart(6, '0')
        return "DEMO-$prefix-$suffix"
    }
}
