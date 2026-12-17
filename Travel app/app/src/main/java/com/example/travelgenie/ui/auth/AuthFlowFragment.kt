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

    private var draftName = "Aarav Mehta"
    private var draftEmail = "aarav@safargo.demo"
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
            if (step == Step.LOGIN || step == Step.REGISTER || step == Step.FORGOT_PASSWORD) {
                renderStep()
            }
        }
        viewModel.authError.observe(viewLifecycleOwner) {
            if (step == Step.LOGIN || step == Step.REGISTER || step == Step.FORGOT_PASSWORD) {
                renderStep()
            }
        }
        viewModel.authStatusMessage.observe(viewLifecycleOwner) {
            if (step == Step.FORGOT_PASSWORD || step == Step.VERIFY_EMAIL) {
                renderStep()
            }
        }

        Handler(Looper.getMainLooper()).postDelayed({
            if (isAdded && step == Step.SPLASH) {
                step = Step.WELCOME
                renderStep()
            }
        }, 700L)

        return rootScroll
    }

    private fun goTo(next: Step) {
        viewModel.clearAuthMessages()
        step = next
        renderStep()
    }

    private fun renderStep() {
        val ctx = requireContext()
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
                })
                card.addView(TextView(ctx).apply {
                    text = "Your journey. Your way."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    gravity = Gravity.CENTER
                    setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 16))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Continue") { goTo(Step.WELCOME) })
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
                    text = "Your journey. Your way.\nPlan trips, coordinate group travel, split expenses, and explore curated destinations."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Get Started") { goTo(Step.ONBOARDING_1) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                        bottomMargin = SafarGoUi.dp(ctx, 10)
                    }
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Sign In") { goTo(Step.LOGIN) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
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
                    text = "Save destinations, build day-wise itineraries, and keep sample bookings organized in one calm Liquid Glass workspace."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Next") { goTo(Step.ONBOARDING_2) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                        bottomMargin = SafarGoUi.dp(ctx, 8)
                    }
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Skip to Login") { goTo(Step.LOGIN) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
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
                    text = "Split shared trip costs cleanly, preview AI-assisted plans, and manage emergency contacts in one place."
                    textSize = 14f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 20))
                })
                card.addView(SafarGoUi.neoTactileButton(ctx, "Continue to Sign In") { goTo(Step.LOGIN) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                        bottomMargin = SafarGoUi.dp(ctx, 8)
                    }
                })
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Back") { goTo(Step.ONBOARDING_1) }.apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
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

    private fun labeledInput(label: String, hint: String, initial: String = "", isPassword: Boolean = false): Pair<LinearLayout, EditText> {
        val ctx = requireContext()
        val wrap = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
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
            setText(initial)
            setBackgroundResource(R.drawable.bg_glass_search)
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setHintTextColor(ContextCompat.getColor(ctx, R.color.text_muted))
            textSize = 14f
            val p = SafarGoUi.dp(ctx, 12)
            setPadding(p, p, p, p)
            if (isPassword) {
                inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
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

        val (emailBox, etEmail) = labeledInput("Email", "you@example.com", draftEmail)
        val (passBox, etPass) = labeledInput("Password", "Enter at least 6 characters", "", isPassword = true)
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
                if (!em.contains("@")) {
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
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 10)
                }
            })
        }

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
        content.addView(card)
    }

    private fun renderRegister() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(SafarGoUi.prototypeNoticeBanner(ctx, "Create your SafarGo account with Firebase Authentication."))
        card.addView(TextView(ctx).apply {
            text = "Create SafarGo Profile"
            textSize = 21f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })

        val (nameBox, etName) = labeledInput("Full Name", "e.g., Aarav Mehta", draftName)
        val (emailBox, etEmail) = labeledInput("Email", "you@example.com", draftEmail)
        val (passBox, etPass) = labeledInput("Password", "At least 6 characters", "", isPassword = true)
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
        card.addView(tvError)
        if (isLoading) {
            card.addView(SafarGoUi.loadingIndicator(ctx, "Creating account..."))
        } else {
            card.addView(SafarGoUi.neoTactileButton(ctx, "Create Account") {
                val n = etName.text.toString().trim()
                val em = etEmail.text.toString().trim()
                val pw = etPass.text.toString()
                if (n.length < 2) {
                    tvError.text = "Please enter your full name."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (!em.contains("@")) {
                    tvError.text = "Please enter a valid email."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                if (pw.length < 6) {
                    tvError.text = "Password must be at least 6 characters."
                    tvError.visibility = View.VISIBLE
                    return@neoTactileButton
                }
                draftName = n
                draftEmail = em
                viewModel.registerWithFirebase(n, em, pw) {
                    viewModel.sendEmailVerification()
                }
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 8)
                }
            })
        }
        card.addView(SafarGoUi.liquidGlassButton(ctx, "Back to Sign In") { goTo(Step.LOGIN) }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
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
        val (emailBox, etEmail) = labeledInput("Email", "you@example.com", draftEmail)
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
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                    visibility = View.VISIBLE
                }
                else -> {
                    setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                    visibility = View.GONE
                }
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
                if (!em.contains("@")) {
                    tvStatus.text = "Enter a valid email address first."
                    tvStatus.setTextColor(ContextCompat.getColor(ctx, R.color.danger_red))
                    tvStatus.visibility = View.VISIBLE
                } else {
                    draftEmail = em
                    viewModel.sendPasswordReset(em)
                }
            }.apply {
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 8)
                }
            })
        }
        card.addView(SafarGoUi.liquidGlassButton(ctx, "Back to Sign In") { goTo(Step.LOGIN) }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        })
        content.addView(card)
    }

    private fun renderVerifyEmail() {
        val ctx = requireContext()
        val card = SafarGoUi.liquidGlassCard(ctx, 22)
        card.addView(TextView(ctx).apply {
            text = "Email Verification (Simulated)"
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        card.addView(TextView(ctx).apply {
            text = "In Phase 1, verification is simulated locally for $draftEmail. Proceed to set up your travel preferences."
            textSize = 13f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
            setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 16))
        })
        card.addView(SafarGoUi.neoTactileButton(ctx, "Continue to Profile Setup") { goTo(Step.PROFILE_SETUP) }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        })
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
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 12))
        })
        val (cityBox, etCity) = labeledInput("Home City", "e.g., Mumbai, India", "Mumbai, India")
        val (styleBox, etStyle) = labeledInput("Travel Style", "e.g., Culture & Scenic Rail", "Culture & Scenic Rail")
        card.addView(cityBox)
        card.addView(styleBox)
        card.addView(SafarGoUi.neoTactileButton(ctx, "Finish & Enter SafarGo") {
            viewModel.updateProfile(
                name = draftName,
                homeCity = etCity.text.toString(),
                travelStyle = etStyle.text.toString(),
                language = "English"
            )
            viewModel.completePrototypeLogin(draftName, draftEmail)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        })
        content.addView(card)
    }
}
