package com.example.travelgenie.data.finance

import com.example.travelgenie.data.model.BudgetCategory
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripBudget
import com.example.travelgenie.data.model.TripStatus
import java.math.BigDecimal
import java.math.RoundingMode
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import java.util.Locale

data class CategoryBudgetBreakdown(
    val category: String,
    val plannedMinor: Long,
    val spentMinor: Long,
    val remainingMinor: Long,
    val utilizationPercent: Int,
    val isOverspent: Boolean
)

data class TripBudgetSummary(
    val tripId: String,
    val currency: String,
    val overallMinor: Long,
    val allocatedMinor: Long,
    val unallocatedMinor: Long,
    val spentMinor: Long,
    val remainingMinor: Long,
    val utilizationPercent: Int,
    val isOverspent: Boolean,
    val incompatibleCurrencies: List<String>,
    val categoryBreakdown: List<CategoryBudgetBreakdown>,
    val dailySpentMinor: Map<String, Long>
) {
    val hasCurrencyMismatch: Boolean get() = incompatibleCurrencies.isNotEmpty()
}

data class TripHistorySummary(
    val totalTrips: Int,
    val completedTrips: Int,
    val cancelledTrips: Int,
    val uniqueDestinations: Int,
    val totalTravelDays: Long,
    val spendingByCurrencyMinor: Map<String, Long>,
    val tripsByMonth: Map<String, Int>,
    val tripsByYear: Map<String, Int>
)

/**
 * Deterministic financial & date calculation engine using integer minor units (Long).
 * Avoids floating-point rounding drift and NEVER mixes incompatible currencies or fabricates FX rates.
 */
object MoneyMath {

    private val ISO_DATE_REGEX = Regex("^\\d{4}-\\d{2}-\\d{2}$")

    fun currencySymbol(currency: String): String = when (currency.uppercase(Locale.US)) {
        "INR" -> "₹"
        "USD" -> "$"
        "EUR" -> "€"
        "GBP" -> "£"
        else -> "${currency.uppercase(Locale.US)} "
    }

    /**
     * Parses a user-entered decimal amount (e.g., "1250.50") into exact integer minor units (125050).
     * Returns null on invalid, NaN, infinite, or negative input.
     */
    fun parseToMinorUnits(raw: String): Long? {
        val clean = raw.trim().replace(",", "")
        if (clean.isEmpty()) return null
        return try {
            val bd = BigDecimal(clean)
            if (bd < BigDecimal.ZERO) return null
            bd.movePointRight(2)
                .setScale(0, RoundingMode.HALF_UP)
                .longValueExact()
        } catch (_: Exception) {
            null
        }
    }

    fun doubleToMinorUnits(amount: Double): Long {
        if (!amount.isFinite() || amount <= 0.0) return 0L
        return BigDecimal.valueOf(amount)
            .movePointRight(2)
            .setScale(0, RoundingMode.HALF_UP)
            .longValueExact()
    }

    fun minorToDouble(minor: Long): Double =
        BigDecimal.valueOf(minor, 2).toDouble()

    fun formatMinor(amountMinor: Long, currency: String): String {
        val isNegative = amountMinor < 0
        val absMinor = kotlin.math.abs(amountMinor)
        val major = absMinor / 100
        val cents = absMinor % 100
        val formatted = String.format(Locale.US, "%,d.%02d", major, cents)
        val symbol = currencySymbol(currency)
        return if (isNegative) "-$symbol$formatted" else "$symbol$formatted"
    }

    fun normalizeCategoryKey(raw: String): String {
        val lower = raw.trim().lowercase(Locale.US)
        return when {
            lower.contains("accom") || lower.contains("stay") || lower.contains("hotel") ->
                BudgetCategory.ACCOMMODATION.label
            lower.contains("trans") || lower.contains("flight") || lower.contains("train") ||
                lower.contains("bus") || lower.contains("cab") || lower.contains("car") ->
                BudgetCategory.TRANSPORTATION.label
            lower.contains("food") || lower.contains("din") || lower.contains("meal") || lower.contains("cafe") ->
                BudgetCategory.FOOD.label
            lower.contains("activ") || lower.contains("tour") || lower.contains("entry") || lower.contains("sight") ->
                BudgetCategory.ACTIVITIES.label
            lower.contains("shop") || lower.contains("souv") ->
                BudgetCategory.SHOPPING.label
            else -> BudgetCategory.MISCELLANEOUS.label
        }
    }

