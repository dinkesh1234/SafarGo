package com.example.travelgenie.util

import android.animation.ObjectAnimator
import android.animation.ValueAnimator
import android.content.Context
import android.provider.Settings
import android.view.MotionEvent
import android.view.View
import android.view.animation.AccelerateDecelerateInterpolator
import android.view.animation.OvershootInterpolator
import androidx.dynamicanimation.animation.SpringAnimation
import androidx.dynamicanimation.animation.SpringForce

object AnimationUtils {

    /**
     * Checks whether the user has enabled Reduced Motion at system level.
     */
    fun isReducedMotionEnabled(context: Context): Boolean {
        val durationScale = Settings.Global.getFloat(
            context.contentResolver,
            Settings.Global.ANIMATOR_DURATION_SCALE,
            1.0f
        )
        val transitionScale = Settings.Global.getFloat(
            context.contentResolver,
            Settings.Global.TRANSITION_ANIMATION_SCALE,
            1.0f
        )
        return durationScale == 0f || transitionScale == 0f
    }

    /**
     * Applies an iPhone-inspired tactile spring press animation to any view on touch.
     */
    fun applyTouchSpringEffect(view: View) {
        val scaleXSpring = SpringAnimation(view, SpringAnimation.SCALE_X).apply {
            spring = SpringForce().apply {
                dampingRatio = SpringForce.DAMPING_RATIO_MEDIUM_BOUNCY
                stiffness = SpringForce.STIFFNESS_LOW
            }
        }
        val scaleYSpring = SpringAnimation(view, SpringAnimation.SCALE_Y).apply {
            spring = SpringForce().apply {
                dampingRatio = SpringForce.DAMPING_RATIO_MEDIUM_BOUNCY
                stiffness = SpringForce.STIFFNESS_LOW
            }
        }

        view.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    scaleXSpring.animateToFinalPosition(0.95f)
                    scaleYSpring.animateToFinalPosition(0.95f)
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    scaleXSpring.animateToFinalPosition(1.0f)
                    scaleYSpring.animateToFinalPosition(1.0f)
                }
            }
            false
        }
    }

    /**
     * Smoothly slides up and fades in a view.
     */
    fun slideInUp(view: View, delayMs: Long = 0L, durationMs: Long = 300L) {
        if (isReducedMotionEnabled(view.context)) {
            view.alpha = 1.0f
            view.translationY = 0f
            view.visibility = View.VISIBLE
            return
        }

        view.alpha = 0f
        view.translationY = 80f
        view.visibility = View.VISIBLE

        view.animate()
            .alpha(1.0f)
            .translationY(0f)
            .setStartDelay(delayMs)
            .setDuration(durationMs)
            .setInterpolator(AccelerateDecelerateInterpolator())
            .start()
    }

    /**
     * Reveals a array of views with staggered timing delays (e.g. 50ms interval).
     */
    fun animateStaggeredList(views: List<View>, baseDelayMs: Long = 0L, intervalMs: Long = 50L) {
        views.forEachIndexed { index, view ->
            slideInUp(view, delayMs = baseDelayMs + (index * intervalMs))
        }
    }

    /**
     * Scale up with spring bounce reveal.
     */
    fun scaleInSpring(view: View, delayMs: Long = 0L) {
        if (isReducedMotionEnabled(view.context)) {
            view.alpha = 1.0f
            view.scaleX = 1.0f
            view.scaleY = 1.0f
            view.visibility = View.VISIBLE
            return
        }

        view.alpha = 0f
        view.scaleX = 0.85f
        view.scaleY = 0.85f
        view.visibility = View.VISIBLE

        view.animate()
            .alpha(1.0f)
            .scaleX(1.0f)
            .scaleY(1.0f)
            .setStartDelay(delayMs)
            .setDuration(350L)
            .setInterpolator(OvershootInterpolator(1.2f))
            .start()
    }

    /**
     * Pulsing shimmer effect for loading states.
     */
    fun startPulseAnimation(view: View): ValueAnimator {
        val pulseAnimator = ObjectAnimator.ofFloat(view, "alpha", 0.4f, 1.0f).apply {
            duration = 800L
            repeatCount = ValueAnimator.INFINITE
            repeatMode = ValueAnimator.REVERSE
            interpolator = AccelerateDecelerateInterpolator()
        }
        pulseAnimator.start()
        return pulseAnimator
    }
}
