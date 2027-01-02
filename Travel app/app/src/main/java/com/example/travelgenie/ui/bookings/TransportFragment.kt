package com.example.travelgenie.ui.bookings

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
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.data.booking.BookingCatalog
import com.example.travelgenie.data.booking.BookingMath
import com.example.travelgenie.data.booking.TransportMode
import com.example.travelgenie.data.booking.TransportOption
import com.example.travelgenie.data.booking.UnifiedBookingRequest
import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class TransportFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var query: String = ""
    private var savedOnly: Boolean = false
    private var sortBy: String = "Default"
    private val sortOptions = arrayOf("Default", "Fare Low-High", "Fare High-Low")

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
        viewModel.transportOptions.observe(viewLifecycleOwner) { render() }
        viewModel.selectedTransportMode.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val activeMode = viewModel.selectedTransportMode.value
        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Transportation Booking",
                "Flights, trains, buses, cabs & rentals (demo)",
                onBack = { nav.navigateBack() }
            )
        )
        body.addView(SafarGoUi.prototypeNoticeBanner(ctx, BookingCatalog.DEMO_DISCLOSURE))
        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search source, destination, or provider...", query) { q ->
                query = q
                render()
            }
        )

        // All 6 transport mode chips
        val modeScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        val modeRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        modeRow.addView(SafarGoUi.glassChip(ctx, "All Modes", activeMode == null) {
            viewModel.selectTransportMode(null)
        })
        TransportMode.values().forEach { m ->
            modeRow.addView(SafarGoUi.glassChip(ctx, m.label, activeMode == m) {
                viewModel.selectTransportMode(m)
            })
        }
        modeScroll.addView(modeRow)
        body.addView(modeScroll)

        val ctrlRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Sort: $sortBy", sortBy != "Default") {
            AlertDialog.Builder(ctx)
                .setTitle("Sort Transport Options")
                .setItems(sortOptions) { _, w -> sortBy = sortOptions[w]; render() }
                .show()
        })
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Saved", savedOnly) {
            savedOnly = !savedOnly
            render()
        })
        body.addView(ctrlRow)

        val q = query.trim().lowercase()
        val filtered = viewModel.transportOptions.value.orEmpty().filter { opt ->
            val matchMode = activeMode == null || opt.mode == activeMode
            val matchSaved = !savedOnly || opt.isSaved
            val matchQ = q.isEmpty() ||
                opt.title.lowercase().contains(q) ||
                opt.source.lowercase().contains(q) ||
                opt.destination.lowercase().contains(q) ||
                opt.providerName.lowercase().contains(q)
            matchMode && matchSaved && matchQ
        }.let { list ->
            when (sortBy) {
                "Fare Low-High" -> list.sortedBy { it.estimatedFareMinor }
                "Fare High-Low" -> list.sortedByDescending { it.estimatedFareMinor }
                else -> list
            }
        }

        if (filtered.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No matching transport options",
                    "Try clearing search or switching transport modes.",
                    "Show All"
                ) {
                    query = ""
                    savedOnly = false
                    viewModel.selectTransportMode(null)
                }
            )
            return
        }

        filtered.forEach { opt ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${opt.mode.label.uppercase()} • ${opt.travelClassOrVehicle} • ${opt.providerName}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
            card.addView(TextView(ctx).apply {
                text = opt.title
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = "${opt.source} → ${opt.destination} • ${opt.durationLabel} • ${opt.capacityLabel}"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 2), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = "Demo Est. Fare: ${MoneyMath.formatMinor(opt.estimatedFareMinor, opt.currency)} • ${opt.departureLabel}"
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 8))
            })
            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(SafarGoUi.liquidGlassButton(ctx, if (opt.isSaved) "Saved" else "Save") {
                viewModel.toggleTransportSaved(opt.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row.addView(SafarGoUi.neoTactileButton(ctx, "Request") {
                openTransportRequestDialog(opt, nav)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row)
            body.addView(card)
        }
    }

    private fun openTransportRequestDialog(opt: TransportOption, nav: SafarGoNavigator) {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        scroll.addView(form)

        form.addView(TextView(ctx).apply {
            text = "${opt.routeSummary}\n${opt.policySummary}\n${opt.arrivalLabel}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })

        val roundTripSwitch = Switch(ctx).apply { text = "Round-trip request" }
        val etDepart = EditText(ctx).apply { hint = "Departure Date (YYYY-MM-DD)"; setText("2027-02-15") }
        val etReturn = EditText(ctx).apply { hint = "Return Date (YYYY-MM-DD, if round-trip)" }
        val etPassengers = EditText(ctx).apply { hint = "Passengers (1-20)"; setText("1"); inputType = InputType.TYPE_CLASS_NUMBER }
        val etName = EditText(ctx).apply {
            hint = "Primary passenger name *"
            setText(viewModel.profile.value?.name ?: "")
        }
        val etNotes = EditText(ctx).apply { hint = "Optional notes" }

        val trips = viewModel.trips.value.orEmpty()
        var selectedTripId = trips.firstOrNull()?.id.orEmpty()
        val tripBtn = SafarGoUi.liquidGlassButton(ctx, "Link Trip: ${trips.firstOrNull()?.name ?: "None"}") {}
        tripBtn.setOnClickListener {
            val names = (listOf("None") + trips.map { it.name }).toTypedArray()
            AlertDialog.Builder(ctx)
                .setTitle("Attach to Trip")
                .setItems(names) { _, w ->
                    selectedTripId = if (w == 0) "" else trips[w - 1].id
                    tripBtn.text = "Link Trip: ${names[w]}"
                }
                .show()
        }

        listOf(roundTripSwitch, etDepart, etReturn, etPassengers, etName, tripBtn, etNotes).forEach { form.addView(it) }
        form.addView(TextView(ctx).apply {
            text = "Minimum passenger info only. No payment details collected. Submits an unpaid demo request."
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
        })

        val attemptKey = "idem_tr_${opt.id}_${System.currentTimeMillis()}"
        val dialog = AlertDialog.Builder(ctx)
            .setTitle(opt.title)
            .setView(scroll)
            .setPositiveButton("Review & Request", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val isRound = roundTripSwitch.isChecked
                val dep = etDepart.text.toString().trim()
                val ret = etReturn.text.toString().trim().takeIf { it.isNotEmpty() }
                val pax = etPassengers.text.toString().toIntOrNull() ?: 0
                val paxName = etName.text.toString().trim()
                val err = BookingMath.validateTransportRequest(dep, ret, isRound, pax, paxName)
                if (err != null) {
                    etDepart.error = err
                    return@setOnClickListener
                }
                val isPerVehicle = opt.mode == TransportMode.CAB || opt.mode == TransportMode.CAR_RENTAL
                val breakdown = BookingMath.computeTransportBreakdown(opt.currency, opt.estimatedFareMinor, pax, isPerVehicle, isRound)
                val now = System.currentTimeMillis()
                val req = UnifiedBookingRequest(
                    id = "bkreq_$now",
                    bookingType = opt.mode.ruleKey,
                    tripId = selectedTripId,
                    title = opt.title,
                    providerName = opt.providerName,
                    referenceCode = BookingMath.generateReferenceCode(opt.mode.ruleKey, now),
                    source = opt.source,
                    destination = opt.destination,
                    startDate = dep,
                    endDate = if (isRound) ret.orEmpty() else "",
                    guestsOrPassengers = pax,
                    roomCount = 1,
                    selectionLabel = opt.travelClassOrVehicle,
                    breakdown = breakdown,
                    idempotencyKey = attemptKey,
                    notes = etNotes.text.toString().trim(),
                    createdAtMs = now,
                    updatedAtMs = now
                )
                dialog.dismiss()
                val b = breakdown
                val summary = "${req.title}\n" +
                    "Route: ${req.source} → ${req.destination}\n" +
                    "Date: ${req.startDate}" + (if (req.endDate.isNotBlank()) " → ${req.endDate} (Round-trip)" else " (One-way)") + "\n" +
                    "Passengers: ${req.guestsOrPassengers}\n\n" +
                    "Itemized Demo Estimate (${b.currency}):\n" +
                    "• Subtotal: ${MoneyMath.formatMinor(b.subtotalMinor, b.currency)}\n" +
                    "• Est. Taxes (5% demo): ${MoneyMath.formatMinor(b.taxesMinor, b.currency)}\n" +
                    "• Est. Fees (demo): ${MoneyMath.formatMinor(b.feesMinor, b.currency)}\n" +
                    "• Total Estimate: ${MoneyMath.formatMinor(b.totalMinor, b.currency)}\n\n" +
                    "Payment Status: Unpaid (no reservation or payment performed)."

                SafarGoUi.showGlassDialog(ctx, "Review Transport Request", summary, "Submit Demo Request") {
                    viewModel.submitBookingRequest(req) { _, msg ->
                        if (isAdded) {
                            SafarGoUi.showGlassDialog(ctx, "Booking Request Logged", msg, "Open Bookings") {
                                nav.openTab(SafarGoTab.BOOKINGS)
                            }
                        }
                    }
                }
            }
        }
        dialog.show()
    }
}