    fun computeBudgetSummary(
        budget: TripBudget,
        expenses: List<ExpenseItem>
    ): TripBudgetSummary {
        val targetCurrency = budget.currency.uppercase(Locale.US)
        val compatible = mutableListOf<ExpenseItem>()
        val incompatibleCurrencies = mutableSetOf<String>()

        expenses.forEach { exp ->
            val expCurr = exp.currency.uppercase(Locale.US)
            if (expCurr == targetCurrency) {
                compatible.add(exp)
            } else {
                incompatibleCurrencies.add(expCurr)
            }
        }

        val spentByCategory = mutableMapOf<String, Long>()
        val dailySpent = sortedMapOf<String, Long>()
        var totalSpentMinor = 0L

        compatible.forEach { exp ->
            val minor = exp.effectiveAmountMinor()
            totalSpentMinor += minor
            val catKey = normalizeCategoryKey(exp.category)
            spentByCategory[catKey] = (spentByCategory[catKey] ?: 0L) + minor
            val dateKey = exp.dateLabel.trim().ifEmpty { "Unspecified" }
            dailySpent[dateKey] = (dailySpent[dateKey] ?: 0L) + minor
        }

        val breakdown = BudgetCategory.values().map { cat ->
            val planned = (budget.allocations[cat.label] ?: 0L).coerceAtLeast(0L)
            val spent = spentByCategory[cat.label] ?: 0L
            val remaining = planned - spent
            val util = if (planned > 0L) ((spent * 100L) / planned).toInt() else if (spent > 0L) 100 else 0
            CategoryBudgetBreakdown(
                category = cat.label,
                plannedMinor = planned,
                spentMinor = spent,
                remainingMinor = remaining,
                utilizationPercent = util,
                isOverspent = if (planned > 0L) spent > planned else false
            )
        }

        val allocatedMinor = budget.allocations.values.sumOf { it.coerceAtLeast(0L) }
        val overallMinor = budget.overallMinor.coerceAtLeast(0L)
        val unallocatedMinor = overallMinor - allocatedMinor
        val remainingMinor = overallMinor - totalSpentMinor
        val utilPercent = if (overallMinor > 0L) {
            ((totalSpentMinor * 100L) / overallMinor).toInt()
        } else if (totalSpentMinor > 0L) 100 else 0

        return TripBudgetSummary(
            tripId = budget.tripId,
            currency = targetCurrency,
            overallMinor = overallMinor,
            allocatedMinor = allocatedMinor,
            unallocatedMinor = unallocatedMinor,
            spentMinor = totalSpentMinor,
            remainingMinor = remainingMinor,
            utilizationPercent = utilPercent,
            isOverspent = overallMinor > 0L && totalSpentMinor > overallMinor,
            incompatibleCurrencies = incompatibleCurrencies.sorted(),
            categoryBreakdown = breakdown,
            dailySpentMinor = dailySpent
        )
    }

