package com.example.travelgenie.ui.group

import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import java.util.Locale

class GroupTravelFragment : Fragment() {

    private val viewModel: SafarGoViewModel by lazy {
        ViewModelProvider(requireActivity())[SafarGoViewModel::class.java]
    }
    private lateinit var body: LinearLayout

    // Session-scoped announcements & packing checklists keyed by groupId (no schema breakage).
    private val groupAnnouncements = mutableMapOf<String, MutableList<String>>()
    private val groupChecklist = mutableMapOf<String, MutableList<Pair<String, Boolean>>>()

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
        viewModel.groups.observe(viewLifecycleOwner) { render() }
        viewModel.expenses.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Group Travel",
                "Shared itineraries, invites & split reconciliation",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.neoTactileButton(ctx, "+ Group") { openCreateGroupDialog() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Spark-plan notice: group invite codes are shareable locally; real push invites require Blaze Cloud Functions. Membership access is enforced by Firestore rules on /travel_groups."
            )
        )

        val groups = viewModel.groups.value.orEmpty()
        if (groups.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No travel groups",
                    "Create a group to organize shared itineraries, announcements, and split expenses.",
                    "Create Group"
                ) { openCreateGroupDialog() }
            )
            return
        }

        val settlements = viewModel.computeSettlements()

        groups.forEachIndexed { idx, group ->
            val inviteCode = "SG-${group.id.takeLast(5).uppercase(Locale.US)}"
            val card = SafarGoUi.liquidGlassCard(ctx, 16)
            card.addView(TextView(ctx).apply {
                text = group.name
                textSize = 18f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            card.addView(TextView(ctx).apply {
                text = "${group.destination} • ${group.members.size} members • Code: $inviteCode"
                textSize = 12f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 6))
            })
            if (group.description.isNotBlank()) {
                card.addView(TextView(ctx).apply {
                    text = group.description
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
                })
            }

            // Members & roles
            card.addView(sectionLabel(ctx, "Members & Permissions"))
            group.members.forEach { m ->
                val row = LinearLayout(ctx).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 5))
                }
                row.addView(SafarGoUi.profileAvatar(ctx, m.name, 28))
                row.addView(TextView(ctx).apply {
                    text = "  ${m.name}${if (m.isCurrentUser) " (You)" else ""} • ${m.role}"
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                })
                card.addView(row)
            }

            // Announcements
            val announcements = groupAnnouncements.getOrPut(group.id) { mutableListOf() }
            card.addView(sectionLabel(ctx, "Group Announcements (${announcements.size})"))
            if (announcements.isEmpty()) {
                card.addView(mutedLine(ctx, "No announcements posted yet."))
            } else {
                announcements.forEach { msg -> card.addView(mutedLine(ctx, "• $msg")) }
            }

            // Shared Itinerary Highlights
            card.addView(sectionLabel(ctx, "Shared Itinerary Highlights"))
            group.sharedActivities.forEach { act ->
                card.addView(mutedLine(ctx, "• $act"))
            }

            // Group Packing Checklist
            val checklist = groupChecklist.getOrPut(group.id) { mutableListOf() }
            if (checklist.isNotEmpty()) {
                card.addView(sectionLabel(ctx, "Group Packing (${checklist.count { it.second }}/${checklist.size})"))
                checklist.forEachIndexed { itemIdx, (label, done) ->
                    card.addView(TextView(ctx).apply {
                        text = "${if (done) "☑" else "☐"} $label"
                        textSize = 12f
                        setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                        setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 2))
                        setOnClickListener {
                            checklist[itemIdx] = label to !done
                            render()
                        }
                    })
                }
            }

            // Split Settlement Summary (first group)
            if (idx == 0 && settlements.isNotEmpty()) {
                card.addView(sectionLabel(ctx, "Split Reconciliation Summary"))
                settlements.forEach { s ->
                    val label = when {
                        s.netBalanceUsd > 0.01 -> "${s.memberName}: +$${String.format(Locale.US, "%.2f", s.netBalanceUsd)} (owed)"
                        s.netBalanceUsd < -0.01 -> "${s.memberName}: -$${String.format(Locale.US, "%.2f", -s.netBalanceUsd)} (owes)"
                        else -> "${s.memberName}: settled"
                    }
                    card.addView(mutedLine(ctx, label))
                }
            }

            // Action Rows
            val row1 = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 10)
                }
            }
            if (idx == 0) {
                row1.addView(SafarGoUi.liquidGlassButton(ctx, "+ Member") {
                    openAddMemberDialog()
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                        marginEnd = SafarGoUi.dp(ctx, 6)
                    }
                })
            }
            row1.addView(SafarGoUi.liquidGlassButton(ctx, "+ Notice") {
                val input = EditText(ctx).apply { hint = "Post group announcement..." }
                AlertDialog.Builder(ctx)
                    .setTitle("Group Announcement")
                    .setView(input)
                    .setPositiveButton("Post") { _, _ ->
                        val text = input.text.toString().trim()
                        if (text.isNotEmpty()) {
                            announcements.add(0, text)
                            render()
                        }
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 6)
                }
            })
            row1.addView(SafarGoUi.liquidGlassButton(ctx, "+ Pack") {
                val input = EditText(ctx).apply { hint = "Shared item (e.g., First-aid kit)" }
                AlertDialog.Builder(ctx)
                    .setTitle("Add Shared Packing Item")
                    .setView(input)
                    .setPositiveButton("Add") { _, _ ->
                        val text = input.text.toString().trim()
                        if (text.isNotEmpty()) {
                            checklist.add(text to false)
                            render()
                        }
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row1)

            val row2 = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 8)
                }
            }
            row2.addView(SafarGoUi.liquidGlassButton(ctx, "Share Invite") {
                val shareText = "Join my SafarGo travel group: ${group.name} (${group.destination})\nInvite Code: $inviteCode"
                val intent = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_TEXT, shareText)
                }
                startActivity(Intent.createChooser(intent, "Share Group Invite"))
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 8)
                }
            })
            row2.addView(SafarGoUi.neoTactileButton(ctx, "Shared Budget") {
                nav.openBudget()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(row2)
            body.addView(card)
        }
    }

    private fun sectionLabel(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 13f
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        setPadding(0, SafarGoUi.dp(ctx, 8), 0, SafarGoUi.dp(ctx, 3))
    }

    private fun mutedLine(ctx: android.content.Context, text: String): TextView = TextView(ctx).apply {
        this.text = text
        textSize = 12f
        setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
        setPadding(0, SafarGoUi.dp(ctx, 1), 0, SafarGoUi.dp(ctx, 1))
    }

    private fun openCreateGroupDialog() {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etName = EditText(ctx).apply { hint = "Group Name *" }
        val etDest = EditText(ctx).apply { hint = "Destination *" }
        val etDesc = EditText(ctx).apply { hint = "Description" }
        listOf(etName, etDest, etDesc).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Create Travel Group")
            .setView(form)
            .setPositiveButton("Create", null)
            .setNegativeButton("Cancel", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                if (etName.text.toString().trim().isEmpty()) {
                    etName.error = "Group name required"
                    return@setOnClickListener
                }
                viewModel.createGroup(etName.text.toString(), etDest.text.toString(), etDesc.text.toString())
                Toast.makeText(ctx, "Travel group created", Toast.LENGTH_SHORT).show()
                dialog.dismiss()
            }
        }
        dialog.show()
    }

    private fun openAddMemberDialog() {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etName = EditText(ctx).apply { hint = "Member Name *" }
        val etRole = EditText(ctx).apply { hint = "Role (e.g., Transit, Photographer)" }
        form.addView(etName)
        form.addView(etRole)

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Add Group Member")
            .setView(form)
            .setPositiveButton("Add", null)
            .setNegativeButton("Cancel", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                if (etName.text.toString().trim().isEmpty()) {
                    etName.error = "Name required"
                    return@setOnClickListener
                }
                viewModel.addMemberToFirstGroup(etName.text.toString(), etRole.text.toString())
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
