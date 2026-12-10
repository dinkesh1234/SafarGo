package com.example.travelgenie.ui.notifications

import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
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

class NotificationsFragment : Fragment() {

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
        viewModel.notifications.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        val items = viewModel.notifications.value.orEmpty()
        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Notifications",
                "${items.count { !it.isRead }} unread sample alerts",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.liquidGlassButton(ctx, "Mark All Read") {
                    viewModel.markAllNotificationsRead()
                }
            )
        )

        if (items.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "All caught up", "No notifications right now."))
            return
        }

        items.forEach { nt ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${nt.category.label.uppercase()} • ${nt.timestamp}${if (!nt.isRead) " • NEW" else ""}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (!nt.isRead) R.color.primary_action else R.color.text_muted
                    )
                )
            })
            card.addView(TextView(ctx).apply {
                text = nt.title
                textSize = 15f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = nt.body
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 8))
            })
            if (!nt.isRead) {
                card.addView(SafarGoUi.liquidGlassButton(ctx, "Mark Read") {
                    viewModel.markNotificationRead(nt.id)
                })
            }
            body.addView(card)
        }
    }
}
