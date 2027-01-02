package com.example.travelgenie

import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.data.model.BudgetCategory
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripBudget
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.data.repository.FirebaseFirestoreRepository
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class Batch3TripsAndFinanceTest {

    @Test
    fun parseToMinorUnits_exactDecimalNoFloatingPointDrift() {
        assertEquals(125050L, MoneyMath.parseToMinorUnits("1250.50"))
        assertEquals(10010L, MoneyMath.parseToMinorUnits("100.1"))
        assertEquals(1999L, MoneyMath.parseToMinorUnits("19.99"))
        assertEquals(123456L, MoneyMath.parseToMinorUnits("1,234.56"))
        assertNull(MoneyMath.parseToMinorUnits("-10.00"))
        assertNull(MoneyMath.parseToMinorUnits("abc"))
        assertNull(MoneyMath.parseToMinorUnits(""))
    }

    @Test
    fun computeBudgetSummary_exactMathAndCurrencyIsolation() {
        val budget = TripBudget(
            tripId = "trip_goa",
            currency = "INR",
            overallMinor = 500000L, // ₹5,000.00
            allocations = mapOf(
                BudgetCategory.ACCOMMODATION.label to 250000L,
                BudgetCategory.FOOD.label to 100000L
            )
        )
        val expenses = listOf(
            ExpenseItem(
                id = "e1", title = "Hotel", category = "Accommodation",
                amountUsd = 0.0, paidBy = "Aarav", splitType = ExpenseSplitType.EQUAL,
                dateLabel = "2027-02-10", tripId = "trip_goa", amountMinor = 280000L, currency = "INR"
            ),
            ExpenseItem(
                id = "e2", title = "Cafe", category = "Food",
                amountUsd = 0.0, paidBy = "Aarav", splitType = ExpenseSplitType.EQUAL,
                dateLabel = "2027-02-10", tripId = "trip_goa", amountMinor = 50000L, currency = "INR"
            ),
            // Incompatible currency must NOT be summed into INR totals
            ExpenseItem(
                id = "e3", title = "USD Duty Free", category = "Shopping",
                amountUsd = 0.0, paidBy = "Aarav", splitType = ExpenseSplitType.EQUAL,
                dateLabel = "2027-02-11", tripId = "trip_goa", amountMinor = 4000L, currency = "USD"
            )
        )
        val summary = MoneyMath.computeBudgetSummary(budget, expenses)
        assertEquals(350000L, summary.allocatedMinor)
        assertEquals(150000L, summary.unallocatedMinor)
        assertEquals(330000L, summary.spentMinor)
        assertEquals(170000L, summary.remainingMinor)
        assertEquals(66, summary.utilizationPercent)
        assertFalse(summary.isOverspent)
        assertTrue(summary.hasCurrencyMismatch)
        assertEquals(listOf("USD"), summary.incompatibleCurrencies)

        val accom = summary.categoryBreakdown.first { it.category == BudgetCategory.ACCOMMODATION.label }
        assertTrue("Accommodation should flag overspend", accom.isOverspent)
        assertEquals(-30000L, accom.remainingMinor)
    }

    @Test
    fun validateDateRange_andCountdown_workDeterministically() {
        assertNull(MoneyMath.validateDateRange("2027-02-10", "2027-02-15"))
        assertNotNull(MoneyMath.validateDateRange("2027-02-20", "2027-02-15"))
        assertNotNull(MoneyMath.validateDateRange("invalid", "2027-02-15"))
        assertEquals(6L, MoneyMath.tripDurationDays("2027-02-10", "2027-02-15"))
        assertEquals(5L, MoneyMath.computeTripCountdownDays("2027-02-15", LocalDate.of(2027, 2, 10)))
    }

    @Test
    fun computeTripHistorySummary_groupsSpendingByCurrency() {
        val trips = listOf(
            Trip("t1", "Jaipur", "Jaipur, India", "2026-01-10", "2026-01-12", 2, 0.0, "Heritage", TripStatus.COMPLETED, "", listOf("Aarav"), emptyList(), currency = "INR"),
            Trip("t2", "Goa", "Goa, India", "2026-03-01", "2026-03-03", 2, 0.0, "Beach", TripStatus.CANCELLED, "", listOf("Aarav"), emptyList(), currency = "INR")
        )
        val expenses = listOf(
            ExpenseItem("e1", "Fort", "Activities", 0.0, "Aarav", ExpenseSplitType.EQUAL, dateLabel = "2026-01-10", tripId = "t1", amountMinor = 150000L, currency = "INR"),
            ExpenseItem("e2", "Duty Free", "Shopping", 0.0, "Aarav", ExpenseSplitType.EQUAL, dateLabel = "2026-01-11", tripId = "t1", amountMinor = 2500L, currency = "USD")
        )
        val summary = MoneyMath.computeTripHistorySummary(trips, expenses)
        assertEquals(2, summary.totalTrips)
        assertEquals(1, summary.completedTrips)
        assertEquals(1, summary.cancelledTrips)
        assertEquals(3L, summary.totalTravelDays) // cancelled excluded
        assertEquals(150000L, summary.spendingByCurrencyMinor["INR"])
        assertEquals(2500L, summary.spendingByCurrencyMinor["USD"])
    }

    @Test
    fun exportExpensesCsv_neutralizesFormulaInjection() {
        val exp = ExpenseItem(
            id = "e1", title = "=CMD|'/C calc'!A0", category = "Food",
            amountUsd = 0.0, paidBy = "Aarav", splitType = ExpenseSplitType.EQUAL,
            dateLabel = "2027-01-01", tripId = "t1", amountMinor = 25050L, currency = "INR",
            notes = "with, comma"
        )
        val csv = MoneyMath.exportExpensesCsv(listOf(exp)) { "Jaipur" }
        assertTrue(csv.contains("\"'=CMD|'/C calc'!A0\""))
        assertTrue(csv.contains("\"250.50\""))
        assertTrue(csv.contains("\"with, comma\""))
    }

    @Test
    fun firestoreMapBuilders_matchBatch3RulesAllowlists() {
        val budget = TripBudget("trip_1", "INR", 500000L, mapOf("Food" to 100000L), 1700000000000L)
        val budgetMap = FirebaseFirestoreRepository.buildTripBudgetMap(budget, 1700000000000L)
        assertEquals(
            setOf("tripId", "currency", "overallMinor", "allocations", "updatedAt"),
            budgetMap.keys
        )

        val expense = ExpenseItem(
            id = "exp_1", title = "Dinner", category = "Food", amountUsd = 0.0,
            paidBy = "Aarav", splitType = ExpenseSplitType.EQUAL, dateLabel = "2027-01-02",
            tripId = "trip_1", amountMinor = 45000L, currency = "INR", paymentMethod = "UPI",
            isShared = true, idempotencyKey = "idem_1", notes = "Thali"
        )
        val expMap = FirebaseFirestoreRepository.buildUserExpenseMap(expense, 1700000000000L)
        val allowed = setOf(
            "id", "tripId", "title", "category", "amountMinor", "currency",
            "expenseDate", "paidBy", "paymentMethod", "isShared", "splitType",
            "idempotencyKey", "notes", "createdAt", "updatedAt"
        )
        assertTrue(expMap.keys.all { it in allowed })
        assertEquals(45000L, expMap["amountMinor"])
        assertEquals("INR", expMap["currency"])
    }
}
