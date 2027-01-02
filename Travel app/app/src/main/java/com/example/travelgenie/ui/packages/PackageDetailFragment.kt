package com.example.travelgenie.ui.packages

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.data.model.HolidayPackage
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class PackageDetailFragment : Fragment() {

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
        viewModel.holidayPackages.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val id = viewModel.selectedPackageId.value
        val pkg = viewModel.holidayPackages.value.orEmpty().find { it.id == id }
        if (pkg == null) {
            body.addView(SafarGoUi.errorState(ctx, "Holiday package not found.") { nav.navigateBack() })
            return
        }

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                pkg.title,
                "${pkg.category.label} • ${pkg.state}",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.coverHeroCard(
                context = ctx,
                coverKey = pkg.category.coverKey,
                title = pkg.title,
                eyebrow = "${pkg.category.label.uppercase()} • ${pkg.durationLabel}",
                subtitle = "Demo Est. ₹${pkg.estimatedPriceInr} / traveler",
                heightDp = 210,
                cornerRadiusDp = 18
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Demo Package Notice: Estimated price (₹${pkg.estimatedPriceInr}) is illustrative only. Submitting a request does NOT confirm a live reservation or charge any payment."
            )
        )

        val actionRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        actionRow.addView(SafarGoUi.liquidGlassButton(ctx, if (pkg.isSaved) "Remove Saved" else "Save") {
            viewModel.togglePackageSaved(pkg.id)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        actionRow.addView(SafarGoUi.liquidGlassButton(ctx, "Share") {
            val text = "${pkg.title} (${pkg.state}, ${pkg.durationLabel})\nDemo Est. ₹${pkg.estimatedPriceInr}/traveler\n${pkg.summary}\n\nShared from SafarGo"
            val intent = Intent(Intent.ACTION_SEND).apply {
                type = "text/plain"
                putExtra(Intent.EXTRA_TEXT, text)
            }
            startActivity(Intent.createChooser(intent, "Share holiday package"))
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        body.addView(actionRow)

        val overviewCard = SafarGoUi.liquidGlassCard(ctx, 16)
        overviewCard.addView(sectionHeading(ctx, "Package Overview"))
        overviewCard.addView(TextView(ctx).apply {
            text = pkg.summary
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, 0)
        })
        body.addView(overviewCard)

        // Day-wise Itinerary
        val itinCard = SafarGoUi.liquidGlassCard(ctx, 16)
        itinCard.addView(sectionHeading(ctx, "Day-wise Itinerary"))
        pkg.itinerary.forEach { day ->
            itinCard.addView(TextView(ctx).apply {
                text = "Day ${day.dayNumber}: ${day.title}"
                textSize = 14f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 2))
            })
            itinCard.addView(TextView(ctx).apply {
                text = day.summary
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            })
        }
        body.addView(itinCard)

        // Inclusions & Exclusions
        val incCard = SafarGoUi.liquidGlassCard(ctx, 16)
        incCard.addView(sectionHeading(ctx, "Inclusions"))
        pkg.inclusions.forEach { item ->
            incCard.addView(bulletLine(ctx, "✓ $item"))
        }
        incCard.addView(sectionHeading(ctx, "Exclusions").apply {
            setPadding(0, SafarGoUi.dp(ctx, 10), 0, 0)
        })
        pkg.exclusions.forEach { item ->
            incCard.addView(bulletLine(ctx, "• $item"))
        }
        body.addView(incCard)

        body.addView(SafarGoUi.neoTactileButton(ctx, "Request Package Booking (Demo)") {
            openBookingRequestDialog(pkg, nav)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { bottomMargin = SafarGoUi.dp(ctx, 16) }
        })
    }

    private fun openBookingRequestDialog(pkg: HolidayPackage, nav: SafarGoNavigator) {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val pad = SafarGoUi.dp(ctx, 16)
            setPadding(pad, pad, pad, pad)
        }
        form.addView(TextView(ctx).apply {
            text = "This submits a demo booking request to your SafarGo Bookings list. No payment or live reservation is made."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })
        val etDate = EditText(ctx).apply {
            hint = "Preferred start date (e.g. 2027-02-15)"
        }
        val etTravelers = EditText(ctx).apply {
            hint = "Travelers (1–20)"
            setText("2")
            inputType = InputType.TYPE_CLASS_NUMBER
        }
        val etNotes = EditText(ctx).apply {
            hint = "Optional notes"
        }
        form.addView(etDate)
        form.addView(etTravelers)
        form.addView(etNotes)

        AlertDialog.Builder(ctx)
            .setTitle("Request Package")
            .setView(form)
            .setPositiveButton("Submit Demo Request") { _, _ ->
                val count = etTravelers.text.toString().toIntOrNull()?.coerceIn(1, 20) ?: 2
                viewModel.submitPackageBookingRequest(
                    pkg = pkg,
                    preferredDate = etDate.text.toString(),
                    travelersCount = count,
                    notes = etNotes.text.toString()
                ) { _, message ->
                    if (isAdded) {
                        SafarGoUi.showGlassDialog(
                            ctx,
                            "Demo Request Logged",
                            message,
                            positiveLabel = "View Bookings",
                            onPositive = { nav.openTab(SafarGoTab.BOOKINGS) }
                        )
                    }
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun sectionHeading(ctx: android.content.Context, title: String): TextView = TextView(ctx).apply {
        text = title
        textSize = 15f
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
    }

    private fun bulletLine(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 13f
        setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        setPadding(0, SafarGoUi.dp(ctx, 4), 0, 0)
    }
}
