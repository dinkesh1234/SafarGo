package com.example.travelgenie.ui.maps

import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.SafarDestination
import com.example.travelgenie.data.safety.GeoUtils
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import java.util.Locale

class MapsFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var searchQuery: String = ""
    private var fromDest: SafarDestination? = null
    private var toDest: SafarDestination? = null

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
        viewModel.profile.observe(viewLifecycleOwner) { render() }
        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val withCoords = viewModel.destinations.value.orEmpty().filter {
            it.latitude != null && it.longitude != null
        }
        if (fromDest == null) fromDest = withCoords.firstOrNull()
        if (toDest == null) toDest = withCoords.getOrNull(1)

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Maps & Locations",
                "Coordinates, straight-line distance & external maps",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "No billing-dependent Maps SDK key is required. Route navigation opens your installed maps app. Distances below are straight-line (Haversine), not actual road distance or ETA."
            )
        )

        // Straight-line Distance Calculator Card
        val distCard = SafarGoUi.liquidGlassCard(ctx, 16)
        distCard.addView(TextView(ctx).apply {
            text = "Straight-Line Distance Calculator"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        val pickerRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = SafarGoUi.dp(ctx, 8)
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        pickerRow.addView(SafarGoUi.liquidGlassButton(ctx, "From: ${fromDest?.location ?: "Select"}") {
            val labels = withCoords.map { "${it.location}, ${it.state}" }.toTypedArray()
            AlertDialog.Builder(ctx).setTitle("Origin").setItems(labels) { _, w ->
                fromDest = withCoords[w]; render()
            }.show()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        pickerRow.addView(SafarGoUi.liquidGlassButton(ctx, "To: ${toDest?.location ?: "Select"}") {
            val labels = withCoords.map { "${it.location}, ${it.state}" }.toTypedArray()
            AlertDialog.Builder(ctx).setTitle("Destination").setItems(labels) { _, w ->
                toDest = withCoords[w]; render()
            }.show()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        distCard.addView(pickerRow)

        val a = fromDest
        val b = toDest
        val km = if (a?.latitude != null && a.longitude != null && b?.latitude != null && b.longitude != null) {
            GeoUtils.straightLineDistanceKm(a.latitude, a.longitude, b.latitude, b.longitude)
        } else null
        distCard.addView(TextView(ctx).apply {
            text = if (km != null) {
                "Straight-line distance: ${String.format(Locale.US, "%.1f", km)} km (actual road/rail distance will be longer)."
            } else {
                "Select two destinations with coordinates to calculate distance."
            }
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        body.addView(distCard)

        // Location Sharing Consent Preference
        val prefCard = SafarGoUi.liquidGlassCard(ctx, 14)
        val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        val col = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        col.addView(TextView(ctx).apply {
            text = "Location Sharing Consent"
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        col.addView(TextView(ctx).apply {
            text = "Off by default. No background GPS tracking or public exposure."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        })
        row.addView(col)
        row.addView(Switch(ctx).apply {
            isChecked = viewModel.profile.value?.locationSharingEnabled == true
            setOnCheckedChangeListener { _, checked -> viewModel.setLocationSharingEnabled(checked) }
        })
        prefCard.addView(row)
        body.addView(prefCard)

        // Search Locations
        body.addView(
            SafarGoUi.glassSearchBar(ctx, "Search city, state, or landmark...", searchQuery) { q ->
                searchQuery = q
                render()
            }
        )

        body.addView(SafarGoUi.sectionHeader(ctx, "Destinations & Coordinates"))
        val q = searchQuery.trim().lowercase(Locale.US)
        val filtered = viewModel.destinations.value.orEmpty().filter { d ->
            q.isEmpty() ||
                d.title.lowercase(Locale.US).contains(q) ||
                d.location.lowercase(Locale.US).contains(q) ||
                d.state.lowercase(Locale.US).contains(q)
        }

        filtered.forEach { dest ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${dest.location}, ${dest.state.ifBlank { dest.country }}"
                textSize = 15f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            val coordsText = if (dest.latitude != null && dest.longitude != null) {
                "Coords: ${String.format(Locale.US, "%.4f", dest.latitude)}, ${String.format(Locale.US, "%.4f", dest.longitude)}"
            } else "Coordinates unavailable"
            card.addView(TextView(ctx).apply {
                text = "$coordsText • ${dest.highlights.joinToString(" • ")}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 8))
            })
            val btns = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            btns.addView(SafarGoUi.liquidGlassButton(ctx, "Open Map") {
                val uri = if (dest.latitude != null && dest.longitude != null) {
                    Uri.parse("geo:${dest.latitude},${dest.longitude}?q=${dest.latitude},${dest.longitude}(${Uri.encode(dest.title)})")
                } else {
                    Uri.parse("geo:0,0?q=${Uri.encode("${dest.title} ${dest.state}")}")
                }
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                } catch (_: Exception) {
                    Toast.makeText(ctx, "No maps app available on this device.", Toast.LENGTH_SHORT).show()
                }
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            btns.addView(SafarGoUi.neoTactileButton(ctx, "Details") {
                nav.openDestinationDetail(dest.id)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(btns)
            body.addView(card)
        }
    }
}
