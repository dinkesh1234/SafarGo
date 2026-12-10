package com.example.travelgenie.ui.home

import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.data.model.BannerStyle
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import com.example.travelgenie.util.AnimationUtils

class HomeFragment : Fragment() {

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

        viewModel.profile.observe(viewLifecycleOwner) { render() }
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        viewModel.notifications.observe(viewLifecycleOwner) { render() }

        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value
        val trips = viewModel.trips.value.orEmpty()
        val destinations = viewModel.destinations.value.orEmpty()
        val unreadCount = viewModel.notifications.value.orEmpty().count { !it.isRead }

        // Top Greeting Header Card
        val headerCard = SafarGoUi.liquidGlassCard(ctx, 18)
        val topRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val greetingCol = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        greetingCol.addView(TextView(ctx).apply {
            text = "SafarGo • Your journey. Your way."
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        greetingCol.addView(TextView(ctx).apply {
            text = "Hello, ${profile?.name?.split(" ")?.firstOrNull() ?: "Traveler"}"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })

        // Notification Bell with Badge
        val bellWrap = FrameLayout(ctx).apply {
            setBackgroundResource(R.drawable.chip_unselected_bg)
            layoutParams = LinearLayout.LayoutParams(SafarGoUi.dp(ctx, 40), SafarGoUi.dp(ctx, 40)).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
            addView(ImageView(ctx).apply {
                setImageResource(R.drawable.ic_bell)
                setColorFilter(ContextCompat.getColor(ctx, R.color.text_primary))
                layoutParams = FrameLayout.LayoutParams(SafarGoUi.dp(ctx, 20), SafarGoUi.dp(ctx, 20), Gravity.CENTER)
            })
            if (unreadCount > 0) {
                addView(TextView(ctx).apply {
                    text = unreadCount.toString()
                    textSize = 9f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(Color.WHITE)
                    gravity = Gravity.CENTER
                    setBackgroundResource(R.drawable.bg_danger_btn)
                    layoutParams = FrameLayout.LayoutParams(SafarGoUi.dp(ctx, 16), SafarGoUi.dp(ctx, 16), Gravity.TOP or Gravity.END)
                })
            }
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { nav.openNotifications() }
        }

        val avatar = SafarGoUi.profileAvatar(ctx, profile?.name ?: "SG", 40).apply {
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { nav.openTab(SafarGoTab.PROFILE) }
        }

        topRow.addView(greetingCol)
        topRow.addView(bellWrap)
        topRow.addView(avatar)
        headerCard.addView(topRow)

        // Travel Search Shortcut inside Header
        headerCard.addView(
            SafarGoUi.glassSearchBar(ctx, "Search Kyoto, Santorini, Udaipur...") { q ->
                viewModel.setExploreQuery(q)
                nav.openTab(SafarGoTab.EXPLORE)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 14)
                }
            }
        )
        body.addView(headerCard)

        // Travel Statistics Row
        val statsCard = SafarGoUi.liquidGlassCard(ctx, 14)
        val statsRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        val statItems = listOf(
            "${trips.size}" to "Active Trips",
            "${destinations.count { it.isSaved }}" to "Saved Places",
            "${viewModel.bookings.value.orEmpty().count { it.isUpcoming }}" to "Sample Bookings"
        )
        statItems.forEach { (value, label) ->
            val col = LinearLayout(ctx).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            }
            col.addView(TextView(ctx).apply {
                text = value
                textSize = 19f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
            col.addView(TextView(ctx).apply {
                text = label
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            })
            statsRow.addView(col)
        }
        statsCard.addView(statsRow)
        body.addView(statsCard)

        // Quick Actions (AI Assistant, Group Travel, Budget, Maps, Safety)
        body.addView(SafarGoUi.sectionHeader(ctx, "Travel Toolkit"))
        val quickScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val quickRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        val tools = listOf(
            Triple("AI Assistant", true) { nav.openAiAssistant() },
            Triple("Group Travel", false) { nav.openGroupTravel() },
            Triple("Budget & Split", false) { nav.openBudget() },
            Triple("Maps", false) { nav.openMaps() },
            Triple("Safety & SOS", false) { nav.openSafety() }
        )
        tools.forEach { (label, primary, action) ->
            val btn = if (primary) {
                SafarGoUi.neoTactileButton(ctx, label, onClick = action)
            } else {
                SafarGoUi.liquidGlassButton(ctx, label, onClick = action)
            }
            btn.layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
            quickRow.addView(btn)
        }
        quickScroll.addView(quickRow)
        body.addView(quickScroll)

        // Upcoming Trips
        body.addView(SafarGoUi.sectionHeader(ctx, "Upcoming Trips", "View All") { nav.openTab(SafarGoTab.TRIPS) })
        if (trips.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "No trips yet", "Plan your next journey.", "Plan a Trip") {
                nav.openTab(SafarGoTab.TRIPS)
            })
        } else {
            val topTrip = trips.first()
            val tripCard = SafarGoUi.liquidGlassCard(ctx, 16)
            tripCard.addView(TextView(ctx).apply {
                text = topTrip.name
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            tripCard.addView(TextView(ctx).apply {
                text = "${topTrip.destination} • ${topTrip.startDate} → ${topTrip.endDate}"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 8))
            })
            tripCard.addView(SafarGoUi.neoTactileButton(ctx, "Open Trip & Itinerary") {
                nav.openTripDetail(topTrip.id)
            })
            body.addView(tripCard)
        }

        // Popular Destinations
        body.addView(SafarGoUi.sectionHeader(ctx, "Popular Destinations", "Explore") { nav.openTab(SafarGoTab.EXPLORE) })
        destinations.take(3).forEach { dest ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            val banner = LinearLayout(ctx).apply {
                orientation = LinearLayout.VERTICAL
                setBackgroundResource(
                    when (dest.bannerStyle) {
                        BannerStyle.OCEAN -> R.drawable.bg_dest_ocean
                        BannerStyle.TWILIGHT -> R.drawable.bg_dest_twilight
                        BannerStyle.ALPINE -> R.drawable.bg_dest_alpine
                    }
                )
                val p = SafarGoUi.dp(ctx, 14)
                setPadding(p, p, p, p)
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 10)
                }
            }
            banner.addView(TextView(ctx).apply {
                text = "${dest.category.uppercase()} • ★ ${dest.rating}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.parseColor("#CCFFFFFF"))
            })
            banner.addView(TextView(ctx).apply {
                text = dest.title
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE)
            })
            banner.addView(TextView(ctx).apply {
                text = "${dest.location}, ${dest.country} • Sample est. $${dest.estimatedBudgetUsd}"
                textSize = 12f
                setTextColor(Color.parseColor("#E6FFFFFF"))
            })
            card.addView(banner)
            card.addView(SafarGoUi.liquidGlassButton(ctx, "View Destination") {
                nav.openDestinationDetail(dest.id)
            })
            body.addView(card)
        }
    }
}
