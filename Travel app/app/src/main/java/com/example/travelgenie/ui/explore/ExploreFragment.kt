package com.example.travelgenie.ui.explore

import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.ListAdapter
import androidx.recyclerview.widget.RecyclerView
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class ExploreFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }

    private lateinit var filterContainer: LinearLayout
    private lateinit var recyclerView: RecyclerView
    private lateinit var footerContainer: LinearLayout
    private lateinit var searchInput: EditText
    private lateinit var adapter: DestinationAdapter

    private val debounceHandler = Handler(Looper.getMainLooper())
    private var debounceRunnable: Runnable? = null

    private var scopeFilter: String = "Popular" // Popular, Nearby, Saved
    private var currentLimit: Int = PAGE_SIZE
    private var suppressWatcher = false

    private val sortOptions = arrayOf("Featured", "Name A-Z", "State A-Z", "Duration")
    private val categoryOptions = listOf("All", "Heritage", "Spiritual", "Beaches", "Mountains", "Hill Station", "Wildlife", "Culture")

    override fun onCreateView(
        inflater: LayoutInflater,
        container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        val ctx = requireContext()
        val root = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, 0)
        }

        // Title + Packages Shortcut
        val headerRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        headerRow.addView(TextView(ctx).apply {
            text = "Explore India"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        headerRow.addView(SafarGoUi.liquidGlassButton(ctx, "Packages") {
            (activity as? SafarGoNavigator)?.openPackages(null)
        })
        root.addView(headerRow)

        // Debounced Search Bar
        val searchBox = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setBackgroundResource(R.drawable.bg_glass_search)
            setPadding(SafarGoUi.dp(ctx, 14), SafarGoUi.dp(ctx, 6), SafarGoUi.dp(ctx, 8), SafarGoUi.dp(ctx, 6))
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 10)
            }
        }
        searchBox.addView(ImageView(ctx).apply {
            setImageResource(R.drawable.ic_search)
            setColorFilter(ContextCompat.getColor(ctx, R.color.text_muted))
            layoutParams = LinearLayout.LayoutParams(SafarGoUi.dp(ctx, 18), SafarGoUi.dp(ctx, 18)).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        searchInput = EditText(ctx).apply {
            hint = "Search destination, state, or district..."
            background = null
            textSize = 14f
            setSingleLine(true)
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setHintTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setText(viewModel.exploreQuery.value.orEmpty())
            addTextChangedListener(object : TextWatcher {
                override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
                override fun afterTextChanged(s: Editable?) {
                    if (suppressWatcher) return
                    val q = s?.toString().orEmpty()
                    debounceRunnable?.let { debounceHandler.removeCallbacks(it) }
                    debounceRunnable = Runnable {
                        currentLimit = PAGE_SIZE
                        viewModel.setExploreQuery(q)
                        if (q.trim().length >= 3) {
                            viewModel.addRecentSearch(q.trim())
                        }
                    }
                    debounceHandler.postDelayed(debounceRunnable!!, 300L)
                }
            })
        }
        val clearBtn = TextView(ctx).apply {
            text = "Clear"
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(SafarGoUi.dp(ctx, 8), SafarGoUi.dp(ctx, 6), SafarGoUi.dp(ctx, 8), SafarGoUi.dp(ctx, 6))
            setOnClickListener {
                suppressWatcher = true
                searchInput.setText("")
                suppressWatcher = false
                currentLimit = PAGE_SIZE
                viewModel.setExploreQuery("")
            }
        }
        searchBox.addView(searchInput)
        searchBox.addView(clearBtn)
        root.addView(searchBox)

        // Filters & Suggestions
        filterContainer = LinearLayout(ctx).apply { orientation = LinearLayout.VERTICAL }
        root.addView(filterContainer)

        // RecyclerView with DiffUtil + Load More pagination
        adapter = DestinationAdapter(
            onSaveToggle = { dest -> viewModel.toggleDestinationSaved(dest.id) },
            onOpenDetail = { dest -> (activity as? SafarGoNavigator)?.openDestinationDetail(dest.id) }
        )
        recyclerView = RecyclerView(ctx).apply {
            layoutManager = LinearLayoutManager(ctx)
            adapter = this@ExploreFragment.adapter
            clipToPadding = false
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 112))
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f)
        }
        root.addView(recyclerView)

        footerContainer = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 4))
        }
        root.addView(footerContainer)

        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        viewModel.exploreQuery.observe(viewLifecycleOwner) { render() }
        viewModel.exploreCategory.observe(viewLifecycleOwner) { render() }
        viewModel.exploreState.observe(viewLifecycleOwner) { render() }
        viewModel.exploreDistrict.observe(viewLifecycleOwner) { render() }
        viewModel.exploreSort.observe(viewLifecycleOwner) { render() }
        viewModel.recentSearches.observe(viewLifecycleOwner) { render() }
        viewModel.destinationsSyncError.observe(viewLifecycleOwner) { render() }

        return root
    }

    override fun onDestroyView() {
        debounceRunnable?.let { debounceHandler.removeCallbacks(it) }
        super.onDestroyView()
    }

    private fun render() {
        val ctx = context ?: return
        val allDestinations = viewModel.destinations.value.orEmpty()
        val query = viewModel.exploreQuery.value.orEmpty()
        val selectedCat = viewModel.exploreCategory.value ?: "All"
        val selectedState = viewModel.exploreState.value ?: "All States"
        val selectedDistrict = viewModel.exploreDistrict.value ?: "All Districts"
        val selectedSort = viewModel.exploreSort.value ?: "Featured"
        val recentSearches = viewModel.recentSearches.value.orEmpty()
        val syncError = viewModel.destinationsSyncError.value

        if (searchInput.text.toString() != query && !searchInput.hasFocus()) {
            suppressWatcher = true
            searchInput.setText(query)
            suppressWatcher = false
        }

        filterContainer.removeAllViews()
        footerContainer.removeAllViews()

        if (!syncError.isNullOrBlank()) {
            filterContainer.addView(SafarGoUi.errorState(ctx, syncError) { viewModel.retryCatalogSync() })
        }

        // Scope + State + District + Sort row
        val ctrlScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        val ctrlRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf("Popular", "Nearby", "Saved").forEach { sc ->
            ctrlRow.addView(SafarGoUi.glassChip(ctx, sc, scopeFilter == sc) {
                scopeFilter = sc
                currentLimit = PAGE_SIZE
                render()
            })
        }

        val states = (listOf("All States") + allDestinations.mapNotNull { it.state.takeIf(String::isNotBlank) }.distinct().sorted()).toTypedArray()
        ctrlRow.addView(SafarGoUi.glassChip(ctx, selectedState, selectedState != "All States") {
            AlertDialog.Builder(ctx)
                .setTitle("Filter by State")
                .setItems(states) { _, which ->
                    currentLimit = PAGE_SIZE
                    viewModel.setExploreState(states[which])
                }
                .show()
        })

        val districtSource = if (selectedState == "All States") allDestinations else allDestinations.filter { it.state.equals(selectedState, ignoreCase = true) }
        val districts = (listOf("All Districts") + districtSource.mapNotNull { it.district.takeIf(String::isNotBlank) }.distinct().sorted()).toTypedArray()
        if (districts.size > 1) {
            ctrlRow.addView(SafarGoUi.glassChip(ctx, selectedDistrict, selectedDistrict != "All Districts") {
                AlertDialog.Builder(ctx)
                    .setTitle("Filter by District")
                    .setItems(districts) { _, which ->
                        currentLimit = PAGE_SIZE
                        viewModel.setExploreDistrict(districts[which])
                    }
                    .show()
            })
        }

        ctrlRow.addView(SafarGoUi.glassChip(ctx, "Sort: $selectedSort", selectedSort != "Featured") {
            AlertDialog.Builder(ctx)
                .setTitle("Sort Destinations")
                .setItems(sortOptions) { _, which ->
                    viewModel.setExploreSort(sortOptions[which])
                }
                .show()
        })
        ctrlScroll.addView(ctrlRow)
        filterContainer.addView(ctrlScroll)

        // Category chips
        val catScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        val catRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        categoryOptions.forEach { cat ->
            catRow.addView(SafarGoUi.glassChip(ctx, cat, selectedCat == cat) {
                currentLimit = PAGE_SIZE
                viewModel.setExploreCategory(cat)
            })
        }
        catScroll.addView(catRow)
        filterContainer.addView(catScroll)

        // Recent searches when query is empty
        if (query.isBlank() && recentSearches.isNotEmpty()) {
            val recScroll = HorizontalScrollView(ctx).apply {
                isHorizontalScrollBarEnabled = false
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 8)
                }
            }
            val recRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            recentSearches.forEach { term ->
                recRow.addView(SafarGoUi.glassChip(ctx, "↺ $term", false) {
                    suppressWatcher = true
                    searchInput.setText(term)
                    suppressWatcher = false
                    viewModel.setExploreQuery(term)
                })
            }
            recRow.addView(SafarGoUi.glassChip(ctx, "Clear history", false) {
                viewModel.clearRecentSearches()
            })
            recScroll.addView(recRow)
            filterContainer.addView(recScroll)
        }

        // Apply deterministic filter & sort
        val filtered = SafarGoViewModel.filterAndSortDestinations(
            destinations = allDestinations,
            query = query,
            scopeFilter = scopeFilter,
            category = selectedCat,
            state = selectedState,
            district = selectedDistrict,
            sortBy = selectedSort
        )

        filterContainer.addView(TextView(ctx).apply {
            text = "${filtered.size} destination(s) • Offline-ready curated India catalog"
            textSize = 11f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 4))
        })

        if (filtered.isEmpty()) {
            adapter.submitList(emptyList())
            footerContainer.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No matching destinations",
                    "Try clearing your search or resetting state, district, and category filters.",
                    "Reset Filters"
                ) {
                    scopeFilter = "Popular"
                    currentLimit = PAGE_SIZE
                    suppressWatcher = true
                    searchInput.setText("")
                    suppressWatcher = false
                    viewModel.resetExploreFilters()
                }
            )
            return
        }

        val page = filtered.take(currentLimit)
        adapter.submitList(page)

        if (filtered.size > page.size) {
            footerContainer.addView(SafarGoUi.liquidGlassButton(ctx, "Load More (${filtered.size - page.size} remaining)") {
                currentLimit += PAGE_SIZE
                render()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 88)
                }
            })
        }
    }

    private class DestinationAdapter(
        private val onSaveToggle: (SafarDestination) -> Unit,
        private val onOpenDetail: (SafarDestination) -> Unit
    ) : ListAdapter<SafarDestination, DestinationAdapter.ViewHolder>(DIFF) {

        class ViewHolder(val card: LinearLayout) : RecyclerView.ViewHolder(card)

        override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
            val card = SafarGoUi.liquidGlassCard(parent.context, 12)
            return ViewHolder(card)
        }

        override fun onBindViewHolder(holder: ViewHolder, position: Int) {
            val dest = getItem(position)
            val ctx = holder.card.context
            holder.card.removeAllViews()

            val placeLine = listOf(dest.location, dest.district.takeIf { it.isNotBlank() && !it.equals(dest.location, true) }, dest.state.ifBlank { dest.country })
                .filterNotNull()
                .filter { it.isNotBlank() }
                .joinToString(", ")

            holder.card.addView(
                SafarGoUi.coverHeroCard(
                    context = ctx,
                    coverKey = dest.coverKey,
                    title = dest.title,
                    eyebrow = "${dest.category.uppercase()} • ${dest.durationLabel}",
                    subtitle = placeLine,
                    heightDp = 148,
                    cornerRadiusDp = 14,
                    onClick = { onOpenDetail(dest) }
                )
            )

            holder.card.addView(TextView(ctx).apply {
                text = dest.description
                textSize = 13f
                maxLines = 2
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })

            val actions = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            actions.addView(SafarGoUi.liquidGlassButton(ctx, if (dest.isSaved) "Saved" else "Save") {
                onSaveToggle(dest)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            actions.addView(SafarGoUi.neoTactileButton(ctx, "Details") {
                onOpenDetail(dest)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            holder.card.addView(actions)
        }

        companion object {
            val DIFF = object : DiffUtil.ItemCallback<SafarDestination>() {
                override fun areItemsTheSame(oldItem: SafarDestination, newItem: SafarDestination): Boolean =
                    oldItem.id == newItem.id

                override fun areContentsTheSame(oldItem: SafarDestination, newItem: SafarDestination): Boolean =
                    oldItem == newItem
            }
        }
    }

    companion object {
        private const val PAGE_SIZE = 8
    }
}
