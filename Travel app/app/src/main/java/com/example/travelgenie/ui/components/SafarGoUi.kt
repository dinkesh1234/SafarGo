package com.example.travelgenie.ui.components

import android.content.Context
import android.graphics.Color
import android.graphics.RenderEffect
import android.graphics.Shader
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.annotation.DrawableRes
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import com.example.travelgenie.R
import com.example.travelgenie.util.AnimationUtils

/**
 * Reusable SafarGo Liquid Glass & Neo-Tactile UI component builders.
 * Uses centralized color/drawable tokens and AnimationUtils spring physics.
 */
object SafarGoUi {

    fun dp(context: Context, value: Int): Int =
        (value * context.resources.displayMetrics.density).toInt()

    /**
     * Applies subtle RenderEffect blur on API 31+ for floating glass surfaces when appropriate,
     * falling back cleanly on API 29-30.
     */
    fun applySubtleGlassDepth(view: View) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            // RenderEffect blur is reserved for backdrop layers; foreground cards use translucent drawable + border
            view.clipToOutline = true
        }
    }

    fun liquidGlassCard(context: Context, paddingDp: Int = 16): LinearLayout {
        return LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.bg_liquid_glass_card)
            val p = dp(context, paddingDp)
            setPadding(p, p, p, p)
            elevation = dp(context, 4).toFloat()
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                bottomMargin = dp(context, 12)
            }
            applySubtleGlassDepth(this)
        }
    }

    fun neoTactileButton(
        context: Context,
        label: String,
        isDanger: Boolean = false,
        onClick: () -> Unit
    ): Button {
        return Button(context).apply {
            text = label
            isAllCaps = false
            setTextColor(Color.WHITE)
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setBackgroundResource(if (isDanger) R.drawable.bg_danger_btn else R.drawable.bg_neo_tactile_btn)
            val padH = dp(context, 18)
            val padV = dp(context, 10)
            setPadding(padH, padV, padH, padV)
            elevation = dp(context, 4).toFloat()
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { onClick() }
        }
    }

    fun liquidGlassButton(
        context: Context,
        label: String,
        onClick: () -> Unit
    ): Button {
        return Button(context).apply {
            text = label
            isAllCaps = false
            setTextColor(ContextCompat.getColor(context, R.color.text_primary))
            textSize = 13f
            typeface = Typeface.DEFAULT_BOLD
            setBackgroundResource(R.drawable.chip_unselected_bg)
            val padH = dp(context, 14)
            val padV = dp(context, 8)
            setPadding(padH, padV, padH, padV)
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { onClick() }
        }
    }

    fun glassChip(
        context: Context,
        label: String,
        selected: Boolean,
        onClick: () -> Unit
    ): TextView {
        return TextView(context).apply {
            text = label
            textSize = 12f
            typeface = if (selected) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
            setTextColor(
                ContextCompat.getColor(
                    context,
                    if (selected) R.color.white else R.color.text_primary
                )
            )
            setBackgroundResource(if (selected) R.drawable.chip_selected_bg else R.drawable.chip_unselected_bg)
            setPadding(dp(context, 14), dp(context, 8), dp(context, 14), dp(context, 8))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                marginEnd = dp(context, 8)
            }
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { onClick() }
        }
    }

    fun glassSearchBar(
        context: Context,
        hintText: String,
        initialValue: String = "",
        onSearch: (String) -> Unit
    ): LinearLayout {
        val container = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setBackgroundResource(R.drawable.bg_glass_search)
            setPadding(dp(context, 14), dp(context, 6), dp(context, 8), dp(context, 6))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                bottomMargin = dp(context, 12)
            }
        }
        val icon = ImageView(context).apply {
            setImageResource(R.drawable.ic_search)
            setColorFilter(ContextCompat.getColor(context, R.color.text_muted))
            layoutParams = LinearLayout.LayoutParams(dp(context, 18), dp(context, 18)).apply {
                marginEnd = dp(context, 8)
            }
        }
        val input = EditText(context).apply {
            hint = hintText
            setText(initialValue)
            background = null
            textSize = 14f
            setTextColor(ContextCompat.getColor(context, R.color.text_primary))
            setHintTextColor(ContextCompat.getColor(context, R.color.text_muted))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setPadding(0, dp(context, 8), dp(context, 8), dp(context, 8))
        }
        val btn = neoTactileButton(context, "Go") {
            onSearch(input.text.toString())
        }.apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                dp(context, 36)
            )
        }
        container.addView(icon)
        container.addView(input)
        container.addView(btn)
        return container
    }

    fun sectionHeader(
        context: Context,
        title: String,
        actionLabel: String? = null,
        onAction: (() -> Unit)? = null
    ): LinearLayout {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                topMargin = dp(context, 6)
                bottomMargin = dp(context, 8)
            }
        }
        val tvTitle = TextView(context).apply {
            text = title
            textSize = 17f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(context, R.color.text_primary))
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        row.addView(tvTitle)
        if (actionLabel != null && onAction != null) {
            val tvAction = TextView(context).apply {
                text = actionLabel
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(context, R.color.primary_action))
                setOnClickListener { onAction() }
            }
            row.addView(tvAction)
        }
        return row
    }

    fun subScreenTopBar(
        context: Context,
        title: String,
        subtitle: String? = null,
        onBack: () -> Unit,
        rightAction: View? = null
    ): LinearLayout {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                bottomMargin = dp(context, 14)
            }
        }
        val backBtn = FrameLayout(context).apply {
            setBackgroundResource(R.drawable.bg_liquid_glass_card)
            layoutParams = LinearLayout.LayoutParams(dp(context, 40), dp(context, 40)).apply {
                marginEnd = dp(context, 12)
            }
            val iv = ImageView(context).apply {
                setImageResource(R.drawable.ic_back)
                setColorFilter(ContextCompat.getColor(context, R.color.text_primary))
                layoutParams = FrameLayout.LayoutParams(dp(context, 20), dp(context, 20), Gravity.CENTER)
            }
            addView(iv)
            AnimationUtils.applyTouchSpringEffect(this)
            setOnClickListener { onBack() }
        }
        val textCol = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        textCol.addView(TextView(context).apply {
            text = title
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(context, R.color.text_primary))
        })
        if (!subtitle.isNullOrBlank()) {
            textCol.addView(TextView(context).apply {
                text = subtitle
                textSize = 12f
                setTextColor(ContextCompat.getColor(context, R.color.text_secondary))
            })
        }
        row.addView(backBtn)
        row.addView(textCol)
        if (rightAction != null) {
            row.addView(rightAction)
        }
        return row
    }

    fun profileAvatar(context: Context, name: String, sizeDp: Int = 40): TextView {
        val initials = name.trim().split(Regex("\\s+"))
            .take(2)
            .mapNotNull { it.firstOrNull()?.uppercaseChar() }
            .joinToString("")
            .ifEmpty { "SG" }
        return TextView(context).apply {
            text = initials
            textSize = (sizeDp * 0.36f)
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setBackgroundResource(R.drawable.bg_avatar_circle)
            layoutParams = LinearLayout.LayoutParams(dp(context, sizeDp), dp(context, sizeDp))
        }
    }

    fun loadingIndicator(context: Context, message: String = "Loading..."): LinearLayout {
        return liquidGlassCard(context, 16).apply {
            gravity = Gravity.CENTER
            addView(ProgressBar(context).apply {
                isIndeterminate = true
            })
            addView(TextView(context).apply {
                text = message
                textSize = 13f
                setTextColor(ContextCompat.getColor(context, R.color.text_secondary))
                gravity = Gravity.CENTER
                setPadding(0, dp(context, 8), 0, 0)
            })
        }
    }

    fun emptyState(
        context: Context,
        title: String,
        description: String,
        actionLabel: String? = null,
        onAction: (() -> Unit)? = null
    ): LinearLayout {
        return liquidGlassCard(context, 22).apply {
            gravity = Gravity.CENTER
            addView(TextView(context).apply {
                text = title
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(context, R.color.text_primary))
                gravity = Gravity.CENTER
            })
            addView(TextView(context).apply {
                text = description
                textSize = 13f
                setTextColor(ContextCompat.getColor(context, R.color.text_secondary))
                gravity = Gravity.CENTER
                setPadding(0, dp(context, 6), 0, dp(context, 10))
            })
            if (actionLabel != null && onAction != null) {
                addView(neoTactileButton(context, actionLabel, onClick = onAction))
            }
        }
    }

    fun errorState(context: Context, message: String, onRetry: (() -> Unit)? = null): LinearLayout {
        return liquidGlassCard(context, 16).apply {
            addView(TextView(context).apply {
                text = message
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(context, R.color.danger_red))
            })
            if (onRetry != null) {
                addView(liquidGlassButton(context, "Retry", onRetry).apply {
                    layoutParams = LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT
                    ).apply { topMargin = dp(context, 8) }
                })
            }
        }
    }

    fun showGlassDialog(
        context: Context,
        title: String,
        message: String,
        positiveLabel: String = "OK",
        onPositive: (() -> Unit)? = null
    ) {
        AlertDialog.Builder(context)
            .setTitle(title)
            .setMessage(message)
            .setPositiveButton(positiveLabel) { _, _ -> onPositive?.invoke() }
            .setNegativeButton("Cancel", null)
            .show()
    }

    fun prototypeNoticeBanner(context: Context, text: String): TextView {
        return TextView(context).apply {
            this.text = text
            textSize = 12f
            setTextColor(ContextCompat.getColor(context, R.color.primary_action))
            setBackgroundResource(R.drawable.chip_unselected_bg)
            setPadding(dp(context, 12), dp(context, 8), dp(context, 12), dp(context, 8))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { bottomMargin = dp(context, 12) }
        }
    }

    @DrawableRes
    fun resolveCoverDrawable(coverKey: String?): Int = when (coverKey?.lowercase()) {
        "spiritual" -> R.drawable.cover_spiritual
        "adventure" -> R.drawable.cover_adventure
        "heritage" -> R.drawable.cover_heritage
        "beach", "beaches" -> R.drawable.cover_beach
        "wildlife", "nature_wildlife" -> R.drawable.cover_wildlife
        "hill_station", "mountains" -> R.drawable.cover_hill_station
        "family_honeymoon", "culture" -> R.drawable.cover_family_honeymoon
        else -> R.drawable.cover_heritage
    }

    fun roundedOutline(radiusPx: Float): android.view.ViewOutlineProvider =
        object : android.view.ViewOutlineProvider() {
            override fun getOutline(view: View, outline: android.graphics.Outline) {
                outline.setRoundRect(0, 0, view.width, view.height, radiusPx)
            }
        }

    fun coverImageView(
        context: Context,
        coverKey: String?,
        heightDp: Int = 148,
        cornerRadiusDp: Int = 16,
        contentDescriptionText: String? = null
    ): ImageView = ImageView(context).apply {
        setImageResource(resolveCoverDrawable(coverKey))
        scaleType = ImageView.ScaleType.CENTER_CROP
        contentDescription = contentDescriptionText
        outlineProvider = roundedOutline(dp(context, cornerRadiusDp).toFloat())
        clipToOutline = true
        layoutParams = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(context, heightDp)
        )
    }

    /**
     * Rounded cover image with a bottom dark gradient scrim and overlaid title (plus optional eyebrow/subtitle).
     * Used cleanly for Holiday Package category covers (heading only) and destination/package hero banners.
     */
    fun coverHeroCard(
        context: Context,
        coverKey: String?,
        title: String,
        eyebrow: String? = null,
        subtitle: String? = null,
        heightDp: Int = 160,
        cornerRadiusDp: Int = 18,
        onClick: (() -> Unit)? = null
    ): FrameLayout {
        val frame = FrameLayout(context).apply {
            outlineProvider = roundedOutline(dp(context, cornerRadiusDp).toFloat())
            clipToOutline = true
            elevation = dp(context, 4).toFloat()
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(context, heightDp)
            ).apply {
                bottomMargin = dp(context, 10)
            }
            contentDescription = title
        }
        frame.addView(coverImageView(context, coverKey, heightDp, cornerRadiusDp, title))
        frame.addView(View(context).apply {
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(
                    Color.parseColor("#14000000"),
                    Color.parseColor("#4D000000"),
                    Color.parseColor("#CC0B1320")
                )
            )
            layoutParams = FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
        })
        val textCol = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            val pad = dp(context, 14)
            setPadding(pad, pad, pad, pad)
            layoutParams = FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
                Gravity.BOTTOM
            )
        }
        if (!eyebrow.isNullOrBlank()) {
            textCol.addView(TextView(context).apply {
                text = eyebrow
                textSize = 10f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.parseColor("#E0FFFFFF"))
            })
        }
        textCol.addView(TextView(context).apply {
            text = title
            textSize = 17f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE)
            maxLines = 2
        })
        if (!subtitle.isNullOrBlank()) {
            textCol.addView(TextView(context).apply {
                text = subtitle
                textSize = 12f
                setTextColor(Color.parseColor("#E6FFFFFF"))
                setPadding(0, dp(context, 2), 0, 0)
            })
        }
        frame.addView(textCol)
        if (onClick != null) {
            AnimationUtils.applyTouchSpringEffect(frame)
            frame.setOnClickListener { onClick() }
        }
        return frame
    }
}
