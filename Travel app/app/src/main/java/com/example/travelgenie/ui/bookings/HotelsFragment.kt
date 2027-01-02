package com.example.travelgenie.ui.bookings

import android.content.Intent
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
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
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.data.booking.AccommodationType
import com.example.travelgenie.data.booking.BookingCatalog
import com.example.travelgenie.data.booking.BookingMath
import com.example.travelgenie.data.booking.HotelListing
import com.example.travelgenie.data.booking.RoomCategory
import com.example.travelgenie.data.booking.UnifiedBookingRequest
import com.example.travelgenie.data.finance.MoneyMath
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class HotelsFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var query: String = ""
    private var selectedType: AccommodationType? = null
    private var amenityFilter: String = "All"
    private var savedOnly: Boolean = false
    private var sortBy: String = "Relevance"
    private val amenityOptions = arrayOf("All", "Wi-Fi", "AC", "Pool", "Parking", "Kitchen")
    private val sortOptions = arrayOf("Relevance", "Price Low-High", "Price High-Low")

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
        viewModel.hotels.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Hotel & Stay Booking",
                "Demo accommodation requests",
                onBack = { nav.navigateBack() }
            )
        )
        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "${BookingCatalog.DEMO_DISCLOSURE} Images shown are illustrative generated artwork."
            )
        )
        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search destination, stay, or state...", query) { q ->
                query = q
                render()
            }
        )

        // Type filter chips
        val typeScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        val typeRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        typeRow.addView(SafarGoUi.glassChip(ctx, "All Types", selectedType == null) {
            selectedType = null
            render()
        })
        AccommodationType.values().forEach { t ->
            typeRow.addView(SafarGoUi.glassChip(ctx, t.label, selectedType == t) {
                selectedType = t
                render()
            })
        }
        typeScroll.addView(typeRow)
        body.addView(typeScroll)

        // Amenity / Sort / Saved row
        val ctrlScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val ctrlRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Amenity: $amenityFilter", amenityFilter != "All") {
            AlertDialog.Builder(ctx)
                .setTitle("Filter by Amenity")
                .setItems(amenityOptions) { _, w -> amenityFilter = amenityOptions[w]; render() }
                .show()
        })
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Sort: $sortBy", sortBy != "Relevance") {
            AlertDialog.Builder(ctx)
                .setTitle("Sort Stays")
                .setItems(sortOptions) { _, w -> sortBy = sortOptions[w]; render() }
                .show()
        })
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Saved", savedOnly) {
            savedOnly = !savedOnly
            render()
        })
        ctrlScroll.addView(ctrlRow)
        body.addView(ctrlScroll)

        val q = query.trim().lowercase()
        val list = viewModel.hotels.value.orEmpty().filter { h ->
            val matchType = selectedType == null || h.type == selectedType
            val matchSaved = !savedOnly || h.isSaved
            val matchAmenity = amenityFilter == "All" || h.amenities.any { it.equals(amenityFilter, true) }
            val matchQ = q.isEmpty() ||
                h.name.lowercase().contains(q) ||
                h.destination.lowercase().contains(q) ||
                h.state.lowercase().contains(q)
            matchType && matchSaved && matchAmenity && matchQ
        }.let { items ->
            when (sortBy) {
                "Price Low-High" -> items.sortedBy { it.rooms.minOfOrNull { r -> r.nightlyEstimateMinor } ?: 0L }
                "Price High-Low" -> items.sortedByDescending { it.rooms.minOfOrNull { r -> r.nightlyEstimateMinor } ?: 0L }
                else -> items
            }
        }

        if (list.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No matching stays",
                    "Try clearing your search or changing type and amenity filters.",
                    "Reset Filters"
                ) {
                    query = ""
                    selectedType = null
                    amenityFilter = "All"
                    savedOnly = false
                    render()
                }
            )
            return
        }

        list.forEach { hotel ->
            val card = SafarGoUi.liquidGlassCard(ctx, 12)
            val minNightly = hotel.rooms.minOfOrNull { it.nightlyEstimateMinor } ?: 0L
            card.addView(
                SafarGoUi.coverHeroCard(
                    context = ctx,
                    coverKey = hotel.coverKey,
                    title = hotel.name,
                    eyebrow = "${hotel.type.label.uppercase()} • ${hotel.destination}, ${hotel.state}",
                    subtitle = "Demo Est. from ${MoneyMath.formatMinor(minNightly, hotel.currency)} / night",
                    heightDp = 148,
                    cornerRadiusDp = 14
                ) { openHotelDetailDialog(hotel, nav) }
            )
            card.addView(TextView(ctx).apply {
                text = "Amenities: ${hotel.amenities.joinToString(" • ")}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            })
            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(SafarGoUi.liquidGlassButton(ctx, if (hotel.isSaved) "Saved" else "Save") {
                viewModel.toggleHotelSaved(hotel.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row.addView(SafarGoUi.neoTactileButton(ctx, "Select Room") {
                openHotelDetailDialog(hotel, nav)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row)
            body.addView(card)
        }
    }

    private fun openHotelDetailDialog(hotel: HotelListing, nav: SafarGoNavigator) {
        val ctx = requireContext()
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        scroll.addView(form)

        form.addView(TextView(ctx).apply {
            text = "${hotel.description}\n${hotel.checkInInfo} | ${hotel.checkOutInfo}\n${hotel.cancellationPolicy}\nNearby: ${hotel.nearbyHighlights.joinToString(", ")}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })
        form.addView(SafarGoUi.liquidGlassButton(ctx, "Directions on Map") {
            val uri = if (hotel.latitude != null && hotel.longitude != null) {
                Uri.parse("geo:${hotel.latitude},${hotel.longitude}?q=${hotel.latitude},${hotel.longitude}(${Uri.encode(hotel.name)})")
            } else {
                Uri.parse("geo:0,0?q=${Uri.encode("${hotel.name} ${hotel.destination}")}")
            }
            try { startActivity(Intent(Intent.ACTION_VIEW, uri)) } catch (_: Exception) {
                Toast.makeText(ctx, "No maps app installed", Toast.LENGTH_SHORT).show()
            }
        })

        var selectedRoom: RoomCategory = hotel.rooms.first()
        val roomBtn = SafarGoUi.liquidGlassButton(
            ctx,
            "Room: ${selectedRoom.label} (${MoneyMath.formatMinor(selectedRoom.nightlyEstimateMinor, hotel.currency)}/nt)"
        ) {}
        roomBtn.setOnClickListener {
            val labels = hotel.rooms.map {
                "${it.label} — ${MoneyMath.formatMinor(it.nightlyEstimateMinor, hotel.currency)}/night (max ${it.maxGuests})"
            }.toTypedArray()
            AlertDialog.Builder(ctx)
                .setTitle("Select Room Category")
                .setItems(labels) { _, w ->
                    selectedRoom = hotel.rooms[w]
                    roomBtn.text = "Room: ${selectedRoom.label} (${MoneyMath.formatMinor(selectedRoom.nightlyEstimateMinor, hotel.currency)}/nt)"
                }
                .show()
        }
        form.addView(roomBtn)

        val etCheckIn = EditText(ctx).apply { hint = "Check-in (YYYY-MM-DD)"; setText("2027-02-15") }
        val etCheckOut = EditText(ctx).apply { hint = "Check-out (YYYY-MM-DD)"; setText("2027-02-17") }
        val etGuests = EditText(ctx).apply { hint = "Guests (1-20)"; setText("2"); inputType = InputType.TYPE_CLASS_NUMBER }
        val etRooms = EditText(ctx).apply { hint = "Rooms (1-10)"; setText("1"); inputType = InputType.TYPE_CLASS_NUMBER }
        val etGuestName = EditText(ctx).apply {
            hint = "Primary guest name *"
            setText(viewModel.profile.value?.name ?: "")
        }
        val etNotes = EditText(ctx).apply { hint = "Optional notes" }

        val trips = viewModel.trips.value.orEmpty()
        var selectedTripId = trips.firstOrNull()?.id.orEmpty()
        val tripBtn = SafarGoUi.liquidGlassButton(
            ctx,
            "Link Trip: ${trips.firstOrNull()?.name ?: "None"}"
        ) {}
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

        listOf(etCheckIn, etCheckOut, etGuests, etRooms, etGuestName, tripBtn, etNotes).forEach { form.addView(it) }
        form.addView(TextView(ctx).apply {
            text = "No payment credentials are collected. Submits an unpaid demo request only."
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
        })

        val attemptKey = "idem_htl_${hotel.id}_${System.currentTimeMillis()}"
        val dialog = AlertDialog.Builder(ctx)
            .setTitle(hotel.name)
            .setView(scroll)
            .setPositiveButton("Review & Request", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val checkIn = etCheckIn.text.toString().trim()
                val checkOut = etCheckOut.text.toString().trim()
                val guests = etGuests.text.toString().toIntOrNull() ?: 0
                val rooms = etRooms.text.toString().toIntOrNull() ?: 0
                val guestName = etGuestName.text.toString().trim()
                val err = BookingMath.validateHotelRequest(checkIn, checkOut, guests, rooms, guestName)
                if (err != null) {
                    etCheckOut.error = err
                    return@setOnClickListener
                }
                val nights = BookingMath.nightsBetween(checkIn, checkOut) ?: 1L
                val breakdown = BookingMath.computeHotelBreakdown(hotel.currency, selectedRoom.nightlyEstimateMinor, nights, rooms)
                val now = System.currentTimeMillis()
                val req = UnifiedBookingRequest(
                    id = "bkreq_$now",
                    bookingType = "hotel",
                    tripId = selectedTripId,
                    title = "${hotel.name} (${selectedRoom.label})",
                    providerName = hotel.type.label,
                    referenceCode = BookingMath.generateReferenceCode("hotel", now),
                    destination = "${hotel.destination}, ${hotel.state}",
                    startDate = checkIn,
                    endDate = checkOut,
                    guestsOrPassengers = guests,
                    roomCount = rooms,
                    selectionLabel = selectedRoom.label,
                    breakdown = breakdown,
                    idempotencyKey = attemptKey,
                    notes = etNotes.text.toString().trim(),
                    createdAtMs = now,
                    updatedAtMs = now
                )
                dialog.dismiss()
                confirmAndSubmit(req, nights, nav)
            }
        }
        dialog.show()
    }

    private fun confirmAndSubmit(req: UnifiedBookingRequest, nights: Long, nav: SafarGoNavigator) {
        val ctx = requireContext()
        val b = req.breakdown
        val summary = "Stay: ${req.title}\n" +
            "Dates: ${req.startDate} → ${req.endDate} ($nights night(s))\n" +
            "Guests: ${req.guestsOrPassengers} • Rooms: ${req.roomCount}\n\n" +
            "Itemized Demo Estimate (${b.currency}):\n" +
            "• Subtotal: ${MoneyMath.formatMinor(b.subtotalMinor, b.currency)}\n" +
            "• Est. Taxes (12% demo): ${MoneyMath.formatMinor(b.taxesMinor, b.currency)}\n" +
            "• Est. Fees (demo): ${MoneyMath.formatMinor(b.feesMinor, b.currency)}\n" +
            "• Total Estimate: ${MoneyMath.formatMinor(b.totalMinor, b.currency)}\n\n" +
            "Payment Status: Unpaid (no payment charged; unpaid request is NOT added to actual expenses)."

        SafarGoUi.showGlassDialog(
            ctx,
            "Review Hotel Request",
            summary,
            positiveLabel = "Submit Demo Request",
            onPositive = {
                viewModel.submitBookingRequest(req) { _, msg ->
                    if (isAdded) {
                        SafarGoUi.showGlassDialog(ctx, "Booking Request Logged", msg, "Open Bookings") {
                            nav.openTab(SafarGoTab.BOOKINGS)
                        }
                    }
                }
            }
        )
    }
}
