package com.example.travelgenie.ui.explore

import android.graphics.Color
import android.graphics.Typeface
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
import com.example.travelgenie.data.model.BannerStyle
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
        val dest = viewModel.destinations.value.orEmpty().find { it.id == id }
        if (dest == null) {
            body.addView(SafarGoUi.errorState(ctx, "Destination not found.") { nav.navigateBack() })
            return
        }

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                dest.title,
                "${dest.location}, ${dest.country}",
                onBack = { nav.navigateBack() }
            )
        )

        val hero = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(
                when (dest.bannerStyle) {
                    BannerStyle.OCEAN -> R.drawable.bg_dest_ocean
                    BannerStyle.TWILIGHT -> R.drawable.bg_dest_twilight
                    BannerStyle.ALPINE -> R.drawable.bg_dest_alpine
                }
            )
            val p = SafarGoUi.dp(ctx, 20)
            setPadding(p, p, p, p)
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        hero.addView(TextView(ctx).apply {
            text = "${dest.category} • ${dest.durationLabel} • ★ ${dest.rating}"
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.parseColor("#D9FFFFFF"))
        })
        hero.addView(TextView(ctx).apply {
            text = "Sample Est. Budget: $${dest.estimatedBudgetUsd}"
            textSize = 18f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE)
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, 0)
        })
        body.addView(hero)

        val infoCard = SafarGoUi.liquidGlassCard(ctx, 16)
        infoCard.addView(TextView(ctx).apply {
            text = "Overview"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        infoCard.addView(TextView(ctx).apply {
            text = dest.description
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 12))
        })
        infoCard.addView(TextView(ctx).apply {
            text = "Highlights"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 6))
        })
        dest.highlights.forEach { h ->
            infoCard.addView(TextView(ctx).apply {
                text = "• $h"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 4))
            })
        }
        body.addView(infoCard)

        val actions = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        actions.addView(SafarGoUi.liquidGlassButton(ctx, if (dest.isSaved) "Remove Saved" else "Save Place") {
            viewModel.toggleDestinationSaved(dest.id)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        actions.addView(SafarGoUi.neoTactileButton(ctx, "Add to My Trips") {
            viewModel.addDestinationToTrips(dest)
            Toast.makeText(ctx, "Added ${dest.location} to My Trips (Prototype)", Toast.LENGTH_SHORT).show()
            nav.openTab(SafarGoTab.TRIPS)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        body.addView(actions)
    }
}
