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
import com.example.travelgenie.data.model.PackageCategory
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
        viewModel.holidayPackages.observe(viewLifecycleOwner) { render() }
        viewModel.recentlyViewedIds.observe(viewLifecycleOwner) { render() }
        viewModel.notifications.observe(viewLifecycleOwner) { render() }
        viewModel.destinationsSyncError.observe(viewLifecycleOwner) { render() }
        viewModel.isSyncingCatalog.observe(viewLifecycleOwner) { render() }

        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value
        val trips = viewModel.trips.value.orEmpty()
        val destinations = viewModel.destinations.value.orEmpty()
        val savedDests = destinations.filter { it.isSaved }
        val recentIds = viewModel.recentlyViewedIds.value.orEmpty()
        val recentDests = recentIds.mapNotNull { id -> destinations.find { it.id == id } }
        val unreadCount = viewModel.notifications.value.orEmpty().count { !it.isRead }
        val syncError = viewModel.destinationsSyncError.value

        // 1. Personalized Welcome Header & Search Shortcut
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
            text = "SafarGo • Discover India"
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        greetingCol.addView(TextView(ctx).apply {
            val firstName = profile?.name?.trim()?.split(" ")?.firstOrNull().orEmpty().ifBlank { "Traveler" }
            text = "Hello, $firstName"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        if (!profile?.homeCity.isNullOrBlank()) {
            greetingCol.addView(TextView(ctx).apply {
                text = profile?.homeCity
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            })
        }

        val bellWrap = FrameLayout(ctx).apply {
            setBackgroundResource(R.drawable.chip_unselected_bg)
            contentDescription = "Notifications"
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
            contentDescription = "Open Profile"
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { nav.openTab(SafarGoTab.PROFILE) }
        }

        topRow.addView(greetingCol)
        topRow.addView(bellWrap)
        topRow.addView(avatar)
        headerCard.addView(topRow)

        headerCard.addView(
            SafarGoUi.glassSearchBar(ctx, "Search Jaipur, Goa, Kerala, Spiti...") { q ->
                viewModel.setExploreQuery(q)
                viewModel.addRecentSearch(q)
                nav.openTab(SafarGoTab.EXPLORE)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 14)
                }
            }
        )
        body.addView(headerCard)

        // Offline / Retry Banner if cloud sync failed
        if (viewModel.isSyncingCatalog.value == true) {
            body.addView(SafarGoUi.loadingIndicator(ctx, "Refreshing destination catalog..."))
        } else if (!syncError.isNullOrBlank()) {
            body.addView(SafarGoUi.errorState(ctx, syncError) { viewModel.retryCatalogSync() })
        }

        // 2. Travel Stats
        val statsCard = SafarGoUi.liquidGlassCard(ctx, 14)
        val statsRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            "${trips.size}" to "Trips",
            "${savedDests.size}" to "Saved",
            "${viewModel.holidayPackages.value.orEmpty().size}" to "Packages"
        ).forEach { (value, label) ->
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

        // 3. Quick Access Toolkit
        body.addView(SafarGoUi.sectionHeader(ctx, "Quick Access"))
        val quickScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val quickRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            Triple("Holiday Packages", true) { nav.openPackages(null) },
            Triple("Hotels & Stays", false) { nav.openHotels() },
            Triple("Transport", false) { nav.openTransport(null) },
            Triple("Explore States", false) { nav.openTab(SafarGoTab.EXPLORE) },
            Triple("Group Travel", false) { nav.openGroupTravel() },
            Triple("Budget & Split", false) { nav.openBudget() },
            Triple("Maps", false) { nav.openMaps() },
            Triple("Safety & SOS", false) { nav.openSafety() }
        ).forEach { (label, primary, action) ->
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

        // 4. Trending Categories
        body.addView(SafarGoUi.sectionHeader(ctx, "Trending Categories", "Explore All") {
            viewModel.resetExploreFilters()
            nav.openTab(SafarGoTab.EXPLORE)
        })
        val catScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val catRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf("Heritage", "Spiritual", "Beaches", "Mountains", "Hill Station", "Wildlife", "Culture").forEach { cat ->
            catRow.addView(SafarGoUi.glassChip(ctx, cat, false) {
                viewModel.setExploreCategory(cat)
                nav.openTab(SafarGoTab.EXPLORE)
            })
        }
        catScroll.addView(catRow)
        body.addView(catScroll)

        // 5. Holiday Package Highlights (clean cover + heading only)
        body.addView(SafarGoUi.sectionHeader(ctx, "Holiday Packages", "View All") {
            nav.openPackages(null)
        })
        val pkgScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val pkgRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        PackageCategory.values().forEach { cat ->
            val card = SafarGoUi.coverHeroCard(
                context = ctx,
                coverKey = cat.coverKey,
                title = cat.label,
                heightDp = 128,
                cornerRadiusDp = 16
            ) {
                nav.openPackages(cat)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(SafarGoUi.dp(ctx, 178), SafarGoUi.dp(ctx, 128)).apply {
                    marginEnd = SafarGoUi.dp(ctx, 10)
                }
            }
            pkgRow.addView(card)
        }
        pkgScroll.addView(pkgRow)
        body.addView(pkgScroll)

        // 6. Upcoming Trip Preview
        body.addView(SafarGoUi.sectionHeader(ctx, "Upcoming Trip", "All Trips") { nav.openTab(SafarGoTab.TRIPS) })
        if (trips.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "No trips planned yet", "Start planning your next Indian getaway.", "Plan a Trip") {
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

        // 7. Recommended Based on Your Preferences (rule-based, not AI)
        val recommended = viewModel.getRecommendedDestinations(limit = 3)
        if (recommended.isNotEmpty()) {
            body.addView(SafarGoUi.sectionHeader(ctx, "Matched to Your Preferences", "See More") {
                nav.openTab(SafarGoTab.EXPLORE)
            })
            recommended.forEach { dest ->
                body.addView(buildDestinationCard(ctx, dest.title, dest.location, dest.state, dest.category, dest.durationLabel, dest.coverKey, dest.isSaved,
                    onSave = { viewModel.toggleDestinationSaved(dest.id) },
                    onOpen = { nav.openDestinationDetail(dest.id) }
                ))
            }
        }

        // 8. Popular & Featured Destinations
        val featured = destinations.filter { it.isFeatured }.take(3).ifEmpty { destinations.take(3) }
        body.addView(SafarGoUi.sectionHeader(ctx, "Popular in India", "Explore") {
            nav.openTab(SafarGoTab.EXPLORE)
        })
        featured.forEach { dest ->
            body.addView(buildDestinationCard(ctx, dest.title, dest.location, dest.state, dest.category, dest.durationLabel, dest.coverKey, dest.isSaved,
                onSave = { viewModel.toggleDestinationSaved(dest.id) },
                onOpen = { nav.openDestinationDetail(dest.id) }
            ))
        }

        // 9. Recently Viewed Destinations
        if (recentDests.isNotEmpty()) {
            body.addView(SafarGoUi.sectionHeader(ctx, "Recently Viewed"))
            val recentScroll = HorizontalScrollView(ctx).apply {
                isHorizontalScrollBarEnabled = false
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 12)
                }
            }
            val recentRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            recentDests.take(6).forEach { dest ->
                recentRow.addView(
                    SafarGoUi.coverHeroCard(
                        context = ctx,
                        coverKey = dest.coverKey,
                        title = dest.location,
                        eyebrow = dest.state.ifBlank { dest.country },
                        heightDp = 112,
                        cornerRadiusDp = 14
                    ) { nav.openDestinationDetail(dest.id) }.apply {
                        layoutParams = LinearLayout.LayoutParams(SafarGoUi.dp(ctx, 152), SafarGoUi.dp(ctx, 112)).apply {
                            marginEnd = SafarGoUi.dp(ctx, 8)
                        }
                    }
                )
            }
            recentScroll.addView(recentRow)
            body.addView(recentScroll)
        }

        // 10. Saved Destinations
        if (savedDests.isNotEmpty()) {
            body.addView(SafarGoUi.sectionHeader(ctx, "Saved Destinations", "Manage") {
                nav.openTab(SafarGoTab.EXPLORE)
            })
            savedDests.take(3).forEach { dest ->
                body.addView(buildDestinationCard(ctx, dest.title, dest.location, dest.state, dest.category, dest.durationLabel, dest.coverKey, true,
                    onSave = { viewModel.toggleDestinationSaved(dest.id) },
                    onOpen = { nav.openDestinationDetail(dest.id) }
                ))
            }
        }
    }

    private fun buildDestinationCard(
        ctx: android.content.Context,
        title: String,
        location: String,
        state: String,
        category: String,
        durationLabel: String,
        coverKey: String,
        isSaved: Boolean,
        onSave: () -> Unit,
        onOpen: () -> Unit
    ): LinearLayout {
        val card = SafarGoUi.liquidGlassCard(ctx, 12)
        val placeLabel = listOf(location, state).filter { it.isNotBlank() }.joinToString(", ")
        card.addView(
            SafarGoUi.coverHeroCard(
                context = ctx,
                coverKey = coverKey,
                title = title,
                eyebrow = "${category.uppercase()} • $durationLabel",
                subtitle = placeLabel,
                heightDp = 148,
                cornerRadiusDp = 14,
                onClick = onOpen
            )
        )
        val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        row.addView(SafarGoUi.liquidGlassButton(ctx, if (isSaved) "Saved" else "Save", onSave).apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        row.addView(SafarGoUi.neoTactileButton(ctx, "View Details", onClick = onOpen).apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        card.addView(row)
        return card
    }
}
