package com.example.travelgenie.ui.safety

import android.content.Intent
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.safety.GeoUtils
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
        viewModel.profile.observe(viewLifecycleOwner) { render() }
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
                "Verified India helplines, contacts & check-ins",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Safety Disclosure: Dialer buttons open your native phone app so you place any call manually. Simulated check-in/SOS logs stay strictly local — no emergency service is contacted automatically."
            )
        )

        // Official India Emergency Helplines (offline available)
        body.addView(SafarGoUi.sectionHeader(ctx, "Official India Emergency Helplines"))
        val helpCard = SafarGoUi.liquidGlassCard(ctx, 14)
        GeoUtils.INDIA_EMERGENCY_HELPLINES.forEach { hl ->
            val row = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 6))
            }
            val col = LinearLayout(ctx).apply {
                orientation = LinearLayout.VERTICAL
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            }
            col.addView(TextView(ctx).apply {
                text = "${hl.label} — ${hl.number}"
                textSize = 14f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            col.addView(TextView(ctx).apply {
                text = hl.description
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            })
            row.addView(col)
            row.addView(SafarGoUi.liquidGlassButton(ctx, "Dial ${hl.number}") {
                openDialer(hl.number)
            })
            helpCard.addView(row)
        }
        body.addView(helpCard)

        // SOS & Check-In Card
        val sosCard = SafarGoUi.liquidGlassCard(ctx, 16)
        sosCard.addView(TextView(ctx).apply {
            text = "Manual Check-In & Consent Controls"
            textSize = 16f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        val sharingOn = viewModel.profile.value?.locationSharingEnabled == true
        sosCard.addView(TextView(ctx).apply {
            text = "Location Sharing Consent: ${if (sharingOn) "Enabled (preference only; manual/no silent tracking)" else "Disabled"}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, if (sharingOn) R.color.primary_action else R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 10))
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
                "Simulate SOS (Local Test)",
                "This logs a local test event ONLY. It does NOT call emergency services or transmit your location.",
                "Log Simulated SOS"
            ) { viewModel.logSimulatedCheckIn(isSos = true) }
        }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        sosCard.addView(btnRow)
        if (sharingOn) {
            sosCard.addView(SafarGoUi.liquidGlassButton(ctx, "Revoke Location Sharing Consent") {
                viewModel.setLocationSharingEnabled(false)
                Toast.makeText(ctx, "Location sharing consent revoked.", Toast.LENGTH_SHORT).show()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 8)
                }
            })
        }
        body.addView(sosCard)

        // Emergency Contacts
        body.addView(SafarGoUi.sectionHeader(ctx, "Personal Emergency Contacts", "+ Add Contact") {
            openAddContactDialog()
        })
        val contacts = viewModel.safetyContacts.value.orEmpty()
        if (contacts.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "No emergency contacts", "Add a trusted contact for offline quick reference."))
        } else {
            contacts.forEach { c ->
                val card = SafarGoUi.liquidGlassCard(ctx, 12)
                val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
                val col = LinearLayout(ctx).apply {
                    orientation = LinearLayout.VERTICAL
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                }
                col.addView(TextView(ctx).apply {
                    text = "${c.name} (${c.relation})"
                    textSize = 14f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                })
                col.addView(TextView(ctx).apply {
                    text = c.phone
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                })
                row.addView(col)
                row.addView(SafarGoUi.liquidGlassButton(ctx, "Dial") { openDialer(c.phone) })
                card.addView(row)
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
                    ContextCompat.getColor(ctx, if (chk.isSimulatedSos) R.color.danger_red else R.color.primary_action)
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

    private fun openDialer(phoneNumber: String) {
        val ctx = context ?: return
        val intent = Intent(Intent.ACTION_DIAL, Uri.parse("tel:${Uri.encode(phoneNumber)}"))
        try {
            startActivity(intent)
        } catch (_: Exception) {
            Toast.makeText(ctx, "No phone dialer available. Number: $phoneNumber", Toast.LENGTH_LONG).show()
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
