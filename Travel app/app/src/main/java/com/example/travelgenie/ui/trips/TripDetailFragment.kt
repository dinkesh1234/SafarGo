package com.example.travelgenie.ui.trips

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.CheckBox
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.data.model.ItineraryActivity
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class TripDetailFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout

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
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        viewModel.expenses.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val tripId = viewModel.selectedTripId.value
        val trip = viewModel.trips.value.orEmpty().find { it.id == tripId }
        if (trip == null) {
            body.addView(SafarGoUi.errorState(ctx, "Trip not found.") { nav.navigateBack() })
            return
        }

        val countdown = MoneyMath.computeTripCountdownDays(trip.startDate)
        val subtitle = buildString {
            append("${trip.destination} • ${trip.startDate} → ${trip.endDate}")
            if (countdown != null && trip.status != TripStatus.COMPLETED && trip.status != TripStatus.CANCELLED) {
                append(if (countdown > 0) " • In ${countdown}d" else if (countdown == 0L) " • Today" else " • Day ${-countdown + 1}")
            }
        }
        body.addView(SafarGoUi.subScreenTopBar(ctx, trip.name, subtitle, onBack = { nav.navigateBack() }))

        // Overview & Status Card
        val overview = SafarGoUi.liquidGlassCard(ctx, 16)
        val spentMinor = viewModel.expenses.value.orEmpty()
            .filter { it.tripId == trip.id && it.currency.equals(trip.currency, ignoreCase = true) }
            .sumOf { it.effectiveAmountMinor() }
        overview.addView(TextView(ctx).apply {
            text = "${if (trip.isDraft) "Draft" else trip.status.label} • ${trip.category} • ${trip.travelersCount} travelers"
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        overview.addView(TextView(ctx).apply {
            text = "Planned: ${MoneyMath.formatMinor(trip.effectiveBudgetMinor(), trip.currency)} • Actual Spent: ${MoneyMath.formatMinor(spentMinor, trip.currency)}"
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 6))
        })
        if (trip.accommodation.isNotBlank()) {
            overview.addView(detailLine(ctx, "Accommodation: ${trip.accommodation}"))
        }
        if (trip.transportation.isNotBlank()) {
            overview.addView(detailLine(ctx, "Transportation: ${trip.transportation}"))
        }
        if (trip.reminders.isNotBlank()) {
            overview.addView(detailLine(ctx, "Reminders: ${trip.reminders}"))
        }
        if (trip.notes.isNotBlank()) {
            overview.addView(detailLine(ctx, "Notes: ${trip.notes}"))
        }
        overview.addView(TextView(ctx).apply {
            text = "Members: ${trip.members.joinToString(", ")}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 10))
        })

        // Status chips
        val statusScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        val statusRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        TripStatus.values().forEach { st ->
            statusRow.addView(SafarGoUi.glassChip(ctx, st.label, !trip.isDraft && trip.status == st) {
                viewModel.updateTripStatus(trip.id, st)
                Toast.makeText(ctx, "Status updated to ${st.label}", Toast.LENGTH_SHORT).show()
            })
        }
        statusScroll.addView(statusRow)
        overview.addView(statusScroll)

        // Action Buttons
        val actionsRow1 = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        actionsRow1.addView(SafarGoUi.neoTactileButton(ctx, "Trip Budget") {
            viewModel.selectBudgetTrip(trip.id)
            nav.openBudget()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        actionsRow1.addView(SafarGoUi.liquidGlassButton(ctx, "Share") {
            val summary = buildString {
                appendLine("${trip.name} (${trip.destination})")
                appendLine("Dates: ${trip.startDate} to ${trip.endDate}")
                appendLine("Status: ${trip.status.label}")
                appendLine("Planned Budget: ${MoneyMath.formatMinor(trip.effectiveBudgetMinor(), trip.currency)}")
                if (trip.activities.isNotEmpty()) {
                    appendLine("\nItinerary:")
                    trip.activities.forEach { appendLine("- Day ${it.dayNumber} (${it.timeLabel}): ${it.title}") }
                }
            }
            val intent = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_TEXT, summary)
            }
            startActivity(Intent.createChooser(intent, "Share trip"))
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        overview.addView(actionsRow1)

        val actionsRow2 = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        actionsRow2.addView(SafarGoUi.liquidGlassButton(ctx, "Duplicate") {
            val copy = viewModel.duplicateTrip(trip.id)
            if (copy != null) {
                Toast.makeText(ctx, "Duplicated as ${copy.name}", Toast.LENGTH_SHORT).show()
                nav.navigateBack()
            }
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        actionsRow2.addView(SafarGoUi.liquidGlassButton(ctx, "Map Preview") {
            nav.openMaps()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        overview.addView(actionsRow2)
        body.addView(overview)

        // Packing Checklist
        body.addView(SafarGoUi.sectionHeader(ctx, "Packing Checklist (${trip.packingList.count { it.isPacked }}/${trip.packingList.size})", "+ Add") {
            openAddPackingDialog(trip.id)
        })
        val packCard = SafarGoUi.liquidGlassCard(ctx, 14)
        if (trip.packingList.isEmpty()) {
            packCard.addView(detailLine(ctx, "No items added yet. Tap + Add to track travel essentials."))
        } else {
            trip.packingList.forEach { item ->
                val row = LinearLayout(ctx).apply {
                    orientation = LinearLayout.HORIZONTAL
                    gravity = Gravity.CENTER_VERTICAL
                }
                row.addView(CheckBox(ctx).apply {
                    text = item.label
                    isChecked = item.isPacked
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                    setOnCheckedChangeListener { _, _ -> viewModel.togglePackingItem(trip.id, item.id) }
                })
                row.addView(TextView(ctx).apply {
                    text = "Remove"
                    textSize = 11f
                    setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                    setPadding(SafarGoUi.dp(ctx, 8), SafarGoUi.dp(ctx, 4), SafarGoUi.dp(ctx, 4), SafarGoUi.dp(ctx, 4))
                    setOnClickListener { viewModel.deletePackingItem(trip.id, item.id) }
                })
                packCard.addView(row)
            }
        }
        body.addView(packCard)

        // Day-wise Itinerary (Add, Edit, Delete, Reorder)
        body.addView(SafarGoUi.sectionHeader(ctx, "Day-wise Itinerary", "+ Add Activity") {
            openActivityDialog(trip.id, null)
        })
        if (trip.activities.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No itinerary activities",
                    "Add activities to build your day-by-day schedule.",
                    "Add Activity"
                ) { openActivityDialog(trip.id, null) }
            )
        } else {
            trip.activities.forEachIndexed { idx, act ->
                val actCard = SafarGoUi.liquidGlassCard(ctx, 14)
                actCard.addView(TextView(ctx).apply {
                    text = "Day ${act.dayNumber} • ${act.timeLabel} • ${act.category}"
                    textSize = 11f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                })
                actCard.addView(TextView(ctx).apply {
                    text = act.title
                    textSize = 15f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                    setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
                })
                if (act.location.isNotBlank()) {
                    actCard.addView(detailLine(ctx, act.location))
                }
                val ctrl = LinearLayout(ctx).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
                }
                if (idx > 0) {
                    ctrl.addView(SafarGoUi.glassChip(ctx, "↑ Up", false) {
                        viewModel.moveItineraryActivity(trip.id, act.id, -1)
                    })
                }
                if (idx < trip.activities.lastIndex) {
                    ctrl.addView(SafarGoUi.glassChip(ctx, "↓ Down", false) {
                        viewModel.moveItineraryActivity(trip.id, act.id, 1)
                    })
                }
                ctrl.addView(SafarGoUi.glassChip(ctx, "Edit", false) {
                    openActivityDialog(trip.id, act)
                })
                ctrl.addView(SafarGoUi.glassChip(ctx, "Delete", false) {
                    viewModel.deleteItineraryActivity(trip.id, act.id)
                })
                actCard.addView(ctrl)
                body.addView(actCard)
            }
        }
    }

    private fun detailLine(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 13f
        setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        setPadding(0, SafarGoUi.dp(ctx, 2), 0, 0)
    }

    private fun openAddPackingDialog(tripId: String) {
        val ctx = requireContext()
        val input = EditText(ctx).apply { hint = "e.g., Passport, Charger, Jacket" }
        AlertDialog.Builder(ctx)
            .setTitle("Add Packing Item")
            .setView(input)
            .setPositiveButton("Add") { _, _ ->
                viewModel.addPackingItem(tripId, input.text.toString())
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun openActivityDialog(tripId: String, existing: ItineraryActivity?) {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etDay = EditText(ctx).apply {
            hint = "Day Number"
            setText((existing?.dayNumber ?: 1).toString())
        }
        val etTime = EditText(ctx).apply {
            hint = "Time (e.g., 10:00 AM)"
            setText(existing?.timeLabel ?: "10:00 AM")
        }
        val etTitle = EditText(ctx).apply {
            hint = "Activity Title *"
            setText(existing?.title ?: "")
        }
        val etLoc = EditText(ctx).apply {
            hint = "Location"
            setText(existing?.location ?: "")
        }
        val etCat = EditText(ctx).apply {
            hint = "Category"
            setText(existing?.category ?: "Sightseeing")
        }
        listOf(etDay, etTime, etTitle, etLoc, etCat).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle(if (existing == null) "Add Itinerary Activity" else "Edit Activity")
            .setView(form)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val title = etTitle.text.toString().trim()
                if (title.isEmpty()) {
                    etTitle.error = "Activity title required"
                    return@setOnClickListener
                }
                viewModel.addOrUpdateItineraryActivity(
                    tripId = tripId,
                    activityId = existing?.id,
                    dayNumber = etDay.text.toString().toIntOrNull() ?: 1,
                    timeLabel = etTime.text.toString(),
                    title = title,
                    location = etLoc.text.toString(),
                    category = etCat.text.toString()
                )
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
