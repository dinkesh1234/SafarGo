package com.example.travelgenie.ui.trips

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class TripsFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var activeFilter: String = "Active" // Active, Drafts, History
    private var historyQuery: String = ""
    private var historySort: String = "Newest"
    private val supportedCurrencies = arrayOf("INR", "USD", "EUR", "GBP")
    private val sortOptions = arrayOf("Newest", "Oldest", "Name A-Z")

    override fun onCreateView(
        inflater: LayoutInflater,
        container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        body = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, SafarGoUi.dp(ctx, 108))
        }
        scroll.addView(body)
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        viewModel.expenses.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val headerRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        headerRow.addView(TextView(ctx).apply {
            text = "My Trips"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        headerRow.addView(SafarGoUi.liquidGlassButton(ctx, "Budget") {
            nav.openBudget()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        headerRow.addView(SafarGoUi.neoTactileButton(ctx, "+ New") {
            openTripDialog(null)
        })
        body.addView(headerRow)

        // Filter Chips: Active / Drafts / History & Reports
        val tabRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        listOf("Active", "Drafts", "History").forEach { tab ->
            tabRow.addView(SafarGoUi.glassChip(ctx, if (tab == "History") "History & Reports" else tab, activeFilter == tab) {
                activeFilter = tab
                render()
            })
        }
        body.addView(tabRow)

        val allTrips = viewModel.trips.value.orEmpty()
        val allExpenses = viewModel.expenses.value.orEmpty()

        if (activeFilter == "History") {
            renderHistoryAndReports(ctx, nav, allTrips, allExpenses)
            return
        }

        val visibleTrips = when (activeFilter) {
            "Drafts" -> allTrips.filter { it.isDraft }
            else -> allTrips.filter {
                !it.isDraft && it.status != TripStatus.COMPLETED && it.status != TripStatus.CANCELLED
            }
        }

        if (visibleTrips.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    if (activeFilter == "Drafts") "No saved draft trips" else "No active trips",
                    "Create a trip with dates, travelers, accommodation, and budget.",
                    "Create Trip"
                ) { openTripDialog(null) }
            )
            return
        }

        visibleTrips.forEach { trip ->
            body.addView(buildTripCard(ctx, nav, trip, allExpenses, isHistory = false))
        }
    }

    private fun renderHistoryAndReports(
        ctx: android.content.Context,
        nav: SafarGoNavigator,
        allTrips: List<Trip>,
        allExpenses: List<com.example.travelgenie.data.model.ExpenseItem>
    ) {
        val historyTrips = allTrips.filter {
            it.status == TripStatus.COMPLETED || it.status == TripStatus.CANCELLED
        }
        val summary = MoneyMath.computeTripHistorySummary(historyTrips.ifEmpty { allTrips }, allExpenses)

        val reportCard = SafarGoUi.liquidGlassCard(ctx, 16)
        reportCard.addView(TextView(ctx).apply {
            text = "Travel History Summary (Deterministic)"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        val spendingText = if (summary.spendingByCurrencyMinor.isEmpty()) {
            "No expenses recorded"
        } else {
            summary.spendingByCurrencyMinor.entries.joinToString(" • ") { (curr, minor) ->
                MoneyMath.formatMinor(minor, curr)
            }
        }
        reportCard.addView(TextView(ctx).apply {
            text = "Trips analyzed: ${summary.totalTrips} (Completed: ${summary.completedTrips}, Cancelled: ${summary.cancelledTrips})\n" +
                "Unique destinations: ${summary.uniqueDestinations}\n" +
                "Total travel days: ${summary.totalTravelDays}\n" +
                "Recorded spending: $spendingText"
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 8))
        })

        if (summary.tripsByYear.isNotEmpty()) {
            val yearLine = summary.tripsByYear.entries.joinToString(" | ") { "${it.key}: ${it.value}" }
            reportCard.addView(TextView(ctx).apply {
                text = "By Year — $yearLine"
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
        }
        if (summary.tripsByMonth.isNotEmpty()) {
            val monthLine = summary.tripsByMonth.entries.take(6).joinToString(" | ") { "${it.key}: ${it.value}" }
            reportCard.addView(TextView(ctx).apply {
                text = "By Month — $monthLine"
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 8))
            })
        }

        reportCard.addView(SafarGoUi.liquidGlassButton(ctx, "Share Travel Report") {
            val reportText = buildString {
                appendLine("SafarGo Travel History Report")
                appendLine("Trips: ${summary.totalTrips} (Completed: ${summary.completedTrips}, Cancelled: ${summary.cancelledTrips})")
                appendLine("Destinations visited: ${summary.uniqueDestinations}")
                appendLine("Travel days: ${summary.totalTravelDays}")
                appendLine("Recorded spending (grouped by currency): $spendingText")
            }
            val intent = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_TEXT, reportText)
            }
            startActivity(Intent.createChooser(intent, "Share Travel Report"))
        })
        body.addView(reportCard)

        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search trip history...", historyQuery) { q ->
                historyQuery = q
                render()
            }
        )
        val sortScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        val sortRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        sortOptions.forEach { opt ->
            sortRow.addView(SafarGoUi.glassChip(ctx, opt, historySort == opt) {
                historySort = opt
                render()
            })
        }
        sortScroll.addView(sortRow)
        body.addView(sortScroll)

        val q = historyQuery.trim().lowercase()
        val filtered = historyTrips.filter {
            q.isEmpty() || it.name.lowercase().contains(q) || it.destination.lowercase().contains(q)
        }.let { list ->
            when (historySort) {
                "Oldest" -> list.sortedBy { it.startDate }
                "Name A-Z" -> list.sortedBy { it.name }
                else -> list.sortedByDescending { it.startDate }
            }
        }

        if (filtered.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No completed or cancelled trips yet",
                    "Mark a trip as Completed or Cancelled from its details screen to build your travel history."
                )
            )
            return
        }

        filtered.forEach { trip ->
            body.addView(buildTripCard(ctx, nav, trip, allExpenses, isHistory = true))
        }
    }

    private fun buildTripCard(
        ctx: android.content.Context,
        nav: SafarGoNavigator,
        trip: Trip,
        allExpenses: List<com.example.travelgenie.data.model.ExpenseItem>,
        isHistory: Boolean
    ): LinearLayout {
        val card = SafarGoUi.liquidGlassCard(ctx, 16)
        val countdown = if (!isHistory) MoneyMath.computeTripCountdownDays(trip.startDate) else null
        val countdownTag = when {
            countdown == null -> ""
            countdown > 0 -> " • In ${countdown}d"
            countdown == 0L -> " • Starts today"
            else -> " • Started ${-countdown}d ago"
        }
        val statusLabel = if (trip.isDraft) "DRAFT" else trip.status.label.uppercase()
        card.addView(TextView(ctx).apply {
            text = "$statusLabel • ${trip.category}$countdownTag"
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(
                ContextCompat.getColor(
                    ctx,
                    if (trip.status == TripStatus.CANCELLED) R.color.danger_red else R.color.primary_action
                )
            )
        })
        card.addView(TextView(ctx).apply {
            text = trip.name
            textSize = 17f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
        })
        val days = MoneyMath.tripDurationDays(trip.startDate, trip.endDate)
        card.addView(TextView(ctx).apply {
            text = "${trip.destination} • ${trip.startDate} → ${trip.endDate}" + if (days > 0) " (${days}d)" else ""
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 3), 0, SafarGoUi.dp(ctx, 4))
        })
        val spentMinor = allExpenses
            .filter { it.tripId == trip.id && it.currency.equals(trip.currency, ignoreCase = true) }
            .sumOf { it.effectiveAmountMinor() }
        val plannedStr = MoneyMath.formatMinor(trip.effectiveBudgetMinor(), trip.currency)
        val spentStr = MoneyMath.formatMinor(spentMinor, trip.currency)
        card.addView(TextView(ctx).apply {
            text = "${trip.travelersCount} travelers • Planned $plannedStr • Actual $spentStr • ${trip.activities.size} activities"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })

        val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        if (isHistory) {
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Recreate") {
                val created = viewModel.duplicateTrip(trip.id, "(Recreate)")
                if (created != null) {
                    Toast.makeText(ctx, "Recreated as draft: ${created.name}", Toast.LENGTH_SHORT).show()
                    activeFilter = "Drafts"
                    render()
                }
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
        } else {
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Edit") {
                openTripDialog(trip)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
        }
        row.addView(SafarGoUi.neoTactileButton(ctx, "Open Details") {
            nav.openTripDetail(trip.id)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        card.addView(row)
        return card
    }

    private fun openTripDialog(existing: Trip?) {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        scroll.addView(form)

        val etName = EditText(ctx).apply {
            hint = "Trip Name *"
            setText(existing?.name ?: "")
        }
        val etDest = EditText(ctx).apply {
            hint = "Destination *"
            setText(existing?.destination ?: "")
        }
        val pickDestBtn = SafarGoUi.liquidGlassButton(ctx, "Pick from Explore / Packages") {
            val destOptions = viewModel.destinations.value.orEmpty()
                .map { "${it.location}, ${it.state.ifBlank { it.country }}" }
                .distinct()
                .toTypedArray()
            if (destOptions.isEmpty()) return@liquidGlassButton
            AlertDialog.Builder(ctx)
                .setTitle("Select Destination")
                .setItems(destOptions) { _, which ->
                    etDest.setText(destOptions[which])
                    if (etName.text.isNullOrBlank()) etName.setText("${destOptions[which].substringBefore(",")} Trip")
                }
                .show()
        }
        val etStart = EditText(ctx).apply {
            hint = "Start Date (YYYY-MM-DD) *"
            setText(existing?.startDate ?: "2027-02-15")
        }
        val etEnd = EditText(ctx).apply {
            hint = "End Date (YYYY-MM-DD) *"
            setText(existing?.endDate ?: "2027-02-20")
        }
        val etTravelers = EditText(ctx).apply {
            hint = "Travelers count *"
            setText((existing?.travelersCount ?: 2).toString())
            inputType = InputType.TYPE_CLASS_NUMBER
        }
        var selectedCurrency = existing?.currency ?: viewModel.profile.value?.preferredCurrency ?: "INR"
        val currencyBtn = SafarGoUi.liquidGlassButton(ctx, "Currency: $selectedCurrency") {}
        currencyBtn.setOnClickListener {
            val idx = supportedCurrencies.indexOf(selectedCurrency).coerceAtLeast(0)
            AlertDialog.Builder(ctx)
                .setTitle("Trip Currency")
                .setSingleChoiceItems(supportedCurrencies, idx) { d, which ->
                    selectedCurrency = supportedCurrencies[which]
                    currencyBtn.text = "Currency: $selectedCurrency"
                    d.dismiss()
                }
                .show()
        }
        val etBudget = EditText(ctx).apply {
            hint = "Planned Budget (e.g., 25000.00)"
            inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
            val minor = existing?.effectiveBudgetMinor() ?: 0L
            if (minor > 0L) setText(String.format(java.util.Locale.US, "%.2f", minor / 100.0))
        }
        val etCategory = EditText(ctx).apply {
            hint = "Category (Culture, Heritage, Beach...)"
            setText(existing?.category ?: "Culture")
        }
        val etAccommodation = EditText(ctx).apply {
            hint = "Accommodation details (optional)"
            setText(existing?.accommodation ?: "")
        }
        val etTransport = EditText(ctx).apply {
            hint = "Transportation details (optional)"
            setText(existing?.transportation ?: "")
        }
        val etReminders = EditText(ctx).apply {
            hint = "Reminders (optional)"
            setText(existing?.reminders ?: "")
        }
        val etNotes = EditText(ctx).apply {
            hint = "Notes (optional)"
            setText(existing?.notes ?: "")
        }
        val draftSwitch = Switch(ctx).apply {
            text = "Save as Draft"
            isChecked = existing?.isDraft ?: false
        }

        listOf(
            etName, etDest, pickDestBtn, etStart, etEnd, etTravelers,
            currencyBtn, etBudget, etCategory, etAccommodation, etTransport, etReminders, etNotes, draftSwitch
        ).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle(if (existing == null) "Create Trip" else "Edit Trip")
            .setView(scroll)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val name = etName.text.toString().trim()
                val dest = etDest.text.toString().trim()
                if (name.isEmpty()) {
                    etName.error = "Trip name required"
                    return@setOnClickListener
                }
                if (dest.isEmpty()) {
                    etDest.error = "Destination required"
                    return@setOnClickListener
                }
                val dateError = MoneyMath.validateDateRange(etStart.text.toString(), etEnd.text.toString())
                if (dateError != null) {
                    etEnd.error = dateError
                    return@setOnClickListener
                }
                val travelers = etTravelers.text.toString().toIntOrNull()
                if (travelers == null || travelers < 1) {
                    etTravelers.error = "Enter at least 1 traveler"
                    return@setOnClickListener
                }
                val budgetRaw = etBudget.text.toString().trim()
                val budgetMinor = if (budgetRaw.isEmpty()) 0L else MoneyMath.parseToMinorUnits(budgetRaw)
                if (budgetMinor == null) {
                    etBudget.error = "Enter a valid non-negative amount"
                    return@setOnClickListener
                }
                viewModel.saveTrip(
                    editingId = existing?.id,
                    name = name,
                    destination = dest,
                    startDate = etStart.text.toString().trim(),
                    endDate = etEnd.text.toString().trim(),
                    travelersCount = travelers,
                    budgetUsd = MoneyMath.minorToDouble(budgetMinor),
                    category = etCategory.text.toString(),
                    status = existing?.status ?: TripStatus.UPCOMING,
                    notes = etNotes.text.toString(),
                    currency = selectedCurrency,
                    budgetMinor = budgetMinor,
                    accommodation = etAccommodation.text.toString(),
                    transportation = etTransport.text.toString(),
                    reminders = etReminders.text.toString(),
                    isDraft = draftSwitch.isChecked
                )
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