    fun computeTripHistorySummary(
        trips: List<Trip>,
        expenses: List<ExpenseItem>
    ): TripHistorySummary {
        val completed = trips.count { it.status == TripStatus.COMPLETED }
        val cancelled = trips.count { it.status == TripStatus.CANCELLED }
        val uniqueDestinations = trips
            .map { it.destination.trim().lowercase(Locale.US) }
            .filter { it.isNotEmpty() }
            .toSet()
            .size
        val travelDays = trips
            .filter { it.status != TripStatus.CANCELLED }
            .sumOf { tripDurationDays(it.startDate, it.endDate) }

        val tripIds = trips.map { it.id }.toSet()
        val spendingByCurrency = sortedMapOf<String, Long>()
        expenses.filter { it.tripId in tripIds || tripIds.isEmpty() }.forEach { exp ->
            val curr = exp.currency.uppercase(Locale.US)
            spendingByCurrency[curr] = (spendingByCurrency[curr] ?: 0L) + exp.effectiveAmountMinor()
        }

        val byMonth = sortedMapOf<String, Int>()
        val byYear = sortedMapOf<String, Int>()
        trips.forEach { trip ->
            if (ISO_DATE_REGEX.matches(trip.startDate.trim())) {
                val monthKey = trip.startDate.trim().take(7)
                val yearKey = trip.startDate.trim().take(4)
                byMonth[monthKey] = (byMonth[monthKey] ?: 0) + 1
                byYear[yearKey] = (byYear[yearKey] ?: 0) + 1
            }
        }

        return TripHistorySummary(
            totalTrips = trips.size,
            completedTrips = completed,
            cancelledTrips = cancelled,
            uniqueDestinations = uniqueDestinations,
            totalTravelDays = travelDays,
            spendingByCurrencyMinor = spendingByCurrency,
            tripsByMonth = byMonth,
            tripsByYear = byYear
        )
    }

    fun tripDurationDays(startDate: String, endDate: String): Long {
        return try {
            val s = LocalDate.parse(startDate.trim())
            val e = LocalDate.parse(endDate.trim())
            if (e.isBefore(s)) 0L else ChronoUnit.DAYS.between(s, e) + 1L
        } catch (_: Exception) {
            0L
        }
    }

    /**
     * Validates YYYY-MM-DD dates and ensures endDate >= startDate.
     * Returns null if valid, or a user-facing error message.
     */
    fun validateDateRange(startDate: String, endDate: String): String? {
        val sRaw = startDate.trim()
        val eRaw = endDate.trim()
        if (!ISO_DATE_REGEX.matches(sRaw)) return "Start date must use YYYY-MM-DD format."
        if (!ISO_DATE_REGEX.matches(eRaw)) return "End date must use YYYY-MM-DD format."
        return try {
            val s = LocalDate.parse(sRaw)
            val e = LocalDate.parse(eRaw)
            if (e.isBefore(s)) "End date cannot be earlier than start date." else null
        } catch (_: Exception) {
            "Enter valid calendar dates (YYYY-MM-DD)."
        }
    }

    fun computeTripCountdownDays(startDate: String, today: LocalDate = LocalDate.now()): Long? {
        return try {
            val start = LocalDate.parse(startDate.trim())
            ChronoUnit.DAYS.between(today, start)
        } catch (_: Exception) {
            null
        }
    }

    /**
     * Escapes CSV cells per RFC 4180 and neutralizes spreadsheet formula injection (=, +, -, @).
     */
    fun csvCell(value: String): String {
        val safe = if (value.isNotEmpty() && value[0] in listOf('=', '+', '-', '@', '\t', '\r')) {
            "'$value"
        } else {
            value
        }
        val escaped = safe.replace("\"", "\"\"")
        return "\"$escaped\""
    }

    fun exportExpensesCsv(
        expenses: List<ExpenseItem>,
        tripNameLookup: (String) -> String
    ): String {
        val sb = StringBuilder()
        sb.appendLine("Expense ID,Trip,Title,Category,Amount,Currency,Date,Payment Method,Paid By,Shared,Split Type,Notes")
        expenses.forEach { exp ->
            val minor = exp.effectiveAmountMinor()
            val amountStr = BigDecimal.valueOf(minor, 2).toPlainString()
            sb.appendLine(
                listOf(
                    csvCell(exp.id),
                    csvCell(tripNameLookup(exp.tripId)),
                    csvCell(exp.title),
                    csvCell(exp.category),
                    csvCell(amountStr),
                    csvCell(exp.currency.uppercase(Locale.US)),
                    csvCell(exp.dateLabel),
                    csvCell(exp.paymentMethod),
                    csvCell(exp.paidBy),
                    csvCell(if (exp.isShared) "Yes" else "No"),
                    csvCell(exp.splitType.name),
                    csvCell(exp.notes)
                ).joinToString(",")
            )
        }
        return sb.toString()
    }
}
