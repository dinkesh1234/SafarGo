package com.example.travelgenie.ui.auth

import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.Gravity
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.data.repository.FirebaseAuthRepository
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import com.example.travelgenie.util.AnimationUtils

class AuthFlowFragment : Fragment() {

    private enum class Step {
        SPLASH,
        WELCOME,
        ONBOARDING_1,
        ONBOARDING_2,
        LOGIN,
        REGISTER,
        FORGOT_PASSWORD,
        VERIFY_EMAIL,
        PROFILE_SETUP
    }

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private var step: Step = Step.SPLASH
    private lateinit var rootScroll: ScrollView
    private lateinit var content: LinearLayout

    private var draftName = ""
    private var draftEmail = ""
    private var draftHomeCity = "Mumbai, India"
    private var draftPhone = ""
    private var draftTravelStyle = "Culture & Scenic Rail"
    private var draftLanguage = "English"
    private var draftCurrency = "INR"
    private var isLoading = false

    override fun onCreateView(
        inflater: LayoutInflater,
        container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        val ctx = requireContext()
        rootScroll = ScrollView(ctx).apply {
            isFillViewport = true
        }
        content = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_VERTICAL
            val p = SafarGoUi.dp(ctx, 20)
            setPadding(p, p, p, p)
        }
        rootScroll.addView(content)
        renderStep()

        viewModel.authLoading.observe(viewLifecycleOwner) { loading ->
            isLoading = loading == true
            if (step == Step.LOGIN || step == Step.REGISTER || step == Step.FORGOT_PASSWORD || step == Step.VERIFY_EMAIL) {
                renderStep()
            }
        }
        viewModel.authError.observe(viewLifecycleOwner) {
            if (step == Step.LOGIN || step == Step.REGISTER || step == Step.FORGOT_PASSWORD || step == Step.VERIFY_EMAIL) {
                renderStep()
            }
        }
        viewModel.authStatusMessage.observe(viewLifecycleOwner) {
            if (step == Step.FORGOT_PASSWORD || step == Step.VERIFY_EMAIL) {
                renderStep()
            }
        }
        viewModel.isEmailVerified.observe(viewLifecycleOwner) {
            if (step == Step.VERIFY_EMAIL) {
                renderStep()
            }
        }

        Handler(Looper.getMainLooper()).postDelayed({
            if (!isAdded || step != Step.SPLASH) return@postDelayed
            advanceFromSplash()
        }, 650L)

