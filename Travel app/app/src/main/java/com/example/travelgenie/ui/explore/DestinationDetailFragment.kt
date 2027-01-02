package com.example.travelgenie.ui.explore

import android.content.Intent
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class DestinationDetailFragment : Fragment() {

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
            setPadding(p, p, p, SafarGoUi.dp(ctx, 40))
        }
        scroll.addView(body)
        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val id = viewModel.selectedDestinationId.value
        val allDestinations = viewModel.destinations.value.orEmpty()
        val dest = allDestinations.find { it.id == id }
        if (dest == null) {
            body.addView(SafarGoUi.errorState(ctx, "Destination not found.") { nav.navigateBack() })
            return
        }

        val regionLabel = listOf(dest.location, dest.district.takeIf { it.isNotBlank() && !it.equals(dest.location, true) }, dest.state.ifBlank { dest.country })
            .filterNotNull()
            .filter { it.isNotBlank() }
            .joinToString(", ")

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                dest.title,
                regionLabel,
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.coverHeroCard(
                context = ctx,
                coverKey = dest.coverKey,
                title = dest.title,
                eyebrow = "${dest.category.uppercase()} • ${dest.durationLabel}",
                subtitle = regionLabel,
                heightDp = 210,
                cornerRadiusDp = 18
            )
        )

        // Actions: Save, Share, Map Directions, Add to Trip
        val row1 = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 8)
            }
        }
        row1.addView(SafarGoUi.liquidGlassButton(ctx, if (dest.isSaved) "Remove Saved" else "Save") {
            viewModel.toggleDestinationSaved(dest.id)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        row1.addView(SafarGoUi.liquidGlassButton(ctx, "Share") {
            val shareText = "${dest.title} ($regionLabel)\n${dest.description}\n\nShared from SafarGo"
            val sendIntent = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_TEXT, shareText)
            }
            startActivity(Intent.createChooser(sendIntent, "Share destination"))
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        body.addView(row1)

        val row2 = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        row2.addView(SafarGoUi.liquidGlassButton(ctx, "Directions") {
            openMapDirections(dest.title, dest.latitude, dest.longitude)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        row2.addView(SafarGoUi.neoTactileButton(ctx, "Add to My Trips") {
            viewModel.addDestinationToTrips(dest)
            Toast.makeText(ctx, "Added ${dest.location} to My Trips", Toast.LENGTH_SHORT).show()
            nav.openTab(SafarGoTab.TRIPS)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        body.addView(row2)

        // Overview & Location Facts
        val infoCard = SafarGoUi.liquidGlassCard(ctx, 16)
        infoCard.addView(sectionHeading(ctx, "Overview"))
        infoCard.addView(TextView(ctx).apply {
            text = dest.description
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 12))
        })

        infoCard.addView(sectionHeading(ctx, "Location & Visiting Notes"))
        val facts = buildString {
            if (dest.state.isNotBlank()) append("• State: ${dest.state}\n")
            if (dest.district.isNotBlank()) append("• District: ${dest.district}\n")
            if (dest.latitude != null && dest.longitude != null) {
                append("• Coordinates: ${"%.4f".format(dest.latitude)}, ${"%.4f".format(dest.longitude)}\n")
            }
            if (!dest.bestVisitingSeason.isNullOrBlank()) {
                append("• Typical visiting season: ${dest.bestVisitingSeason}\n")
            }
            if (dest.hasVerifiedRating && dest.rating > 0.0) {
                append("• Rating: ${dest.rating} (Verified)\n")
            } else {
                append("• Ratings, entry fees, opening hours, live weather, and safety advisories are intentionally not fabricated. Verify locally with official tourism boards before travel.")
            }
        }
        infoCard.addView(TextView(ctx).apply {
            text = facts.trim()
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 12))
        })

        if (dest.highlights.isNotEmpty()) {
            infoCard.addView(sectionHeading(ctx, "Nearby Attractions & Highlights"))
            dest.highlights.forEach { h ->
                infoCard.addView(TextView(ctx).apply {
                    text = "• $h"
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 4))
                })
            }
        }
        body.addView(infoCard)

        // Related Destinations
        val related = if (dest.relatedIds.isNotEmpty()) {
            dest.relatedIds.mapNotNull { rid -> allDestinations.find { it.id == rid } }
        } else {
            allDestinations.filter { it.id != dest.id && (it.state == dest.state || it.category == dest.category) }.take(3)
        }
        if (related.isNotEmpty()) {
            body.addView(SafarGoUi.sectionHeader(ctx, "Related Destinations"))
            related.forEach { rel ->
                body.addView(
                    SafarGoUi.coverHeroCard(
                        context = ctx,
                        coverKey = rel.coverKey,
                        title = rel.title,
                        eyebrow = "${rel.category.uppercase()} • ${rel.state}",
                        heightDp = 112,
                        cornerRadiusDp = 14
                    ) { nav.openDestinationDetail(rel.id) }
                )
            }
        }

        // Source Attribution & Verification Status
        val attrCard = SafarGoUi.liquidGlassCard(ctx, 14)
        attrCard.addView(TextView(ctx).apply {
            text = "Verification & Attribution"
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        attrCard.addView(TextView(ctx).apply {
            text = "Status: ${dest.verificationStatus}\nCover visual: Illustrative generated artwork (not an authentic site photograph).\n${dest.sourceAttribution}"
            textSize = 11f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, 0)
        })
        body.addView(attrCard)
    }

    private fun sectionHeading(ctx: android.content.Context, title: String): TextView = TextView(ctx).apply {
        text = title
        textSize = 15f
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
    }

    private fun openMapDirections(label: String, lat: Double?, lon: Double?) {
        val ctx = context ?: return
        val uri = if (lat != null && lon != null) {
            Uri.parse("geo:$lat,$lon?q=$lat,$lon(${Uri.encode(label)})")
        } else {
            Uri.parse("geo:0,0?q=${Uri.encode(label)}")
        }
        val intent = Intent(Intent.ACTION_VIEW, uri)
        try {
            startActivity(intent)
        } catch (_: Exception) {
            SafarGoUi.showGlassDialog(
                ctx,
                "Maps App Unavailable",
                "No map application was found on this device. Coordinates for $label: ${lat ?: "N/A"}, ${lon ?: "N/A"}."
            )
        }
    }
}
