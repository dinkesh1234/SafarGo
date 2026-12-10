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
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.Trip
import com.example.travelgenie.data.model.TripStatus
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class TripsFragment : Fragment() {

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
            setPadding(p, p, p, SafarGoUi.dp(ctx, 108))
        }
        scroll.addView(body)
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val headerRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        headerRow.addView(TextView(ctx).apply {
            text = "My Trips"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        headerRow.addView(SafarGoUi.neoTactileButton(ctx, "+ New Trip") {
            openTripDialog(null)
        })
        body.addView(headerRow)

        val trips = viewModel.trips.value.orEmpty()
        if (trips.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No trips planned yet",
                    "Create your first itinerary with dates, travelers, and budget.",
                    "Create Trip"
                ) { openTripDialog(null) }
            )
            return
        }

        trips.forEach { trip ->
            val card = SafarGoUi.liquidGlassCard(ctx, 16)
            card.addView(TextView(ctx).apply {
                text = "${trip.status.label.uppercase()} • ${trip.category}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
            card.addView(TextView(ctx).apply {
                text = trip.name
                textSize = 17f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = "${trip.destination} • ${trip.startDate} to ${trip.endDate}"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, SafarGoUi.dp(ctx, 6))
            })
            card.addView(TextView(ctx).apply {
                text = "${trip.travelersCount} travelers • Budget $${trip.budgetUsd.toInt()} • ${trip.activities.size} activities"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
            })

            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Edit") {
                openTripDialog(trip)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row.addView(SafarGoUi.neoTactileButton(ctx, "Open Itinerary") {
                nav.openTripDetail(trip.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row)
            body.addView(card)
        }
    }

    private fun openTripDialog(existing: Trip?) {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etName = EditText(ctx).apply {
            hint = "Trip Name *"
            setText(existing?.name ?: "")
        }
        val etDest = EditText(ctx).apply {
            hint = "Destination *"
            setText(existing?.destination ?: "")
        }
        val etStart = EditText(ctx).apply {
            hint = "Start Date (YYYY-MM-DD)"
            setText(existing?.startDate ?: "2026-12-15")
        }
        val etEnd = EditText(ctx).apply {
            hint = "End Date (YYYY-MM-DD)"
            setText(existing?.endDate ?: "2026-12-20")
        }
        val etTravelers = EditText(ctx).apply {
            hint = "Travelers count"
            setText((existing?.travelersCount ?: 2).toString())
        }
        val etBudget = EditText(ctx).apply {
            hint = "Budget (USD)"
            setText((existing?.budgetUsd?.toInt() ?: 1200).toString())
        }
        val etCategory = EditText(ctx).apply {
            hint = "Category (Culture, Adventure, Leisure)"
            setText(existing?.category ?: "Culture")
        }
        val etNotes = EditText(ctx).apply {
            hint = "Notes"
            setText(existing?.notes ?: "")
        }
        listOf(etName, etDest, etStart, etEnd, etTravelers, etBudget, etCategory, etNotes).forEach {
            form.addView(it)
        }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle(if (existing == null) "Create Trip (Local Prototype)" else "Edit Trip")
            .setView(form)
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
                viewModel.saveTrip(
                    editingId = existing?.id,
                    name = name,
                    destination = dest,
                    startDate = etStart.text.toString(),
                    endDate = etEnd.text.toString(),
                    travelersCount = etTravelers.text.toString().toIntOrNull() ?: 1,
                    budgetUsd = etBudget.text.toString().toDoubleOrNull() ?: 0.0,
                    category = etCategory.text.toString(),
                    status = existing?.status ?: TripStatus.PLANNING,
                    notes = etNotes.text.toString()
                )
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