        return rootScroll
    }

    private fun advanceFromSplash() {
        val authed = viewModel.isAuthenticated.value == true
        val pendingFlow = viewModel.authFlowPending.value == true
        if (authed && !pendingFlow) {
            viewModel.completeAuthFlow()
            return
        }
        if (viewModel.onboardingCompleted.value == true) {
            goTo(Step.LOGIN)
        } else {
            goTo(Step.WELCOME)
        }
    }

    private fun goTo(next: Step) {
        viewModel.clearAuthMessages()
        step = next
        renderStep()
    }

    private fun renderStep() {
        val ctx = context ?: return
        content.removeAllViews()

        when (step) {
            Step.SPLASH -> {
                val card = SafarGoUi.liquidGlassCard(ctx, 28).apply { gravity = Gravity.CENTER }
                card.addView(TextView(ctx).apply {
                    text = "SafarGo"
                    textSize = 32f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                    gravity = Gravity.CENTER
                    contentDescription = "SafarGo Brand"
                })
                card.addView(TextView(ctx).apply {
                    text = "Your journey. Your way."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    gravity = Gravity.CENTER
                    setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 16))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Continue") { advanceFromSplash() })
                content.addView(card)
            }

            Step.WELCOME -> {
                val card = SafarGoUi.liquidGlassCard(ctx, 24)
                card.addView(TextView(ctx).apply {
                    text = "Welcome to SafarGo"
                    textSize = 26f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                })
                card.addView(TextView(ctx).apply {
                    text = "Your journey. Your way.\nPlan trips, coordinate group travel, split expenses, and explore curated destinations across India."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Get Started") { goTo(Step.ONBOARDING_1) }.apply {
                    layoutParams = matchWidthWithBottomMargin(ctx, 10)
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Sign In") {
                    viewModel.markOnboardingCompleted()
                    goTo(Step.LOGIN)
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT
                    )
                })
                content.addView(card)
                AnimationUtils.slideInUp(card)
            }

            Step.ONBOARDING_1 -> {
                val card = SafarGoUi.liquidGlassCard(ctx, 24)
                card.addView(TextView(ctx).apply {
                    text = "01 • Curated Itineraries & Explore"
                    textSize = 12f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                })
                card.addView(TextView(ctx).apply {
                    text = "Discover & Organize Every Journey"
                    textSize = 22f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                    setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 8))
                })
                card.addView(TextView(ctx).apply {
                    text = "Save destinations, build day-wise itineraries, and keep bookings organized in one calm Liquid Glass workspace."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Next") { goTo(Step.ONBOARDING_2) }.apply {
                    layoutParams = matchWidthWithBottomMargin(ctx, 8)
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Skip to Login") {
                    viewModel.markOnboardingCompleted()
                    goTo(Step.LOGIN)
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT
                    )
                })
                content.addView(card)
                AnimationUtils.slideInUp(card)
            }

            Step.ONBOARDING_2 -> {
                val card = SafarGoUi.liquidGlassCard(ctx, 24)
                card.addView(TextView(ctx).apply {
                    text = "02 • Group Travel, Budgets & Safety"
                    textSize = 12f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                })
                card.addView(TextView(ctx).apply {
                    text = "Travel Together With Clarity"
                    textSize = 22f
                    typeface = Typeface.DEFAULT_BOLD
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                    setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 8))
                })
                card.addView(TextView(ctx).apply {
                    text = "Split shared trip costs cleanly, manage your profile & privacy settings, and keep emergency contacts accessible."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Continue to Sign In") {
                    viewModel.markOnboardingCompleted()
                    goTo(Step.LOGIN)
                }.apply {
                    layoutParams = matchWidthWithBottomMargin(ctx, 8)
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Back") { goTo(Step.ONBOARDING_1) }.apply {
                    layoutParams = LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT
                    )
                })
                content.addView(card)
                AnimationUtils.slideInUp(card)
            }

            Step.LOGIN -> renderLogin()
            Step.REGISTER -> renderRegister()
            Step.FORGOT_PASSWORD -> renderForgotPassword()
            Step.VERIFY_EMAIL -> renderVerifyEmail()
            Step.PROFILE_SETUP -> renderProfileSetup()
        }
    }

    private fun matchWidthWithBottomMargin(ctx: android.content.Context, dpMargin: Int): LinearLayout.LayoutParams =
        LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = SafarGoUi.dp(ctx, dpMargin) }

    private fun labeledInput(
        label: String,
        hint: String,
        initial: String = "",
        inputTypeFlags: Int = InputType.TYPE_CLASS_TEXT,
        isPassword: Boolean = false
    ): Pair<LinearLayout, EditText> {
        val ctx = requireContext()
        val wrap = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = matchWidthWithBottomMargin(ctx, 12)
        }
        wrap.addView(TextView(ctx).apply {
            text = label
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 6))
        })
        val et = EditText(ctx).apply {
            this.hint = hint
            contentDescription = label
            setText(initial)
            setBackgroundResource(R.drawable.bg_glass_search)
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setHintTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            textSize = 14f
            val p = SafarGoUi.dp(ctx, 12)
            setPadding(p, p, p, p)
            inputType = if (isPassword) {
                InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            } else {
                inputTypeFlags
            }
        }
        wrap.addView(et)
        return wrap to et
    }

    private fun renderLogin() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(SafarGoUi.prototypeNoticeBanner(ctx, "Sign in with your SafarGo Firebase account."))
        card.addView(TextView(ctx).apply {
            text = "Sign In to SafarGo"
            textSize = 22f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 14))
        })

        val (emailBox, etEmail) = labeledInput(
            "Email",
            "you@example.com",
            draftEmail,
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS
        )
        val (passBox, etPass) = labeledInput("Password", "Enter your password", "", isPassword = true)
        var passwordVisible = false
        val togglePass = TextView(ctx).apply {
            text = "Show Password"
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            setOnClickListener {
                passwordVisible = !passwordVisible
                etPass.inputType = if (passwordVisible) {
                    InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
                } else {
                    InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
                }
                etPass.setSelection(etPass.text.length)
                text = if (passwordVisible) "Hide Password" else "Show Password"
            }
        }

        val currentError = viewModel.authError.value
        val tvError = TextView(ctx).apply {
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
            if (!currentError.isNullOrBlank()) {
                text = currentError
                visibility = View.VISIBLE
            } else {
                visibility = View.GONE
            }
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        }

        card.addView(emailBox)
        card.addView(passBox)
        card.addView(togglePass)
        card.addView(tvError)

        if (isLoading) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Signing in..."))
        } else {
            card.addView(SafarGoUi.neoTactileButton(ctx, "Sign In") {
                val em = etEmail.text.toString().trim()
                val pw = etPass.text.toString()
                if (!FirebaseAuthRepository.isValidEmail(em)) {
                    tvError.text = "Please enter a valid email address."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (pw.length < 6) {
                    tvError.text = "Password must be at least 6 characters."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                draftEmail = em
                viewModel.signInWithFirebase(em, pw)
            }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 10) })
        }

        card.addView(SafarGoUi.liquidGlassButton(ctx, "Continue with Google") {
            SafarGoUi.showGlassDialog(
                ctx,
                "Google Sign-In Setup Required",
                "Google Sign-In requires registering this Android app's SHA-1 signing fingerprint in Firebase Console (project: safargo-e3610), enabling the Google sign-in provider, and updating google-services.json.\n\nPlease use Email & Password sign-in for now."
            )
        }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 10) })

        val linksRow = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        linksRow.addView(SafarGoUi.liquidGlassButton(ctx, "Create Account") { goTo(Step.REGISTER) }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = SafarGoUi.dp(ctx, 6)
            }
        })
        linksRow.addView(SafarGoUi.liquidGlassButton(ctx, "Forgot Password") { goTo(Step.FORGOT_PASSWORD) }.apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginStart = SafarGoUi.dp(ctx, 6)
            }
        })
        card.addView(linksRow)

        card.addView(TextView(ctx).apply {
            text = "View Intro Again"
            textSize = 12f
            gravity = Gravity.CENTER
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 14), 0, 0)
            setOnClickListener { goTo(Step.WELCOME) }
        })
        content.addView(card)
    }

    private fun renderRegister() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(SafarGoUi.prototypeNoticeBanner(ctx, "Create your SafarGo account with Firebase Authentication."))
        card.addView(TextView(ctx).apply {
            text = "Create SafarGo Account"
            textSize = 21f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })

        val (nameBox, etName) = labeledInput("Full Name", "Your full name", draftName)
        val (emailBox, etEmail) = labeledInput(
            "Email",
            "you@example.com",
            draftEmail,
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS
        )
        val (passBox, etPass) = labeledInput("Password", "At least 6 characters", "", isPassword = true)
        val (confirmBox, etConfirm) = labeledInput("Confirm Password", "Re-enter password", "", isPassword = true)

        var passwordsVisible = false
        val togglePass = TextView(ctx).apply {
            text = "Show Passwords"
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            setOnClickListener {
                passwordsVisible = !passwordsVisible
                val mode = if (passwordsVisible) {
                    InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
                } else {
                    InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
                }
                etPass.inputType = mode
                etConfirm.inputType = mode
                etPass.setSelection(etPass.text.length)
                etConfirm.setSelection(etConfirm.text.length)
                text = if (passwordsVisible) "Hide Passwords" else "Show Passwords"
            }
        }

        val currentError = viewModel.authError.value
        val tvError = TextView(ctx).apply {
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
            if (!currentError.isNullOrBlank()) {
                text = currentError
                visibility = View.VISIBLE
            } else {
                visibility = View.GONE
            }
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        }

        card.addView(nameBox)
        card.addView(emailBox)
        card.addView(passBox)
        card.addView(confirmBox)
        card.addView(togglePass)
        card.addView(tvError)

        if (isLoading) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Creating account..."))
        } else {
            card.addView(SafarGoUi.neoTactileButton(ctx, "Create Account") {
                val n = etName.text.toString().trim()
                val em = etEmail.text.toString().trim()
                val pw = etPass.text.toString()
                val cpw = etConfirm.text.toString()
                if (n.length < 2 || n.length > 100) {
                    tvError.text = "Please enter your full name (2–100 characters)."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (!FirebaseAuthRepository.isValidEmail(em)) {
                    tvError.text = "Please enter a valid email address."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (pw.length < 6) {
                    tvError.text = "Password must be at least 6 characters."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (pw != cpw) {
                    tvError.text = "Passwords do not match."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                draftName = n
                draftEmail = em
                viewModel.registerWithFirebase(n, em, pw) {
                    viewModel.sendEmailVerification()
                    if (isAdded) {
                        step = Step.VERIFY_EMAIL
                        renderStep()
                    }
                }
            }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) })
        }

        if (currentError?.contains("already exists", ignoreCase = true) == true) {
            card.addView(SafarGoUi.liquidGlassButton(ctx, "Already Registered? Sign In") {
                goTo(Step.LOGIN)
            }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) })
        }

        card.addView(SafarGoUi.liquidGlassButton(ctx, "Back to Sign In") { goTo(Step.LOGIN) }.apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        })
        content.addView(card)
    }

    private fun renderForgotPassword() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(TextView(ctx).apply {
            text = "Reset Password"
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })
        card.addView(TextView(ctx).apply {
            text = "Enter your registered email and we will send a Firebase password reset link."
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })
        val (emailBox, etEmail) = labeledInput(
            "Email",
            "you@example.com",
            draftEmail,
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS
        )
        val statusErr = viewModel.authError.value
        val statusOk = viewModel.authStatusMessage.value
        val tvStatus = TextView(ctx).apply {
            textSize = 12f
            when {
                !statusErr.isNullOrBlank() -> {
                    text = statusErr
                    setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                    visibility = View.VISIBLE
                }
                !statusOk.isNullOrBlank() -> {
                    text = statusOk
                    setTextColor(ContextCompat.getColor(ctx, R.color.success_green))
                    visibility = View.VISIBLE
                }
                else -> visibility = View.GONE
            }
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        }
        card.addView(emailBox)
        card.addView(tvStatus)
        if (isLoading) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Sending reset link..."))
        } else {
            card.addView(SafarGoUi.neoTactileButton(ctx, "Send Reset Link") {
                val em = etEmail.text.toString().trim()
                if (!FirebaseAuthRepository.isValidEmail(em)) {
                    tvStatus.text = "Enter a valid email address first."
                    tvStatus.setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                    tvStatus.visibility = View.VISIBLE
                } else {
                    draftEmail = em
                    viewModel.sendPasswordReset(em)
                }
            }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) })
        }
        card.addView(SafarGoUi.liquidGlassButton(ctx, "Back to Sign In") { goTo(Step.LOGIN) }.apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        })
        content.addView(card)
    }

    private fun renderVerifyEmail() {
        val ctx = requireContext()
        val email = viewModel.profile.value?.email?.ifBlank { draftEmail } ?: draftEmail
        val verified = viewModel.isEmailVerified.value == true
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(TextView(ctx).apply {
            text = if (verified) "Email Verified" else "Verify Your Email"
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(
                ContextCompat.getColor(
                    ctx,
                    if (verified) R.color.success_green else R.color.text_primary
                )
            )
        })
        card.addView(TextView(ctx).apply {
            text = if (verified) {
                "Your email ($email) is verified. Continue to finish setting up your traveler profile."
            } else {
                "We sent a Firebase verification link to $email. Open the link in your inbox, then tap Refresh Status below."
            }
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 12))
        })

        val statusErr = viewModel.authError.value
        val statusOk = viewModel.authStatusMessage.value
        if (!statusErr.isNullOrBlank()) {
            card.addView(TextView(ctx).apply {
                text = statusErr
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            })
        } else if (!statusOk.isNullOrBlank()) {
            card.addView(TextView(ctx).apply {
                text = statusOk
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            })
        }

        if (isLoading) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Checking verification status..."))
        } else {
            if (!verified) {
                card.addView(SafarGoUi.neoTactileButton(ctx, "I've Verified — Refresh Status") {
                    viewModel.refreshEmailVerification()
                }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Resend Verification Email") {
                    viewModel.sendEmailVerification()
                }.apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) })
            }
            card.addView(
                (if (verified) {
                    SafarGoUi.neoTactileButton(ctx, "Continue to Profile Setup") { goTo(Step.PROFILE_SETUP) }
                } else {
                    SafarGoUi.liquidGlassButton(ctx, "Continue for Now (Verify Later)") { goTo(Step.PROFILE_SETUP) }
                }).apply { layoutParams = matchWidthWithBottomMargin(ctx, 8) }
            )
            card.addView(SafarGoUi.liquidGlassButton(ctx, "Sign Out") {
                viewModel.signOut()
                goTo(Step.LOGIN)
            }.apply {
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT
                )
            })
        }
        content.addView(card)
    }

    private fun renderProfileSetup() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(TextView(ctx).apply {
            text = "Traveler Profile Setup"
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 6))
        })
        card.addView(TextView(ctx).apply {
            text = "Personalize your SafarGo experience. You can update these anytime in Profile & Settings."
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })
        val (cityBox, etCity) = labeledInput("Home City", "e.g., Pune, India", draftHomeCity)
        val (phoneBox, etPhone) = labeledInput(
            "Phone Number (Optional)",
            "e.g., +919876543210",
            draftPhone,
            InputType.TYPE_CLASS_PHONE
        )
        val (styleBox, etStyle) = labeledInput("Travel Style", "e.g., Culture & Scenic Rail", draftTravelStyle)
        val (langBox, etLang) = labeledInput("Preferred Language", "e.g., English, Hindi, Marathi", draftLanguage)
        val (currBox, etCurr) = labeledInput("Preferred Currency", "e.g., INR, USD", draftCurrency)
        val tvError = TextView(ctx).apply {
            textSize = 12f
            setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
            visibility = View.GONE
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        }
        card.addView(cityBox)
        card.addView(phoneBox)
        card.addView(styleBox)
        card.addView(langBox)
        card.addView(currBox)
        card.addView(tvError)
        card.addView(SafarGoUi.neoTactileButton(ctx, "Finish & Enter SafarGo") {
            val phone = etPhone.text.toString().trim()
            if (!FirebaseAuthRepository.isValidPhone(phone)) {
                tvError.text = "Use international format like +919876543210 (7–15 digits) or leave blank."
                tvError.visibility = View.VISIBLE
                return@neoTactileButton
            }
            draftHomeCity = etCity.text.toString().trim()
            draftPhone = phone
            draftTravelStyle = etStyle.text.toString().trim()
            draftLanguage = etLang.text.toString().trim().ifEmpty { "English" }
            draftCurrency = etCurr.text.toString().trim().ifEmpty { "INR" }
            val currentName = viewModel.profile.value?.name?.ifBlank { draftName } ?: draftName
            viewModel.updateProfileDetails(
                name = currentName.ifBlank { "SafarGo Traveler" },
                phoneNumber = draftPhone,
                homeCity = draftHomeCity.ifBlank { "Mumbai, India" },
                travelStyle = draftTravelStyle.ifBlank { "Culture & Scenic Rail" },
                language = draftLanguage,
                preferredCurrency = draftCurrency,
                bio = viewModel.profile.value?.bio.orEmpty()
            )
            viewModel.completeAuthFlow()
        }.apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        })
        content.addView(card)
    }
}
