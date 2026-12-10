package com.example.travelgenie.ui.maps

import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class MapsFragment : Fragment() {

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
        viewModel.profile.observe(viewLifecycleOwner) { render() }
        viewModel.destinations.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Maps & Locations",
                "Route & destination preview placeholder",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Map Placeholder: no live GPS or map SDK key is configured in Phase 1. No location permissions are requested."
            )
        )

        val mapCanvas = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.bg_dest_ocean)
            val p = SafarGoUi.dp(ctx, 22)
            setPadding(p, p, p, p)
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        mapCanvas.addView(TextView(ctx).apply {
            text = "Interactive Route Preview Placeholder"
            textSize = 18f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE)
        })
        mapCanvas.addView(TextView(ctx).apply {
            text = "Kyoto Station → Fushimi Inari (12 min rail) → Gion District (18 min walk)"
            textSize = 13f
            setTextColor(Color.parseColor("#E6FFFFFF"))
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, 0)
        })
        body.addView(mapCanvas)

        // Location Sharing Preference
        val prefCard = SafarGoUi.liquidGlassCard(ctx, 14)
        val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        val col = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        col.addView(TextView(ctx).apply {
            text = "Group Location Sharing (Preference Only)"
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        col.addView(TextView(ctx).apply {
            text = "Saved locally; does not transmit live coordinates in Phase 1."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        })
        val sw = Switch(ctx).apply {
            isChecked = viewModel.profile.value?.locationSharingEnabled == true
            setOnCheckedChangeListener { _, checked -> viewModel.setLocationSharingEnabled(checked) }
        }
        row.addView(col)
        row.addView(sw)
        prefCard.addView(row)
        body.addView(prefCard)

        // Destination Locations
        body.addView(SafarGoUi.sectionHeader(ctx, "Saved & Featured Locations"))
        viewModel.destinations.value.orEmpty().forEach { dest ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${dest.location}, ${dest.country}"
                textSize = 15f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            card.addView(TextView(ctx).apply {
                text = "Highlights: ${dest.highlights.joinToString(" • ")}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 8))
            })
            card.addView(SafarGoUi.liquidGlassButton(ctx, "View Destination") {
                nav.openDestinationDetail(dest.id)
            })
            body.addView(card)
        }
    }
}
