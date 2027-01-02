package com.example.travelgenie.ui.packages

import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class PackageListFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var selectedState: String = "All States"
    private var searchQuery: String = ""
    private var sortBy: String = "Default"
    private var savedOnly: Boolean = false
    private val sortOptions = arrayOf("Default", "Price Low-High", "Price High-Low", "Duration")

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
        viewModel.holidayPackages.observe(viewLifecycleOwner) { render() }
        viewModel.selectedPackageCategory.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val activeCat: PackageCategory? = viewModel.selectedPackageCategory.value
        val allPackages = viewModel.holidayPackages.value.orEmpty()
        val catPackages = if (activeCat == null) allPackages else allPackages.filter { it.category == activeCat }

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                activeCat?.label ?: "All Packages",
                "Demo estimate packages • Curated itineraries",
                onBack = { nav.navigateBack() }
            )
        )

        if (activeCat != null) {
            body.addView(
                SafarGoUi.coverHeroCard(
                    context = ctx,
                    coverKey = activeCat.coverKey,
                    title = activeCat.label,
                    subtitle = activeCat.description,
                    heightDp = 152,
                    cornerRadiusDp = 18
                )
            )
        }

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Demo Estimate Notice: Prices below are illustrative estimates for academic preview — not live commercial fares."
            )
        )

        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search package title or state...", searchQuery) { q ->
                searchQuery = q
                render()
            }
        )

        val states = (listOf("All States") + catPackages.map { it.state }.distinct().sorted()).toTypedArray()
        val ctrlScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val ctrlRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        ctrlRow.addView(SafarGoUi.glassChip(ctx, selectedState, selectedState != "All States") {
            AlertDialog.Builder(ctx)
                .setTitle("Filter by State")
                .setItems(states) { _, which ->
                    selectedState = states[which]
                    render()
                }
                .show()
        })
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Sort: $sortBy", sortBy != "Default") {
            AlertDialog.Builder(ctx)
                .setTitle("Sort Packages")
                .setItems(sortOptions) { _, which ->
                    sortBy = sortOptions[which]
                    render()
                }
                .show()
        })
        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Saved", savedOnly) {
            savedOnly = !savedOnly
            render()
        })
        ctrlScroll.addView(ctrlRow)
        body.addView(ctrlScroll)

        val q = searchQuery.trim().lowercase()
        val filtered = catPackages.filter { pkg ->
            val matchState = selectedState == "All States" || pkg.state.equals(selectedState, ignoreCase = true)
            val matchSaved = !savedOnly || pkg.isSaved
            val matchQuery = q.isEmpty() ||
                pkg.title.lowercase().contains(q) ||
                pkg.state.lowercase().contains(q) ||
                pkg.summary.lowercase().contains(q)
            matchState && matchSaved && matchQuery
        }.let { list ->
            when (sortBy) {
                "Price Low-High" -> list.sortedBy { it.estimatedPriceInr }
                "Price High-Low" -> list.sortedByDescending { it.estimatedPriceInr }
                "Duration" -> list.sortedBy { it.durationDays }
                else -> list
            }
        }

        if (filtered.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No matching packages",
                    "Try clearing your search or switching filters.",
                    "Reset Filters"
                ) {
                    selectedState = "All States"
                    searchQuery = ""
                    sortBy = "Default"
                    savedOnly = false
                    render()
                }
            )
            return
        }

        filtered.forEach { pkg ->
            val card = SafarGoUi.liquidGlassCard(ctx, 12)
            card.addView(
                SafarGoUi.coverHeroCard(
                    context = ctx,
                    coverKey = pkg.category.coverKey,
                    title = pkg.title,
                    eyebrow = "${pkg.state.uppercase()} • ${pkg.durationLabel}",
                    subtitle = "Demo Est. ₹${pkg.estimatedPriceInr} / traveler",
                    heightDp = 148,
                    cornerRadiusDp = 14
                ) {
                    nav.openPackageDetail(pkg.id)
                }
            )
            card.addView(TextView(ctx).apply {
                text = pkg.summary
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })
            val actions = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            actions.addView(SafarGoUi.liquidGlassButton(ctx, if (pkg.isSaved) "Saved" else "Save") {
                viewModel.togglePackageSaved(pkg.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            actions.addView(SafarGoUi.neoTactileButton(ctx, "View Itinerary") {
                nav.openPackageDetail(pkg.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(actions)
            body.addView(card)
        }
    }
}
