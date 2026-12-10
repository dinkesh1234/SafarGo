package com.example.travelgenie.ui.profile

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
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class SettingsFragment : Fragment() {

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
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value ?: return

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Settings",
                "Appearance, preferences & support",
                onBack = { nav.navigateBack() }
            )
        )

        // Theme Selection
        val themeCard = SafarGoUi.liquidGlassCard(ctx, 16)
        themeCard.addView(TextView(ctx).apply {
            text = "Theme Selection"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })
        val themeRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        AppThemeMode.values().forEach { mode ->
            themeRow.addView(SafarGoUi.glassChip(ctx, mode.label, profile.themeMode == mode) {
                viewModel.setThemeMode(mode)
            })
        }
        themeCard.addView(themeRow)
        body.addView(themeCard)

        // Preferences
        val prefCard = SafarGoUi.liquidGlassCard(ctx, 16)
        val notifRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        notifRow.addView(TextView(ctx).apply {
            text = "Notifications (Local Prototype)"
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        notifRow.addView(Switch(ctx).apply {
            isChecked = profile.notificationsEnabled
            setOnCheckedChangeListener { _, checked -> viewModel.setNotificationsEnabled(checked) }
        })
        prefCard.addView(notifRow)
        prefCard.addView(TextView(ctx).apply {
            text = "Language: ${profile.language} • Privacy: On-device prototype data only"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 10), 0, 0)
        })
        body.addView(prefCard)

        // Help, FAQ, About SafarGo
        val aboutCard = SafarGoUi.liquidGlassCard(ctx, 16)
        aboutCard.addView(TextView(ctx).apply {
            text = "About SafarGo"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        aboutCard.addView(TextView(ctx).apply {
            text = "SAFARGO — Your journey. Your way.\nPhase 1 Frontend Prototype built with Kotlin, XML, Material 3, MVVM, and Liquid Glass / Neo-Tactile design."
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 10))
        })
        aboutCard.addView(SafarGoUi.liquidGlassButton(ctx, "Help & FAQ") {
            SafarGoUi.showGlassDialog(
                ctx,
                "SafarGo FAQ (Phase 1)",
                "• Are bookings real? No, all bookings are sample prototype records.\n• Does SOS send real alerts? No, SOS is simulated locally in Phase 1.\n• Does AI use a live API? No, responses use local sample templates."
            )
        })
        body.addView(aboutCard)

        // Sign out
        body.addView(SafarGoUi.neoTactileButton(ctx, "Sign Out (Return to Auth)", isDanger = true) {
            viewModel.signOutPrototype()
        })
    }
}
