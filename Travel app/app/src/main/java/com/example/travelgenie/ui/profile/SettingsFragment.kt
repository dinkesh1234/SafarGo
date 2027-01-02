package com.example.travelgenie.ui.profile

import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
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

    private val supportedLanguages = arrayOf(
        "English", "Hindi", "Marathi", "Gujarati",
        "Tamil", "Telugu", "Bengali", "Kannada", "Malayalam"
    )
    private val supportedCurrencies = arrayOf("INR", "USD", "EUR", "GBP")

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
        viewModel.isEmailVerified.observe(viewLifecycleOwner) { render() }
        viewModel.isDeletingAccount.observe(viewLifecycleOwner) { render() }
        viewModel.profileSyncMessage.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value ?: return
        val isVerified = viewModel.isEmailVerified.value == true || profile.emailVerified
        val isDeleting = viewModel.isDeletingAccount.value == true

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Settings",
                "Appearance, privacy, security & support",
                onBack = { nav.navigateBack() }
            )
        )

        // 1. Theme Selection
        val themeCard = SafarGoUi.liquidGlassCard(ctx, 16)
        themeCard.addView(sectionTitle(ctx, "Appearance & Theme"))
        val themeRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        AppThemeMode.values().forEach { mode ->
            themeRow.addView(SafarGoUi.glassChip(ctx, mode.label, profile.themeMode == mode) {
                viewModel.setThemeMode(mode)
            })
        }
        themeCard.addView(themeRow)
        themeCard.addView(helperNote(ctx, "Saved immediately on device and synced to your account."))
        body.addView(themeCard)

        // 2. Language, Currency & Notifications
        val prefCard = SafarGoUi.liquidGlassCard(ctx, 16)
        prefCard.addView(sectionTitle(ctx, "Language, Currency & Notifications"))
        prefCard.addView(switchRow(ctx, "Travel & Booking Notifications", profile.notificationsEnabled) {
            viewModel.setNotificationsEnabled(it)
        })
        prefCard.addView(selectorRow(ctx, "Language", profile.language) { openLanguagePicker(profile.language) })
        prefCard.addView(selectorRow(ctx, "Preferred Currency", profile.preferredCurrency) { openCurrencyPicker(profile.preferredCurrency) })
        body.addView(prefCard)

        // 3. Privacy & Consent Controls
        val privacyCard = SafarGoUi.liquidGlassCard(ctx, 16)
        privacyCard.addView(sectionTitle(ctx, "Privacy & Consent Controls"))
        privacyCard.addView(switchRow(ctx, "Live Location Sharing Consent", profile.locationSharingEnabled) {
            viewModel.setLocationSharingEnabled(it)
        })
        privacyCard.addView(switchRow(ctx, "Privacy Policy Acknowledged", profile.privacyConsentAccepted) {
            viewModel.setPrivacyConsentAccepted(it)
        })
        privacyCard.addView(switchRow(ctx, "Optional Usage Analytics", profile.analyticsOptIn) {
            viewModel.setAnalyticsOptIn(it)
        })
        privacyCard.addView(helperNote(ctx, "Profile photos stay strictly on device. No personal data is sold."))
        body.addView(privacyCard)

        // 4. Account & Security
        val securityCard = SafarGoUi.liquidGlassCard(ctx, 16)
        securityCard.addView(sectionTitle(ctx, "Account & Security"))
        val uid = viewModel.currentUserUid.value
        securityCard.addView(TextView(ctx).apply {
            text = "Account: ${profile.email.ifBlank { "Signed out" }}\n" +
                "Verification: ${if (isVerified) "Verified" else "Unverified"}\n" +
                "Cloud Status: ${viewModel.profileSyncMessage.value ?: if (uid != null) "Connected" else "Local only"}"
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })
        if (!uid.isNullOrBlank()) {
            if (!isVerified) {
                securityCard.addView(SafarGoUi.liquidGlassButton(ctx, "Resend Verification Email") {
                    viewModel.sendEmailVerification()
                    SafarGoUi.showGlassDialog(
                        ctx,
                        "Verification Email",
                        "If your email is valid and online, Firebase will deliver a verification link shortly."
                    )
                }.apply { layoutParams = matchBottom(ctx, 8) })
                securityCard.addView(SafarGoUi.liquidGlassButton(ctx, "Refresh Verification Status") {
                    viewModel.refreshEmailVerification { verified ->
                        if (isAdded) {
                            SafarGoUi.showGlassDialog(
                                ctx,
                                "Verification Status",
                                if (verified) "Your email address is verified." else "Email is not verified yet. Please check your inbox."
                            )
                        }
                    }
                }.apply { layoutParams = matchBottom(ctx, 8) })
            }
            securityCard.addView(SafarGoUi.liquidGlassButton(ctx, "Change Password") {
                openChangePasswordDialog()
            }.apply { layoutParams = matchBottom(ctx, 8) })
            securityCard.addView(SafarGoUi.liquidGlassButton(ctx, "Send Password Reset Email") {
                viewModel.sendPasswordReset(profile.email)
                SafarGoUi.showGlassDialog(
                    ctx,
                    "Password Reset",
                    "Reset link requested for ${profile.email}."
                )
            }.apply { layoutParams = matchBottom(ctx, 8) })
            securityCard.addView(SafarGoUi.liquidGlassButton(ctx, "Sync Profile Now") {
                viewModel.retryProfileSync()
            })
        }
        body.addView(securityCard)

        // 5. Help, Support, About & Legal
        val aboutCard = SafarGoUi.liquidGlassCard(ctx, 16)
        aboutCard.addView(sectionTitle(ctx, "Help, Support & Legal"))
        aboutCard.addView(TextView(ctx).apply {
            text = "SAFARGO v1.0 — Your journey. Your way.\nControlled academic build backed by Firebase Auth & Firestore."
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })
        aboutCard.addView(SafarGoUi.liquidGlassButton(ctx, "Help & Support / FAQ") {
            SafarGoUi.showGlassDialog(
                ctx,
                "SafarGo Help & Support",
                "• Account & Profile: Backed by Firebase Authentication and Cloud Firestore with local offline caching.\n" +
                    "• Profile Photos: Stored locally on device (zero storage permissions; Firebase Storage requires Blaze plan).\n" +
                    "• Bookings & SOS: Simulated in this academic build — no real payments or emergency SMS are dispatched.\n" +
                    "• Support Contact (Project): support@safargo.app"
            )
        }.apply { layoutParams = matchBottom(ctx, 8) })
        aboutCard.addView(SafarGoUi.liquidGlassButton(ctx, "About SafarGo & Attributions") {
            SafarGoUi.showGlassDialog(
                ctx,
                "About SafarGo",
                "SafarGo — Android Travel Companion (Kotlin, XML, Material 3, MVVM).\n\n" +
                    "Open Data Attributions:\n" +
                    "• © OpenStreetMap contributors (ODbL 1.0)\n" +
                    "• Overture Maps Foundation (CDLA-Permissive-2.0 / Apache-2.0)\n" +
                    "• GeoNames (CC BY 4.0)\n" +
                    "• Wikidata (CC0 1.0)\n" +
                    "• OurAirports (Public Domain)"
            )
        }.apply { layoutParams = matchBottom(ctx, 8) })
        aboutCard.addView(SafarGoUi.liquidGlassButton(ctx, "Terms of Service") {
            SafarGoUi.showGlassDialog(
                ctx,
                "Terms of Service",
                "1. Academic Project Scope: SafarGo is provided as a controlled educational travel-planning application.\n" +
                    "2. Account Security: Keep your credentials confidential; do not share your account.\n" +
                    "3. Travel Accuracy: Destination facts may change over time. Verify timings, safety, and closures independently before travel.\n" +
                    "4. Acceptable Use: Do not misuse SOS, booking, or group features, or attempt unauthorized access."
            )
        }.apply { layoutParams = matchBottom(ctx, 8) })
        aboutCard.addView(SafarGoUi.liquidGlassButton(ctx, "Privacy Policy") {
            SafarGoUi.showGlassDialog(
                ctx,
                "Privacy Policy",
                "1. Data Collected: Name, email, optional phone number, travel preferences, and optional bio stored in Firebase Auth/Firestore.\n" +
                    "2. Profile Photos: Stored only in private app storage on your device.\n" +
                    "3. Security: Access is isolated per user UID via Firestore Security Rules. Passwords are handled exclusively by Firebase Authentication.\n" +
                    "4. Your Controls: You may update preferences, opt out of analytics, sign out, or permanently delete your account from Settings."
            )
        })
        body.addView(aboutCard)

        // 6. Sign Out & Account Deletion
        val actionsCard = SafarGoUi.liquidGlassCard(ctx, 16)
        actionsCard.addView(sectionTitle(ctx, "Session & Account Removal"))
        actionsCard.addView(SafarGoUi.liquidGlassButton(ctx, "Sign Out") {
            SafarGoUi.showGlassDialog(
                ctx,
                "Sign Out",
                "Are you sure you want to sign out of SafarGo on this device?",
                positiveLabel = "Sign Out",
                onPositive = { viewModel.signOut() }
            )
        }.apply { layoutParams = matchBottom(ctx, 10) })

        if (isDeleting) {
            actionsCard.addView(SafarGoUi.loadingIndicator(ctx, "Deleting account..."))
        } else {
            actionsCard.addView(SafarGoUi.neoTactileButton(ctx, "Delete Account", isDanger = true) {
                openDeleteAccountDialog()
            })
        }
        body.addView(actionsCard)
    }

    private fun sectionTitle(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 15f
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
    }

    private fun helperNote(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 11f
        setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
    }

    private fun matchBottom(ctx: android.content.Context, dpMargin: Int): LinearLayout.LayoutParams =
        LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = SafarGoUi.dp(ctx, dpMargin) }

    private fun switchRow(
        ctx: android.content.Context,
        label: String,
        checked: Boolean,
        onToggle: (Boolean) -> Unit
    ): LinearLayout = LinearLayout(ctx).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 4))
        addView(TextView(ctx).apply {
            text = label
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        addView(Switch(ctx).apply {
            contentDescription = label
            isChecked = checked
            setOnCheckedChangeListener { _, isChecked -> onToggle(isChecked) }
        })
    }

    private fun selectorRow(
        ctx: android.content.Context,
        label: String,
        currentValue: String,
        onClick: () -> Unit
    ): LinearLayout = LinearLayout(ctx).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 4))
        addView(TextView(ctx).apply {
            text = label
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        addView(SafarGoUi.liquidGlassButton(ctx, currentValue, onClick))
    }

    private fun openLanguagePicker(current: String) {
        val ctx = requireContext()
        val checkedIdx = supportedLanguages.indexOfFirst { it.equals(current, ignoreCase = true) }.coerceAtLeast(0)
        AlertDialog.Builder(ctx)
            .setTitle("Select Language")
            .setSingleChoiceItems(supportedLanguages, checkedIdx) { dialog, which ->
                viewModel.setLanguage(supportedLanguages[which])
                dialog.dismiss()
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun openCurrencyPicker(current: String) {
        val ctx = requireContext()
        val checkedIdx = supportedCurrencies.indexOfFirst { it.equals(current, ignoreCase = true) }.coerceAtLeast(0)
        AlertDialog.Builder(ctx)
            .setTitle("Preferred Currency")
            .setSingleChoiceItems(supportedCurrencies, checkedIdx) { dialog, which ->
                viewModel.setPreferredCurrency(supportedCurrencies[which])
                dialog.dismiss()
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun openChangePasswordDialog() {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val pad = SafarGoUi.dp(ctx, 16)
            setPadding(pad, pad, pad, pad)
        }
        val etCurrent = EditText(ctx).apply {
            hint = "Current password"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        val etNew = EditText(ctx).apply {
            hint = "New password (min 6 chars)"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        val etConfirm = EditText(ctx).apply {
            hint = "Confirm new password"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        listOf(etCurrent, etNew, etConfirm).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Change Password")
            .setView(form)
            .setPositiveButton("Update", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val cur = etCurrent.text.toString()
                val nw = etNew.text.toString()
                val cf = etConfirm.text.toString()
                if (cur.isEmpty()) {
                    etCurrent.error = "Enter your current password"
                    return@setOnClickListener
                }
                if (nw.length < 6) {
                    etNew.error = "Minimum 6 characters required"
                    return@setOnClickListener
                }
                if (nw != cf) {
                    etConfirm.error = "Passwords do not match"
                    return@setOnClickListener
                }
                viewModel.changePassword(
                    currentPassword = cur,
                    newPassword = nw,
                    onSuccess = {
                        dialog.dismiss()
                        if (isAdded) {
                            SafarGoUi.showGlassDialog(ctx, "Password Updated", "Your Firebase password has been changed.")
                        }
                    },
                    onError = { err ->
                        etCurrent.error = err
                    }
                )
            }
        }
        dialog.show()
    }

    private fun openDeleteAccountDialog() {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val pad = SafarGoUi.dp(ctx, 16)
            setPadding(pad, pad, pad, pad)
        }
        form.addView(TextView(ctx).apply {
            text = "This permanently deletes your Firebase Auth sign-in, clears local profile data/photo on this device, and redacts your editable Firestore profile fields (display name, phone, preferences). On the Firebase Spark plan without Cloud Functions, your base Firestore document identifier/email cannot be client-deleted automatically and remains pending admin removal. Type DELETE to confirm."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
        })
        val etConfirm = EditText(ctx).apply { hint = "Type DELETE" }
        val etPassword = EditText(ctx).apply {
            hint = "Current password (recommended for re-auth)"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        form.addView(etConfirm)
        form.addView(etPassword)

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Delete Account")
            .setView(form)
            .setPositiveButton("Delete Forever", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                if (etConfirm.text.toString().trim() != "DELETE") {
                    etConfirm.error = "Please type DELETE exactly"
                    return@setOnClickListener
                }
                val pwd = etPassword.text.toString().takeIf { it.isNotEmpty() }
                dialog.dismiss()
                viewModel.deleteAccount(
                    currentPassword = pwd,
                    onSuccess = {
                        // Auth state listener handles redirect; show honest Spark-plan summary if still attached.
                        if (isAdded) {
                            SafarGoUi.showGlassDialog(
                                ctx,
                                "Account Sign-In Removed",
                                "Your Firebase Auth account was deleted, local device data was cleared, and editable Firestore profile fields were redacted. Base server-side account record deletion requires Blaze Cloud Functions or admin cleanup."
                            )
                        }
                    },
                    onError = { err ->
                        if (isAdded) {
                            SafarGoUi.showGlassDialog(ctx, "Account Deletion Failed", err)
                        }
                    }
                )
            }
        }
        dialog.show()
    }
}
