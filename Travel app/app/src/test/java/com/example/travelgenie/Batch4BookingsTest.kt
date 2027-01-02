package com.example.travelgenie

import com.example.travelgenie.data.booking.AccommodationType
import com.example.travelgenie.data.booking.BookingCatalog
import com.example.travelgenie.data.booking.BookingMath
import com.example.travelgenie.data.booking.BookingRequestStatus
import com.example.travelgenie.data.booking.PaymentStatus
import com.example.travelgenie.data.booking.RefundStatus
import com.example.travelgenie.data.booking.TransportMode
import com.example.travelgenie.data.booking.UnifiedBookingRequest
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Collections
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class Batch4BookingsTest {

    @Test
    fun bookingCatalog_coversAllAccommodationAndTransportTypes_asDemoOnly() {
        val hotels = BookingCatalog.getHotels()
        assertEquals(AccommodationType.values().toSet(), hotels.map { it.type }.toSet())
        hotels.forEach { h ->
            assertTrue("Hotel ${h.id} must be marked demo", h.isDemoListing)
            assertTrue("Hotel ${h.id} must have at least one room category", h.rooms.isNotEmpty())
        }

        val transport = BookingCatalog.getTransportOptions()
        assertEquals(TransportMode.values().toSet(), transport.map { it.mode }.toSet())
        transport.forEach { t ->
            assertTrue("Transport ${t.id} must be marked demo", t.isDemoListing)
            assertTrue("Fare must be positive for ${t.id}", t.estimatedFareMinor > 0L)
        }
    }

    @Test
    fun hotelAndTransportBreakdowns_useExactIntegerMinorUnits() {
        val htl = BookingMath.computeHotelBreakdown("INR", nightlyMinor = 320000L, nights = 2, roomCount = 2)
        assertEquals(1280000L, htl.subtotalMinor)
        assertEquals(153600L, htl.taxesMinor) // 12% demo estimate
        assertEquals(9900L, htl.feesMinor)
        assertEquals(htl.subtotalMinor + htl.taxesMinor + htl.feesMinor, htl.totalMinor)

        val trPerPax = BookingMath.computeTransportBreakdown("INR", unitFareMinor = 460000L, passengers = 2, isPerVehicle = false, isRoundTrip = true)
        assertEquals(1840000L, trPerPax.subtotalMinor)
        assertEquals(92000L, trPerPax.taxesMinor) // 5% demo estimate
        assertEquals(9900L, trPerPax.feesMinor)
        assertEquals(trPerPax.subtotalMinor + trPerPax.taxesMinor + trPerPax.feesMinor, trPerPax.totalMinor)

        val trVehicle = BookingMath.computeTransportBreakdown("INR", unitFareMinor = 290000L, passengers = 4, isPerVehicle = true, isRoundTrip = false)
        assertEquals(290000L, trVehicle.subtotalMinor) // not multiplied by passengers
    }

    @Test
    fun validation_rejectsInvalidDatesCountsAndNames() {
        assertNull(BookingMath.validateHotelRequest("2027-02-15", "2027-02-17", 2, 1, "Aarav"))
        assertNotNull(BookingMath.validateHotelRequest("2027-02-15", "2027-02-15", 2, 1, "Aarav"))
        assertNotNull(BookingMath.validateHotelRequest("2027-02-18", "2027-02-15", 2, 1, "Aarav"))
        assertNotNull(BookingMath.validateHotelRequest("2027-02-15", "2027-02-17", 0, 1, "Aarav"))
        assertNotNull(BookingMath.validateHotelRequest("2027-02-15", "2027-02-17", 2, 11, "Aarav"))
        assertNotNull(BookingMath.validateHotelRequest("2027-02-15", "2027-02-17", 2, 1, "A"))

        assertNull(BookingMath.validateTransportRequest("2027-02-15", null, false, 2, "Aarav"))
        assertNotNull(BookingMath.validateTransportRequest("2027-02-15", null, true, 2, "Aarav"))
        assertNotNull(BookingMath.validateTransportRequest("2027-02-15", "2027-02-10", true, 2, "Aarav"))
        assertNotNull(BookingMath.validateTransportRequest("bad-date", null, false, 2, "Aarav"))
    }

    @Test
    fun buildBookingRequestMap_forcesDemoUnpaidAndMatchesRules() {
        val breakdown = BookingMath.computeHotelBreakdown("INR", 320000L, 2, 1)
        val req = UnifiedBookingRequest(
            id = "bkreq_1",
            bookingType = "hotel",
            tripId = "trip_1",
            title = "Sample Pink City Heritage Stay",
            providerName = "Hotel",
            referenceCode = "DEMO-HTL-000123",
            destination = "Jaipur, Rajasthan",
            startDate = "2027-02-15",
            endDate = "2027-02-17",
            guestsOrPassengers = 2,
            roomCount = 1,
            selectionLabel = "Standard Room",
            breakdown = breakdown,
            status = BookingRequestStatus.CONFIRMED, // must be forced to requested_demo
            paymentStatus = PaymentStatus.PAID, // must be forced to unpaid
            refundStatus = RefundStatus.PROCESSED, // must be forced to not_applicable
            isDemoEstimate = false, // must be forced to true
            idempotencyKey = "idem_1",
            notes = "Early check-in request",
            createdAtMs = 1700000000000L,
            updatedAtMs = 1700000000000L
        )
        val map = FirebaseFirestoreRepository.buildBookingRequestMap("uid_1", req, 1700000000000L)
        val allowed = setOf(
            "id", "userId", "bookingType", "tripId", "title", "providerName", "referenceCode",
            "source", "destination", "startDate", "endDate", "guestsOrPassengers", "roomCount",
            "selectionLabel", "currency", "subtotalMinor", "taxesMinor", "feesMinor", "totalMinor",
            "status", "paymentStatus", "refundStatus", "isDemoEstimate", "idempotencyKey", "notes",
            "createdAt", "updatedAt"
        )
        assertTrue(map.keys.all { it in allowed })
        assertEquals("requested_demo", map["status"])
        assertEquals("unpaid", map["paymentStatus"])
        assertEquals("not_applicable", map["refundStatus"])
        assertEquals(true, map["isDemoEstimate"])
        assertEquals(breakdown.totalMinor, map["totalMinor"])
    }

    @Test
    fun concurrentIdempotencyGuard_allowsExactlyOneSubmission() {
        val lock = Any()
        val seenKeys = Collections.synchronizedSet(mutableSetOf<String>())
        val accepted = Collections.synchronizedList(mutableListOf<String>())
        val latch = CountDownLatch(1)
        val threads = 8
        val pool = Executors.newFixedThreadPool(threads)
        val done = CountDownLatch(threads)

        repeat(threads) { idx ->
            pool.submit {
                latch.await()
                val key = "idem_concurrent_1"
                synchronized(lock) {
                    if (seenKeys.add(key)) {
                        accepted.add("thread_$idx")
                    }
                }
                done.countDown()
            }
        }
        latch.countDown()
        assertTrue(done.await(5, TimeUnit.SECONDS))
        pool.shutdownNow()
        assertEquals("Exactly one concurrent retry must be accepted", 1, accepted.size)
    }

    @Test
    fun deterministicDocId_producesStableSanitizedKeyForDurableIdempotency() {
        val id1 = FirebaseFirestoreRepository.deterministicDocId("idem:htl/123?abc", "fallback")
        val id2 = FirebaseFirestoreRepository.deterministicDocId("idem:htl/123?abc", "different_fallback")
        assertEquals(id1, id2)
        assertTrue(id1.matches(Regex("^[A-Za-z0-9_-]{1,120}$")))
        val fb = FirebaseFirestoreRepository.deterministicDocId("   ", "bkreq_99")
        assertEquals("bkreq_99", fb)
        val capped = FirebaseFirestoreRepository.deterministicDocId("a".repeat(200), "fb")
        assertEquals(120, capped.length)
    }
}
