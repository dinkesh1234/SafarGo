package com.example.travelgenie.ui.safety

import android.graphics.Typeface
import android.os.Bundle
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
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class SafetyFragment : Fragment() {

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
        viewModel.safetyContacts.observe(viewLifecycleOwner) { render() }
        viewModel.safetyCheckIns.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Safety & Emergency",
                "Honest prototype safety tools",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Important Prototype Notice: SOS and check-in actions are simulated locally. No real SMS, phone call, or GPS alert is sent to contacts."
            )
        )

        // SOS & Check-In Card
        val sosCard = SafarGoUi.liquidGlassCard(ctx, 16)
        sosCard.addView(TextView(ctx).apply {
            text = "Emergency & Check-In Controls (Simulated)"
            textSize = 16f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        sosCard.addView(TextView(ctx).apply {
            text = "In an actual emergency, dial local emergency services directly. This prototype records local test events only."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 12))
        })
        val btnRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        btnRow.addView(SafarGoUi.liquidGlassButton(ctx, "Log Safe Check-In") {
            viewModel.logSimulatedCheckIn(isSos = false)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        btnRow.addView(SafarGoUi.neoTactileButton(ctx, "Simulate SOS", isDanger = true) {
            SafarGoUi.showGlassDialog(
                ctx,
                "Simulate SOS (Prototype)",
                "This will log a local simulated SOS entry. It will NOT notify contacts or transmit your location.",
                "Log Simulated SOS"
            ) {
                viewModel.logSimulatedCheckIn(isSos = true)
            }
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        sosCard.addView(btnRow)
        body.addView(sosCard)

        // Emergency Contacts
        body.addView(SafarGoUi.sectionHeader(ctx, "Emergency Contacts", "+ Add Contact") {
            openAddContactDialog()
        })
        val contacts = viewModel.safetyContacts.value.orEmpty()
        if (contacts.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "No emergency contacts", "Add a trusted contact for quick reference."))
        } else {
            contacts.forEach { c ->
                val card = SafarGoUi.liquidGlassCard(ctx, 12)
                card.addView(TextView(ctx).apply {
                    text = "${c.name} (${c.relation})"
                    textSize = 14f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                })
                card.addView(TextView(ctx).apply {
                    text = c.phone
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                })
                body.addView(card)
            }
        }

        // Check-In History
        body.addView(SafarGoUi.sectionHeader(ctx, "Local Check-In Log"))
        viewModel.safetyCheckIns.value.orEmpty().forEach { chk ->
            val card = SafarGoUi.liquidGlassCard(ctx, 12)
            card.addView(TextView(ctx).apply {
                text = chk.timestamp
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (chk.isSimulatedSos) R.color.danger_red else R.color.primary_action
                    )
                )
            })
            card.addView(TextView(ctx).apply {
                text = chk.message
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            })
            body.addView(card)
        }
    }

    private fun openAddContactDialog() {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etName = EditText(ctx).apply { hint = "Contact Name *" }
        val etRel = EditText(ctx).apply { hint = "Relation (e.g., Sister, Friend)" }
        val etPhone = EditText(ctx).apply { hint = "Phone Number *" }
        listOf(etName, etRel, etPhone).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Add Emergency Contact")
            .setView(form)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val n = etName.text.toString().trim()
                val p = etPhone.text.toString().trim()
                if (n.isEmpty()) {
                    etName.error = "Name required"
                    return@setOnClickListener
                }
                if (p.isEmpty()) {
                    etPhone.error = "Phone required"
                    return@setOnClickListener
                }
                viewModel.addSafetyContact(n, etRel.text.toString(), p)
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
