package com.example.travelgenie.ui.profile

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.repository.FirebaseAuthRepository
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import java.io.File
import java.io.FileOutputStream

class ProfileFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout

    private val pickPhotoLauncher = registerForActivityResult(
        ActivityResultContracts.PickVisualMedia()
    ) { uri: Uri? ->
        if (uri != null) {
            savePickedAvatarLocally(uri)
        }
    }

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
        viewModel.profileSyncFailed.observe(viewLifecycleOwner) { render() }
        viewModel.currentUserUid.observe(viewLifecycleOwner) { render() }
        viewModel.isEmailVerified.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val profile = viewModel.profile.value ?: return
        val isVerified = viewModel.isEmailVerified.value == true || profile.emailVerified
        val effectiveProfile = profile.copy(emailVerified = isVerified)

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
        val avatarView = buildAvatarView(ctx, effectiveProfile.name, effectiveProfile.photoLocalPath, 64)
        avatarView.contentDescription = "Change profile photo"
        avatarView.setOnClickListener { openPhotoOptionsDialog(effectiveProfile.photoLocalPath != null) }
        top.addView(avatarView)

        val info = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(SafarGoUi.dp(ctx, 14), 0, 0, 0)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        info.addView(TextView(ctx).apply {
            text = effectiveProfile.name
            textSize = 18f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        info.addView(TextView(ctx).apply {
            text = effectiveProfile.email
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        })
        info.addView(TextView(ctx).apply {
            text = if (isVerified) "Email verified • Firebase Connected" else "Email unverified"
            textSize = 11f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(
                ContextCompat.getColor(
                    ctx,
                    if (isVerified) R.color.success_green else R.color.warning_amber
                )
            )
            setPadding(0, SafarGoUi.dp(ctx, 2), 0, 0)
        })
        top.addView(info)
        card.addView(top)

        if (effectiveProfile.bio.isNotBlank()) {
            card.addView(TextView(ctx).apply {
                text = effectiveProfile.bio
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 10), 0, 0)
            })
        }

        // Photo action hint
        card.addView(TextView(ctx).apply {
            text = if (effectiveProfile.photoLocalPath != null) {
                "Tap avatar to change/remove photo (stored locally on device; Firebase Storage requires Blaze plan)."
            } else {
                "Tap avatar to add a local profile photo (zero storage permissions required)."
            }
            textSize = 11f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
        })

        // Sync Status & Retry
        val syncMsg = viewModel.profileSyncMessage.value
        val isSyncing = viewModel.isSyncingProfile.value == true
        val syncFailed = viewModel.profileSyncFailed.value == true
        val uid = viewModel.currentUserUid.value
        if (isSyncing) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Syncing profile with SafarGo cloud..."))
        } else if (!syncMsg.isNullOrBlank()) {
            val syncRow = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, SafarGoUi.dp(ctx, 8), 0, 0)
            }
            syncRow.addView(TextView(ctx).apply {
                text = syncMsg
                textSize = 11f
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (syncFailed) R.color.danger_red else R.color.text_secondary
                    )
                )
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            if (syncFailed && !uid.isNullOrBlank()) {
                syncRow.addView(SafarGoUi.liquidGlassButton(ctx, "Retry") {
                    viewModel.retryProfileSync()
                })
            }
            card.addView(syncRow)
        }

        val btnRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { topMargin = SafarGoUi.dp(ctx, 14) }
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

        // Email Verification Banner if unverified
        if (!uid.isNullOrBlank() && !isVerified) {
            val verifyCard = SafarGoUi.liquidGlassCard(ctx, 14)
            verifyCard.addView(TextView(ctx).apply {
                text = "Verify Your Email Address"
                textSize = 14f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.warning_amber))
            })
            verifyCard.addView(TextView(ctx).apply {
                text = "Verifying your email improves account security and recovery."
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 8))
            })
            val vRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            vRow.addView(SafarGoUi.liquidGlassButton(ctx, "Resend Link") {
                viewModel.sendEmailVerification()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 6)
                }
            })
            vRow.addView(SafarGoUi.liquidGlassButton(ctx, "Refresh Status") {
                viewModel.refreshEmailVerification()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginStart = SafarGoUi.dp(ctx, 6)
                }
            })
            verifyCard.addView(vRow)
            body.addView(verifyCard)
        }

        // Profile Completion Card
        val pct = effectiveProfile.completionPercent()
        val missing = effectiveProfile.missingCompletionFields()
        val compCard = SafarGoUi.liquidGlassCard(ctx, 16)
        compCard.addView(TextView(ctx).apply {
            text = "Profile Completion: $pct%"
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        compCard.addView(ProgressBar(ctx, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            progress = pct
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                SafarGoUi.dp(ctx, 10)
            ).apply { topMargin = SafarGoUi.dp(ctx, 8) }
        })
        compCard.addView(TextView(ctx).apply {
            text = if (missing.isEmpty()) {
                "All profile fields are complete."
            } else {
                "Missing: ${missing.joinToString(", ")}"
            }
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 6), 0, 0)
        })
        body.addView(compCard)

        // Personal Info & Travel Preferences Card
        val detailsCard = SafarGoUi.liquidGlassCard(ctx, 16)
        detailsCard.addView(TextView(ctx).apply {
            text = "Personal Details & Travel Preferences"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })
        val detailRows = listOf(
            "Home City" to effectiveProfile.homeCity,
            "Phone" to effectiveProfile.phoneNumber.ifBlank { "Not added" },
            "Travel Style" to effectiveProfile.travelStyle,
            "Language" to effectiveProfile.language,
            "Currency" to effectiveProfile.preferredCurrency
        )
        detailRows.forEach { (label, value) ->
            val r = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 4))
            }
            r.addView(TextView(ctx).apply {
                text = label
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            r.addView(TextView(ctx).apply {
                text = value
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            detailsCard.addView(r)
        }
        body.addView(detailsCard)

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

    private fun buildAvatarView(
        ctx: android.content.Context,
        name: String,
        photoPath: String?,
        sizeDp: Int
    ): View {
        val file = photoPath?.let { File(it) }
        if (file != null && file.isFile) {
            val bitmap = BitmapFactory.decodeFile(file.absolutePath)
            if (bitmap != null) {
                return ImageView(ctx).apply {
                    setImageBitmap(bitmap)
                    scaleType = ImageView.ScaleType.CENTER_CROP
                    setBackgroundResource(R.drawable.bg_avatar_circle)
                    clipToOutline = true
                    layoutParams = LinearLayout.LayoutParams(SafarGoUi.dp(ctx, sizeDp), SafarGoUi.dp(ctx, sizeDp))
                }
            }
        }
        return SafarGoUi.profileAvatar(ctx, name, sizeDp)
    }

    private fun openPhotoOptionsDialog(hasPhoto: Boolean) {
        val ctx = requireContext()
        val options = if (hasPhoto) {
            arrayOf("Choose New Photo", "Remove Photo")
        } else {
            arrayOf("Choose Photo from Device")
        }
        AlertDialog.Builder(ctx)
            .setTitle("Profile Photo")
            .setItems(options) { _, which ->
                if (which == 0) {
                    pickPhotoLauncher.launch(
                        PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)
                    )
                } else {
                    viewModel.updateProfilePhoto(null)
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun savePickedAvatarLocally(uri: Uri) {
        val ctx = context ?: return
        val uid = viewModel.currentUserUid.value ?: "local"
        runCatching {
            val input = ctx.contentResolver.openInputStream(uri) ?: return
            val original = input.use { BitmapFactory.decodeStream(it) } ?: return
            val scaled = Bitmap.createScaledBitmap(original, 256, 256, true)
            val dir = File(ctx.filesDir, "profile_avatars").apply { mkdirs() }
            val outFile = File(dir, "$uid.jpg")
            FileOutputStream(outFile).use { fos ->
                scaled.compress(Bitmap.CompressFormat.JPEG, 85, fos)
            }
            if (scaled !== original) scaled.recycle()
            original.recycle()
            viewModel.updateProfilePhoto(outFile.absolutePath)
        }.onFailure {
            SafarGoUi.showGlassDialog(
                ctx,
                "Photo Update Failed",
                "Could not read the selected image. Please try another photo."
            )
        }
    }

    private fun openEditProfileDialog() {
        val ctx = requireContext()
        val p = viewModel.profile.value ?: return
        val scroll = ScrollView(ctx)
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val pad = SafarGoUi.dp(ctx, 16)
            setPadding(pad, pad, pad, pad)
        }
        val etName = EditText(ctx).apply { hint = "Full Name (2–100 chars)"; setText(p.name) }
        val etPhone = EditText(ctx).apply {
            hint = "Phone (e.g., +919876543210)"
            inputType = InputType.TYPE_CLASS_PHONE
            setText(p.phoneNumber)
        }
        val etCity = EditText(ctx).apply { hint = "Home City"; setText(p.homeCity) }
        val etStyle = EditText(ctx).apply { hint = "Travel Style"; setText(p.travelStyle) }
        val etLang = EditText(ctx).apply { hint = "Language"; setText(p.language) }
        val etCurr = EditText(ctx).apply { hint = "Currency (INR / USD / EUR)"; setText(p.preferredCurrency) }
        val etBio = EditText(ctx).apply {
            hint = "Short Bio (max 300 chars)"
            setText(p.bio)
        }
        listOf(etName, etPhone, etCity, etStyle, etLang, etCurr, etBio).forEach { form.addView(it) }
        scroll.addView(form)

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Edit Profile")
            .setView(scroll)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val nm = etName.text.toString().trim()
                val ph = etPhone.text.toString().trim()
                if (nm.length < 2 || nm.length > 100) {
                    etName.error = "Name must be 2–100 characters"
                    return@setOnClickListener
                }
                if (!FirebaseAuthRepository.isValidPhone(ph)) {
                    etPhone.error = "Use +919876543210 format (7–15 digits) or leave blank"
                    return@setOnClickListener
                }
                viewModel.updateProfileDetails(
                    name = nm,
                    phoneNumber = ph,
                    homeCity = etCity.text.toString(),
                    travelStyle = etStyle.text.toString(),
                    language = etLang.text.toString(),
                    preferredCurrency = etCurr.text.toString(),
                    bio = etBio.text.toString()
                )
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
