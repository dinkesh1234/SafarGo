package com.example.travelgenie.ui.bookings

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
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        body.removeAllViews()

        body.addView(TextView(ctx).apply {
            text = "Bookings"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })
        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Sample Booking Data Only: no real payments or live provider confirmations are connected."
            )
        )

        // Upcoming vs History toggle
        val tabRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        tabRow.addView(SafarGoUi.glassChip(ctx, "Upcoming", showUpcoming) {
            showUpcoming = true
            render()
        })
        tabRow.addView(SafarGoUi.glassChip(ctx, "History", !showUpcoming) {
            showUpcoming = false
            render()
        })
        body.addView(tabRow)

        // 7 Booking Categories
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

        val list = viewModel.bookings.value.orEmpty().filter { item ->
            item.isUpcoming == showUpcoming &&
                (selectedCategory == null || item.category == selectedCategory)
        }

        if (list.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No sample bookings here",
                    "Switch between Upcoming and History or choose another booking category.",
                    "Show All Categories"
                ) {
                    selectedCategory = null
                    render()
                }
            )
            return
        }

        list.forEach { bk ->
            val card = SafarGoUi.liquidGlassCard(ctx, 16)
            card.addView(TextView(ctx).apply {
                text = "${bk.category.label.uppercase()} • ${bk.statusLabel}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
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
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, SafarGoUi.dp(ctx, 6))
            })
            card.addView(TextView(ctx).apply {
                text = "Ref: ${bk.referenceCode} • Sample Amount: $${bk.amountUsd.toInt()}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })
            card.addView(SafarGoUi.liquidGlassButton(ctx, "Booking Details") {
                SafarGoUi.showGlassDialog(
                    ctx,
                    bk.title,
                    "${bk.details}\n\nReference: ${bk.referenceCode}\nStatus: ${bk.statusLabel}\nAmount: $${bk.amountUsd.toInt()} (Sample Data)"
                )
            })
            body.addView(card)
        }
    }
}
