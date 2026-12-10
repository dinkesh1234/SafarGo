package com.example.travelgenie.ui.explore

import android.graphics.Color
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
import com.example.travelgenie.data.model.BannerStyle
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class ExploreFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var scopeFilter: String = "Popular" // Popular, Nearby, Saved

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

        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        viewModel.exploreQuery.observe(viewLifecycleOwner) { render() }
        viewModel.exploreCategory.observe(viewLifecycleOwner) { render() }

        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val query = viewModel.exploreQuery.value.orEmpty()
        val selectedCat = viewModel.exploreCategory.value ?: "All"

        body.addView(TextView(ctx).apply {
            text = "Explore Destinations"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })

        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search city, country, or category...", query) { q ->
                viewModel.setExploreQuery(q)
            }
        )

        // Scope filter: Popular / Nearby / Saved
        val scopeRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        listOf("Popular", "Nearby", "Saved").forEach { sc ->
            scopeRow.addView(SafarGoUi.glassChip(ctx, sc, scopeFilter == sc) {
                scopeFilter = sc
                render()
            })
        }
        body.addView(scopeRow)

        // Category chips
        val catScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        val catRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf("All", "Culture", "Beaches", "Mountains", "Heritage").forEach { cat ->
            catRow.addView(SafarGoUi.glassChip(ctx, cat, selectedCat == cat) {
                viewModel.setExploreCategory(cat)
            })
        }
        catScroll.addView(catRow)
        body.addView(catScroll)

        val filtered = viewModel.destinations.value.orEmpty().filter { dest ->
            val matchScope = when (scopeFilter) {
                "Nearby" -> dest.isNearby
                "Saved" -> dest.isSaved
                else -> true
            }
            val matchCat = selectedCat == "All" || dest.category.equals(selectedCat, ignoreCase = true)
            val q = query.trim().lowercase()
            val matchQuery = q.isEmpty() ||
                dest.title.lowercase().contains(q) ||
                dest.location.lowercase().contains(q) ||
                dest.country.lowercase().contains(q)
            matchScope && matchCat && matchQuery
        }

        if (filtered.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No matching destinations",
                    "Try clearing your search or switching between Popular, Nearby, and Saved.",
                    "Reset Filters"
                ) {
                    scopeFilter = "Popular"
                    viewModel.setExploreQuery("")
                    viewModel.setExploreCategory("All")
                }
            )
            return
        }

        filtered.forEach { dest ->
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
                text = "${dest.category} • ${dest.durationLabel} • ★ ${dest.rating}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.parseColor("#CCFFFFFF"))
            })
            banner.addView(TextView(ctx).apply {
                text = dest.title
                textSize = 17f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE)
            })
            banner.addView(TextView(ctx).apply {
                text = "${dest.location}, ${dest.country}"
                textSize = 12f
                setTextColor(Color.parseColor("#E6FFFFFF"))
            })
            card.addView(banner)

            card.addView(TextView(ctx).apply {
                text = dest.description
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })

            val actions = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            actions.addView(SafarGoUi.liquidGlassButton(ctx, if (dest.isSaved) "Saved" else "Save") {
                viewModel.toggleDestinationSaved(dest.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            actions.addView(SafarGoUi.neoTactileButton(ctx, "Details") {
                nav.openDestinationDetail(dest.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(actions)
            body.addView(card)
        }
    }
}
