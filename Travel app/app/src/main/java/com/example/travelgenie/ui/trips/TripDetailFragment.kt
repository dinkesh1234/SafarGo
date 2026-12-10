package com.example.travelgenie.ui.trips

import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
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
import com.example.travelgenie.data.model.ItineraryActivity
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

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                trip.name,
                "${trip.destination} • ${trip.startDate} → ${trip.endDate}",
                onBack = { nav.navigateBack() }
            )
        )

        // Overview Card
        val overview = SafarGoUi.liquidGlassCard(ctx, 16)
        overview.addView(TextView(ctx).apply {
            text = "${trip.status.label} • ${trip.category} • ${trip.travelersCount} travelers • Budget $${trip.budgetUsd.toInt()}"
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        if (trip.notes.isNotBlank()) {
            overview.addView(TextView(ctx).apply {
                text = "Notes: ${trip.notes}"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 8))
            })
        }
        overview.addView(TextView(ctx).apply {
            text = "Members: ${trip.members.joinToString(", ")}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })

        val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        row.addView(SafarGoUi.liquidGlassButton(ctx, "Map Preview") {
            nav.openMaps()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        row.addView(SafarGoUi.liquidGlassButton(ctx, "Share Preview") {
            Toast.makeText(ctx, "Prototype share link prepared for ${trip.name} (local only)", Toast.LENGTH_SHORT).show()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        overview.addView(row)
        body.addView(overview)

        // Day-wise Itinerary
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
            trip.activities.forEach { act ->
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
                actCard.addView(TextView(ctx).apply {
                    text = act.location
                    textSize = 12f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
                })
                actCard.addView(SafarGoUi.liquidGlassButton(ctx, "Edit Activity") {
                    openActivityDialog(trip.id, act)
                })
                body.addView(actCard)
            }
        }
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
