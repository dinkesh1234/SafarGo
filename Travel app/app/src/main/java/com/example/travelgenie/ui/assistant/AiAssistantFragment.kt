package com.example.travelgenie.ui.assistant

import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class AiAssistantFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var isTyping = false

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
        viewModel.aiMessages.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun sendSimulated(prompt: String, dest: String = "Kyoto", days: Int = 3) {
        if (prompt.trim().isEmpty()) return
        isTyping = true
        render()
        Handler(Looper.getMainLooper()).postDelayed({
            isTyping = false
            if (isAdded) {
                viewModel.sendAiPrompt(prompt, dest, days)
            }
        }, 450L)
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "AI Travel Assistant",
                "Simulated Prototype Responses • No external AI API",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Simulated Prototype: itinerary suggestions below are generated from local sample templates, not a live AI model."
            )
        )

        // Quick Trip Preference Generator
        val prefCard = SafarGoUi.liquidGlassCard(ctx, 14)
        prefCard.addView(TextView(ctx).apply {
            text = "Quick Sample Itinerary Builder"
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
        })
        val etDest = EditText(ctx).apply {
            hint = "Destination (e.g., Kyoto, Santorini, Udaipur)"
            setText("Kyoto")
            setBackgroundResource(R.drawable.bg_glass_search)
            val p = SafarGoUi.dp(ctx, 10)
            setPadding(p, p, p, p)
        }
        prefCard.addView(etDest)
        prefCard.addView(SafarGoUi.neoTactileButton(ctx, "Generate Sample 3-Day Plan") {
            val d = etDest.text.toString().trim().ifEmpty { "Kyoto" }
            sendSimulated("Generate a 3-day sample itinerary for $d", d, 3)
        }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = SafarGoUi.dp(ctx, 10)
            }
        })
        body.addView(prefCard)

        // Suggested Prompts
        val promptScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val promptRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            "Replan for rainy day" to "Santorini",
            "Budget food spots" to "Kyoto",
            "Weekend heritage walk" to "Udaipur"
        ).forEach { (label, dest) ->
            promptRow.addView(SafarGoUi.glassChip(ctx, label, false) {
                sendSimulated(label, dest, 2)
            })
        }
        promptScroll.addView(promptRow)
        body.addView(promptScroll)

        // Chat Bubbles
        viewModel.aiMessages.value.orEmpty().forEach { msg ->
            val bubble = SafarGoUi.liquidGlassCard(ctx, 14)
            bubble.addView(TextView(ctx).apply {
                text = if (msg.isUser) "You" else "SafarGo Assistant (Simulated)"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (msg.isUser) R.color.primary_action else R.color.violet_accent
                    )
                )
            })
            bubble.addView(TextView(ctx).apply {
                text = msg.text
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 4), 0, 0)
            })
            msg.itineraryPreview.forEach { dayLine ->
                bubble.addView(TextView(ctx).apply {
                    text = "• $dayLine"
                    textSize = 12f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, SafarGoUi.dp(ctx, 4), 0, 0)
                })
            }
            body.addView(bubble)
        }

        if (isTyping) {
            body.addView(SafarGoUi.loadingIndicator(ctx, "Preparing simulated itinerary..."))
        }

        // Composer
        val composer = SafarGoUi.liquidGlassCard(ctx, 12)
        val etPrompt = EditText(ctx).apply {
            hint = "Ask for destinations, replanning, or sample tips..."
            background = null
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        }
        composer.addView(etPrompt)
        composer.addView(SafarGoUi.neoTactileButton(ctx, "Send Message") {
            val q = etPrompt.text.toString().trim()
            if (q.isNotEmpty()) {
                sendSimulated(q, etDest.text.toString().trim().ifEmpty { "Kyoto" }, 3)
            }
        }.apply {
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = SafarGoUi.dp(ctx, 8)
            }
        })
        body.addView(composer)
    }
}
