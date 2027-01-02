package com.example.travelgenie.ui.budget

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ProgressBar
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
import com.example.travelgenie.data.model.BudgetCategory
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.data.model.TripBudget
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import java.util.Locale

class BudgetFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout

    private var searchQuery: String = ""
    private var categoryFilter: String = "All"
    private var sortBy: String = "Newest"
    private val supportedCurrencies = arrayOf("INR", "USD", "EUR", "GBP")
    private val paymentMethods = arrayOf("UPI", "Card", "Cash", "Bank Transfer")
    private val sortOptions = arrayOf("Newest", "Amount High-Low", "Amount Low-High", "Category")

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
            setPadding(p, p, p, SafarGoUi.dp(ctx, 40))
        }
        scroll.addView(body)
        viewModel.expenses.observe(viewLifecycleOwner) { render() }
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        viewModel.tripBudgets.observe(viewLifecycleOwner) { render() }
        viewModel.selectedBudgetTripId.observe(viewLifecycleOwner) { render() }
        viewModel.financeSyncMessage.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val trips = viewModel.trips.value.orEmpty()
        val activeTripId = viewModel.selectedBudgetTripId.value
            ?.takeIf { id -> trips.any { it.id == id } }
            ?: trips.firstOrNull()?.id
            ?: "trip_1"
        val activeTrip = trips.find { it.id == activeTripId }

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Budget & Expenses",
                activeTrip?.name ?: "Trip finance planner",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.neoTactileButton(ctx, "+ Expense") {
                    openExpenseDialog(activeTripId, activeTrip?.currency ?: "USD", null)
                }
            )
        )

        val syncMsg = viewModel.financeSyncMessage.value
        if (!syncMsg.isNullOrBlank()) {
            body.addView(SafarGoUi.prototypeNoticeBanner(ctx, syncMsg))
        }

        // Trip Selector Chips
        if (trips.isNotEmpty()) {
            val tripScroll = HorizontalScrollView(ctx).apply {
                isHorizontalScrollBarEnabled = false
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 10)
                }
            }
            val tripRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            trips.forEach { trip ->
                tripRow.addView(SafarGoUi.glassChip(ctx, trip.name, trip.id == activeTripId) {
                    viewModel.selectBudgetTrip(trip.id)
                })
            }
            tripScroll.addView(tripRow)
            body.addView(tripScroll)
        }

        val budget = viewModel.getBudgetForTrip(activeTripId)
        val tripExpenses = viewModel.expenses.value.orEmpty().filter { it.tripId == activeTripId }
        val summary = MoneyMath.computeBudgetSummary(budget, tripExpenses)

        // Overall Budget Planner Card
        val summaryCard = SafarGoUi.liquidGlassCard(ctx, 16)
        val topRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        topRow.addView(TextView(ctx).apply {
            text = "Budget Overview (${summary.currency})"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        topRow.addView(SafarGoUi.liquidGlassButton(ctx, "Edit Budget") {
            openEditBudgetDialog(budget)
        })
        summaryCard.addView(topRow)

        summaryCard.addView(metricLine(ctx, "Overall Budget", MoneyMath.formatMinor(summary.overallMinor, summary.currency)))
        summaryCard.addView(metricLine(ctx, "Allocated to Categories", MoneyMath.formatMinor(summary.allocatedMinor, summary.currency)))
        summaryCard.addView(metricLine(
            ctx,
            "Unallocated",
            MoneyMath.formatMinor(summary.unallocatedMinor, summary.currency),
            if (summary.unallocatedMinor < 0) R.color.danger_red else R.color.text_secondary
        ))
        summaryCard.addView(metricLine(ctx, "Spent (${summary.currency} only)", MoneyMath.formatMinor(summary.spentMinor, summary.currency)))
        summaryCard.addView(metricLine(
            ctx,
            "Remaining",
            MoneyMath.formatMinor(summary.remainingMinor, summary.currency),
            if (summary.remainingMinor >= 0) R.color.success_green else R.color.danger_red
        ))

        // Utilization Progress Bar
        val prog = ProgressBar(ctx, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            progress = summary.utilizationPercent.coerceIn(0, 100)
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, SafarGoUi.dp(ctx, 12)).apply {
                topMargin = SafarGoUi.dp(ctx, 8)
                bottomMargin = SafarGoUi.dp(ctx, 4)
            }
        }
        summaryCard.addView(prog)
        summaryCard.addView(TextView(ctx).apply {
            text = "Utilization: ${summary.utilizationPercent}%"
            textSize = 11f
            setTextColor(ContextCompat.getColor(ctx, if (summary.isOverspent) R.color.danger_red else R.color.text_secondary))
        })

        if (summary.isOverspent) {
            summaryCard.addView(TextView(ctx).apply {
                text = "⚠ Overspending warning: expenses exceed planned budget by ${MoneyMath.formatMinor(-summary.remainingMinor, summary.currency)}."
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                setPadding(0, SafarGoUi.dp(ctx, 6), 0, 0)
            })
        }
        if (summary.hasCurrencyMismatch) {
            summaryCard.addView(TextView(ctx).apply {
                text = "ℹ Currency notice: excluded ${summary.incompatibleCurrencies.joinToString(", ")} expense(s) from ${summary.currency} totals. Exchange rates are not fabricated."
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, R.color.warning_amber))
                setPadding(0, SafarGoUi.dp(ctx, 6), 0, 0)
            })
        }
        body.addView(summaryCard)

        // Category-wise Distribution Chart & Progress
        body.addView(SafarGoUi.sectionHeader(ctx, "Category Spending Distribution"))
        val chartCard = SafarGoUi.liquidGlassCard(ctx, 14)
        val maxVal = summary.categoryBreakdown.maxOfOrNull { maxOf(it.plannedMinor, it.spentMinor) }?.coerceAtLeast(1L) ?: 1L
        summary.categoryBreakdown.forEach { cat ->
            val labelRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            labelRow.addView(TextView(ctx).apply {
                text = cat.category
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            val amtText = if (cat.plannedMinor > 0L) {
                "${MoneyMath.formatMinor(cat.spentMinor, summary.currency)} / ${MoneyMath.formatMinor(cat.plannedMinor, summary.currency)}"
            } else {
                MoneyMath.formatMinor(cat.spentMinor, summary.currency)
            }
            labelRow.addView(TextView(ctx).apply {
                text = amtText + if (cat.isOverspent) " ⚠" else ""
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, if (cat.isOverspent) R.color.danger_red else R.color.text_secondary))
            })
            chartCard.addView(labelRow)

            // Crisp horizontal bar proportional to max category spend/allocation
            val barTrack = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                setBackgroundResource(R.drawable.chip_unselected_bg)
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, SafarGoUi.dp(ctx, 8)).apply {
                    topMargin = SafarGoUi.dp(ctx, 3)
                    bottomMargin = SafarGoUi.dp(ctx, 8)
                }
            }
            val ratio = (cat.spentMinor.toFloat() / maxVal.toFloat()).coerceIn(0f, 1f)
            if (ratio > 0f) {
                barTrack.addView(View(ctx).apply {
                    setBackgroundColor(
                        ContextCompat.getColor(ctx, if (cat.isOverspent) R.color.danger_red else R.color.primary_action)
                    )
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, ratio)
                })
                barTrack.addView(View(ctx).apply {
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, (1f - ratio).coerceAtLeast(0f))
                })
            }
            chartCard.addView(barTrack)
        }
        body.addView(chartCard)

        // Daily Spending Summary (when entries exist)
        if (summary.dailySpentMinor.isNotEmpty()) {
            body.addView(SafarGoUi.sectionHeader(ctx, "Daily Spending (${summary.currency})"))
            val dayCard = SafarGoUi.liquidGlassCard(ctx, 14)
            summary.dailySpentMinor.entries.take(7).forEach { (date, minor) ->
                dayCard.addView(metricLine(ctx, date, MoneyMath.formatMinor(minor, summary.currency)))
            }
            body.addView(dayCard)
        }

        // Settlement Summary
        body.addView(SafarGoUi.sectionHeader(ctx, "Group Settlement Summary"))
        val settlements = viewModel.computeSettlements()
        val settleCard = SafarGoUi.liquidGlassCard(ctx, 14)
        settlements.forEach { s ->
            val label = when {
                s.netBalanceUsd > 0.01 -> "${s.memberName}: is owed +$${String.format(Locale.US, "%.2f", s.netBalanceUsd)}"
                s.netBalanceUsd < -0.01 -> "${s.memberName}: owes -$${String.format(Locale.US, "%.2f", -s.netBalanceUsd)}"
                else -> "${s.memberName}: settled ($0.00)"
            }
            settleCard.addView(TextView(ctx).apply {
                text = label
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(ctx, if (s.netBalanceUsd >= 0) R.color.success_green else R.color.warning_amber)
                )
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 3))
            })
        }
        body.addView(settleCard)

        // Expense Search, Filter, Sort & CSV Export
        body.addView(SafarGoUi.sectionHeader(ctx, "Expenses (${tripExpenses.size})", "Export CSV") {
            val lookup = { tid: String -> trips.find { it.id == tid }?.name ?: tid }
            val csv = MoneyMath.exportExpensesCsv(tripExpenses, lookup)
            val intent = Intent(Intent.ACTION_SEND).apply {
                type = "text/csv"
                putExtra(Intent.EXTRA_SUBJECT, "SafarGo Expenses Export")
                putExtra(Intent.EXTRA_TEXT, csv)
            }
            startActivity(Intent.createChooser(intent, "Export Expenses CSV"))
        })

        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search expenses or notes...", searchQuery) { q ->
                searchQuery = q
                render()
            }
        )

        val filterScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        val filterRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        (listOf("All") + BudgetCategory.values().map { it.label }).forEach { cat ->
            filterRow.addView(SafarGoUi.glassChip(ctx, cat, categoryFilter == cat) {
                categoryFilter = cat
                render()
            })
        }
        filterRow.addView(SafarGoUi.glassChip(ctx, "Sort: $sortBy", sortBy != "Newest") {
            AlertDialog.Builder(ctx)
                .setTitle("Sort Expenses")
                .setItems(sortOptions) { _, which ->
                    sortBy = sortOptions[which]
                    render()
                }
                .show()
        })
        filterScroll.addView(filterRow)
        body.addView(filterScroll)

        val q = searchQuery.trim().lowercase(Locale.US)
        val filtered = tripExpenses.filter { exp ->
            val matchCat = categoryFilter == "All" ||
                MoneyMath.normalizeCategoryKey(exp.category).equals(categoryFilter, ignoreCase = true)
            val matchQ = q.isEmpty() ||
                exp.title.lowercase(Locale.US).contains(q) ||
                exp.notes.lowercase(Locale.US).contains(q) ||
                exp.paymentMethod.lowercase(Locale.US).contains(q)
            matchCat && matchQ
        }.let { list ->
            when (sortBy) {
                "Amount High-Low" -> list.sortedByDescending { it.effectiveAmountMinor() }
                "Amount Low-High" -> list.sortedBy { it.effectiveAmountMinor() }
                "Category" -> list.sortedBy { it.category }
                else -> list.sortedByDescending { it.updatedAtMs }
            }
        }

        if (filtered.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No expenses matching filters",
                    "Log an expense or clear filters to view all recorded spending.",
                    "Add Expense"
                ) { openExpenseDialog(activeTripId, budget.currency, null) }
            )
            return
        }

        filtered.forEach { exp ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${exp.category.uppercase()} • ${exp.paymentMethod} • ${if (exp.isShared) "Shared" else "Personal"} • ${exp.dateLabel}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
            card.addView(TextView(ctx).apply {
                text = "${exp.title} — ${MoneyMath.formatMinor(exp.effectiveAmountMinor(), exp.currency)}"
                textSize = 15f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                val notePart = if (exp.notes.isNotBlank()) " • ${exp.notes}" else ""
                text = "Paid by ${exp.paidBy}$notePart"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            })
            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Edit") {
                openExpenseDialog(activeTripId, exp.currency, exp)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row.addView(SafarGoUi.neoTactileButton(ctx, "Delete", isDanger = true) {
                AlertDialog.Builder(ctx)
                    .setTitle("Delete Expense")
                    .setMessage("Remove \"${exp.title}\"? Your remaining budget will recalculate immediately.")
                    .setPositiveButton("Delete") { _, _ -> viewModel.deleteExpense(exp.id) }
                    .setNegativeButton("Cancel", null)
                    .show()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row)
            body.addView(card)
        }
    }

    private fun metricLine(
        ctx: android.content.Context,
        label: String,
        value: String,
        valueColorRes: Int = R.color.text_primary
    ): LinearLayout = LinearLayout(ctx).apply {
        orientation = LinearLayout.HORIZONTAL
        setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 2))
        addView(TextView(ctx).apply {
            text = label
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        addView(TextView(ctx).apply {
            text = value
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, valueColorRes))
        })
    }

    private fun openEditBudgetDialog(current: TripBudget) {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        scroll.addView(form)

        var selectedCurrency = current.currency
        val currBtn = SafarGoUi.liquidGlassButton(ctx, "Currency: $selectedCurrency") {}
        currBtn.setOnClickListener {
            val idx = supportedCurrencies.indexOf(selectedCurrency).coerceAtLeast(0)
            AlertDialog.Builder(ctx)
                .setTitle("Budget Currency")
                .setSingleChoiceItems(supportedCurrencies, idx) { d, which ->
                    selectedCurrency = supportedCurrencies[which]
                    currBtn.text = "Currency: $selectedCurrency"
                    d.dismiss()
                }
                .show()
        }
        form.addView(currBtn)

        val etOverall = EditText(ctx).apply {
            hint = "Overall Trip Budget"
            inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
            setText(String.format(Locale.US, "%.2f", current.overallMinor / 100.0))
        }
        form.addView(etOverall)

        val allocInputs = LinkedHashMap<String, EditText>()
        BudgetCategory.values().forEach { cat ->
            val et = EditText(ctx).apply {
                hint = "${cat.label} limit"
                inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
                val m = current.allocations[cat.label] ?: 0L
                if (m > 0L) setText(String.format(Locale.US, "%.2f", m / 100.0))
            }
            allocInputs[cat.label] = et
            form.addView(et)
        }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Plan Trip Budget")
            .setView(scroll)
            .setPositiveButton("Save Budget", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val overallMinor = MoneyMath.parseToMinorUnits(etOverall.text.toString())
                if (overallMinor == null) {
                    etOverall.error = "Enter a valid non-negative amount"
                    return@setOnClickListener
                }
                val allocations = LinkedHashMap<String, Long>()
                for ((label, et) in allocInputs) {
                    val raw = et.text.toString().trim()
                    if (raw.isEmpty()) continue
                    val m = MoneyMath.parseToMinorUnits(raw)
                    if (m == null) {
                        et.error = "Invalid amount"
                        return@setOnClickListener
                    }
                    allocations[label] = m
                }
                viewModel.saveTripBudget(current.tripId, selectedCurrency, overallMinor, allocations)
                dialog.dismiss()
            }
        }
        dialog.show()
    }

    private fun openExpenseDialog(tripId: String, defaultCurrency: String, existing: ExpenseItem?) {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        scroll.addView(form)

        val attemptKey = existing?.idempotencyKey ?: "idem_${System.currentTimeMillis()}"
        val etTitle = EditText(ctx).apply {
            hint = "Expense Title *"
            setText(existing?.title ?: "")
        }
        var selectedCategory = existing?.category ?: BudgetCategory.FOOD.label
        val catBtn = SafarGoUi.liquidGlassButton(ctx, "Category: $selectedCategory") {}
        catBtn.setOnClickListener {
            val opts = BudgetCategory.values().map { it.label }.toTypedArray()
            AlertDialog.Builder(ctx)
                .setTitle("Expense Category")
                .setItems(opts) { _, which ->
                    selectedCategory = opts[which]
                    catBtn.text = "Category: $selectedCategory"
                }
                .show()
        }
        var selectedCurrency = existing?.currency ?: defaultCurrency
        val currBtn = SafarGoUi.liquidGlassButton(ctx, "Currency: $selectedCurrency") {}
        currBtn.setOnClickListener {
            AlertDialog.Builder(ctx)
                .setTitle("Currency")
                .setItems(supportedCurrencies) { _, which ->
                    selectedCurrency = supportedCurrencies[which]
                    currBtn.text = "Currency: $selectedCurrency"
                }
                .show()
        }
        val etAmount = EditText(ctx).apply {
            hint = "Amount *"
            inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
            val m = existing?.effectiveAmountMinor() ?: 0L
            if (m > 0L) setText(String.format(Locale.US, "%.2f", m / 100.0))
        }
        val etDate = EditText(ctx).apply {
            hint = "Date (YYYY-MM-DD)"
            setText(existing?.dateLabel ?: java.time.LocalDate.now().toString())
        }
        var selectedPayment = existing?.paymentMethod ?: paymentMethods.first()
        val payBtn = SafarGoUi.liquidGlassButton(ctx, "Payment: $selectedPayment") {}
        payBtn.setOnClickListener {
            AlertDialog.Builder(ctx)
                .setTitle("Payment Method")
                .setItems(paymentMethods) { _, which ->
                    selectedPayment = paymentMethods[which]
                    payBtn.text = "Payment: $selectedPayment"
                }
                .show()
        }
        val etPaidBy = EditText(ctx).apply {
            hint = "Paid By"
            setText(existing?.paidBy ?: viewModel.profile.value?.name ?: "You")
        }
        val sharedSwitch = Switch(ctx).apply {
            text = "Shared group expense"
            isChecked = existing?.isShared ?: false
        }
        val etNotes = EditText(ctx).apply {
            hint = "Notes (optional)"
            setText(existing?.notes ?: "")
        }

        listOf(etTitle, catBtn, currBtn, etAmount, etDate, payBtn, etPaidBy, sharedSwitch, etNotes).forEach {
            form.addView(it)
        }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle(if (existing == null) "Add Expense" else "Edit Expense")
            .setView(scroll)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val title = etTitle.text.toString().trim()
                val amountMinor = MoneyMath.parseToMinorUnits(etAmount.text.toString())
                if (title.isEmpty()) {
                    etTitle.error = "Title required"
                    return@setOnClickListener
                }
                if (amountMinor == null || amountMinor <= 0L) {
                    etAmount.error = "Enter a valid amount > 0"
                    return@setOnClickListener
                }
                val saved = viewModel.saveExpenseMinor(
                    editingId = existing?.id,
                    tripId = tripId,
                    title = title,
                    category = selectedCategory,
                    amountMinor = amountMinor,
                    currency = selectedCurrency,
                    dateLabel = etDate.text.toString(),
                    paymentMethod = selectedPayment,
                    paidBy = etPaidBy.text.toString(),
                    isShared = sharedSwitch.isChecked,
                    splitType = existing?.splitType ?: ExpenseSplitType.EQUAL,
                    idempotencyKey = attemptKey,
                    notes = etNotes.text.toString()
                )
                if (!saved) {
                    Toast.makeText(ctx, "Duplicate expense ignored.", Toast.LENGTH_SHORT).show()
                }
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
