package com.example.travelgenie.ui.profile

import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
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

class ProfileFragment : Fragment() {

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
            setPadding(p, p, p, SafarGoUi.dp(ctx, 108))
        }
        scroll.addView(body)
        viewModel.profile.observe(viewLifecycleOwner) { render() }
        viewModel.isSyncingProfile.observe(viewLifecycleOwner) { render() }
        viewModel.profileSyncMessage.observe(viewLifecycleOwner) { render() }
        viewModel.currentUserUid.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value ?: return

        body.addView(TextView(ctx).apply {
            text = "Profile"
            textSize = 23f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })

        // Profile Summary Card
        val card = SafarGoUi.liquidGlassCard(ctx, 18)
        val top = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        top.addView(SafarGoUi.profileAvatar(ctx, profile.name, 56))
        val info = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(SafarGoUi.dp(ctx, 14), 0, 0, 0)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        info.addView(TextView(ctx).apply {
            text = profile.name
            textSize = 18f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        info.addView(TextView(ctx).apply {
            text = profile.email
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        })
        info.addView(TextView(ctx).apply {
            text = "${profile.homeCity} • ${profile.travelStyle}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
        })
        top.addView(info)
        card.addView(top)

        val syncMsg = viewModel.profileSyncMessage.value
        val isSyncing = viewModel.isSyncingProfile.value == true
        val uid = viewModel.currentUserUid.value
        val statusText = when {
            isSyncing -> "Syncing profile with SafarGo cloud..."
            !syncMsg.isNullOrBlank() -> syncMsg
            !uid.isNullOrBlank() -> "Firebase account connected"
            else -> null
        }
        if (statusText != null) {
            card.addView(TextView(ctx).apply {
                text = statusText
                textSize = 11f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
            })
        }

        val btnRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = SafarGoUi.dp(ctx, 14)
            }
        }
        btnRow.addView(SafarGoUi.liquidGlassButton(ctx, "Edit Profile") { openEditProfileDialog() }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 8)
            }
        })
        btnRow.addView(SafarGoUi.neoTactileButton(ctx, "Settings") { nav.openSettings() }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        card.addView(btnRow)
        body.addView(card)

        // Travel Modules Shortcuts
        body.addView(SafarGoUi.sectionHeader(ctx, "Travel Modules"))
        val modules = listOf(
            "Group Travel & Shared Trips" to { nav.openGroupTravel() },
            "Budget & Expense Splitting" to { nav.openBudget() },
            "AI Travel Assistant (Simulated)" to { nav.openAiAssistant() },
            "Safety & Emergency Contacts" to { nav.openSafety() },
            "Notifications" to { nav.openNotifications() }
        )
        modules.forEach { (title, action) ->
            val modCard = SafarGoUi.liquidGlassCard(ctx, 14)
            modCard.addView(TextView(ctx).apply {
                text = title
                textSize = 14f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            modCard.setOnClickListener { action() }
            body.addView(modCard)
        }
    }

    private fun openEditProfileDialog() {
        val ctx = requireContext()
        val p = viewModel.profile.value ?: return
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val pad = SafarGoUi.dp(ctx, 16)
            setPadding(pad, pad, pad, pad)
        }
        val etName = EditText(ctx).apply { hint = "Name"; setText(p.name) }
        val etCity = EditText(ctx).apply { hint = "Home City"; setText(p.homeCity) }
        val etStyle = EditText(ctx).apply { hint = "Travel Style"; setText(p.travelStyle) }
        val etLang = EditText(ctx).apply { hint = "Language"; setText(p.language) }
        listOf(etName, etCity, etStyle, etLang).forEach { form.addView(it) }

        AlertDialog.Builder(ctx)
            .setTitle("Edit Profile")
            .setView(form)
            .setPositiveButton("Save") { _, _ ->
                viewModel.updateProfile(
                    etName.text.toString(),
                    etCity.text.toString(),
                    etStyle.text.toString(),
                    etLang.text.toString()
                )
            }
            .setNegativeButton("Cancel", null)
            .show()
    }
}
