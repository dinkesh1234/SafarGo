package com.example.travelgenie.ui.notifications

import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.SafarGoTab
import com.example.travelgenie.data.model.NotificationCategory
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel

class NotificationsFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout
    private var unreadOnly = false
    private var selectedCategory: NotificationCategory? = null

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

        val allItems = viewModel.notifications.value.orEmpty().distinctBy { it.id }
        val unreadCount = allItems.count { !it.isRead }

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Notifications",
                "$unreadCount unread alert(s)",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.liquidGlassButton(ctx, "Mark All Read") {
                    viewModel.markAllNotificationsRead()
                }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Local & Firestore Notification Center: live FCM push dispatch requires trusted server credentials (Blaze Cloud Functions)."
            )
        )

        // Filter row: All / Unread + Categories + Preferences shortcut
        val filterScroll = HorizontalScrollView(ctx).apply {
            isHorizontalScrollBarEnabled = false
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = SafarGoUi.dp(ctx, 12)
            }
        }
        val filterRow = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
        filterRow.addView(SafarGoUi.glassChip(ctx, "Unread Only", unreadOnly) {
            unreadOnly = !unreadOnly
            render()
        })
        filterRow.addView(SafarGoUi.glassChip(ctx, "All Types", selectedCategory == null) {
            selectedCategory = null
            render()
        })
        NotificationCategory.values().forEach { cat ->
            filterRow.addView(SafarGoUi.glassChip(ctx, cat.label, selectedCategory == cat) {
                selectedCategory = cat
                render()
            })
        }
        filterRow.addView(SafarGoUi.glassChip(ctx, "Preferences", false) {
            nav.openSettings()
        })
        filterScroll.addView(filterRow)
        body.addView(filterScroll)

        val visible = allItems.filter { nt ->
            val matchRead = !unreadOnly || !nt.isRead
            val matchCat = selectedCategory == null || nt.category == selectedCategory
            matchRead && matchCat
        }

        if (visible.isEmpty()) {
            body.addView(SafarGoUi.emptyState(ctx, "All caught up", "No notifications match your current filter."))
            return
        }

        visible.forEach { nt ->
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

            val row = LinearLayout(ctx).apply { orientation = LinearLayout.HORIZONTAL }
            if (!nt.isRead) {
                row.addView(SafarGoUi.liquidGlassButton(ctx, "Mark Read") {
                    viewModel.markNotificationRead(nt.id)
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                        marginEnd = SafarGoUi.dp(ctx, 8)
                    }
                })
            }
            val deepLinkLabel = when (nt.category) {
                NotificationCategory.BOOKING -> "Open Bookings"
                NotificationCategory.TRIP -> "Open Trips"
                NotificationCategory.GROUP -> "Open Groups"
                NotificationCategory.EXPENSE -> "Open Budget"
                NotificationCategory.TRAVEL_INFO -> "Explore"
            }
            row.addView(SafarGoUi.neoTactileButton(ctx, deepLinkLabel) {
                viewModel.markNotificationRead(nt.id)
                when (nt.category) {
                    NotificationCategory.BOOKING -> nav.openTab(SafarGoTab.BOOKINGS)
                    NotificationCategory.TRIP -> nav.openTab(SafarGoTab.TRIPS)
                    NotificationCategory.GROUP -> nav.openGroupTravel()
                    NotificationCategory.EXPENSE -> nav.openBudget()
                    NotificationCategory.TRAVEL_INFO -> nav.openTab(SafarGoTab.EXPLORE)
                }
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row)
            body.addView(card)
        }
    }
}
