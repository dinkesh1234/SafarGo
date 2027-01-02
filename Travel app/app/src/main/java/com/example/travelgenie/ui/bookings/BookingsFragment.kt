package com.example.travelgenie.ui.bookings

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.booking.BookingRequestStatus
import com.example.travelgenie.data.model.BookingCategory
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class BookingsFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var showUpcoming = true
    private var selectedCategory: BookingCategory? = null
    private var searchQuery: String = ""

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
        viewModel.bookings.observe(viewLifecycleOwner) { render() }
        viewModel.bookingRequests.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(TextView(ctx).apply {
            text = "Bookings Center"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })

        // Quick-entry buttons for Hotels, Transport, and Holiday Packages
        val quickRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        quickRow.addView(SafarGoUi.neoTactileButton(ctx, "Book Hotel") {
            nav.openHotels()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        quickRow.addView(SafarGoUi.neoTactileButton(ctx, "Book Transport") {
            nav.openTransport(null)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        body.addView(quickRow)

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Demo & Unconfirmed Requests Only: unpaid requests are never recorded as actual expenses or confirmed reservations."
            )
        )

        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search booking title or reference...", searchQuery) { q ->
                searchQuery = q
                render()
            }
        )

        // Upcoming vs History toggle
        val tabRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        tabRow.addView(SafarGoUi.glassChip(ctx, "Upcoming & Active", showUpcoming) {
            showUpcoming = true
            render()
        })
        tabRow.addView(SafarGoUi.glassChip(ctx, "History & Cancelled", !showUpcoming) {
            showUpcoming = false
            render()
        })
        body.addView(tabRow)

        // Booking Categories
        val catScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        val catRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        catRow.addView(SafarGoUi.glassChip(ctx, "All", selectedCategory == null) {
            selectedCategory = null
            render()
        })
        BookingCategory.values().forEach { cat ->
            catRow.addView(SafarGoUi.glassChip(ctx, cat.label, selectedCategory == cat) {
                selectedCategory = cat
                render()
            })
        }
        catScroll.addView(catRow)
        body.addView(catScroll)

        val q = searchQuery.trim().lowercase()
        val requestMap = viewModel.bookingRequests.value.orEmpty().associateBy { it.id }
        val list = viewModel.bookings.value.orEmpty().filter { item ->
            val matchTab = item.isUpcoming == showUpcoming
            val matchCat = selectedCategory == null || item.category == selectedCategory
            val matchQ = q.isEmpty() ||
                item.title.lowercase().contains(q) ||
                item.referenceCode.lowercase().contains(q) ||
                item.provider.lowercase().contains(q)
            matchTab && matchCat && matchQ
        }

        if (list.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No bookings found",
                    "Start a demo hotel or transportation request, or reset filters.",
                    "Show All Categories"
                ) {
                    selectedCategory = null
                    searchQuery = ""
                    render()
                }
            )
            return
        }

        list.forEach { bk ->
            val linkedReq = requestMap[bk.id]
            val card = SafarGoUi.liquidGlassCard(ctx, 16)
            val syncSuffix = linkedReq?.let { " • ${it.syncState.label}" }.orEmpty()
            card.addView(TextView(ctx).apply {
                text = "${bk.category.label.uppercase()} • ${bk.statusLabel}$syncSuffix"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (bk.statusLabel.contains("Cancel", ignoreCase = true)) R.color.danger_red else R.color.primary_action
                    )
                )
            })
            card.addView(TextView(ctx).apply {
                text = bk.title
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = "${bk.provider} • ${bk.dateLabel}"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, SafarGoUi.dp(ctx, 4))
            })
            card.addView(TextView(ctx).apply {
                text = "Ref: ${bk.referenceCode}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })

            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Details") {
                SafarGoUi.showGlassDialog(
                    ctx,
                    bk.title,
                    "${bk.details}\n\nReference: ${bk.referenceCode}\nStatus: ${bk.statusLabel}\nSync: ${linkedReq?.syncState?.label ?: "Sample Local"}"
                )
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Share") {
                val shareText = "SafarGo Booking Summary\n${bk.title}\nRef: ${bk.referenceCode}\nStatus: ${bk.statusLabel}\nDates: ${bk.dateLabel}\n${bk.details}"
                val intent = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_TEXT, shareText)
                }
                startActivity(Intent.createChooser(intent, "Share Booking"))
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    if (linkedReq?.status == BookingRequestStatus.REQUESTED_DEMO) marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            if (linkedReq?.status == BookingRequestStatus.REQUESTED_DEMO) {
                row.addView(SafarGoUi.neoTactileButton(ctx, "Cancel", isDanger = true) {
                    SafarGoUi.showGlassDialog(
                        ctx,
                        "Request Cancellation",
                        "Mark ${bk.referenceCode} as Cancellation Requested? (Demo only — no refund or provider call is made.)",
                        positiveLabel = "Request Cancel",
                        onPositive = { viewModel.requestBookingCancellation(bk.id) }
                    )
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                })
            }
            card.addView(row)
            body.addView(card)
        }
    }
}
