package com.example.travelgenie.ui.group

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

class GroupTravelFragment : Fragment() {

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
        viewModel.groups.observe(viewLifecycleOwner) { render() }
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
                "Local prototype group coordination",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.neoTactileButton(ctx, "+ Group") { openCreateGroupDialog() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Local Prototype: members and invitation previews are stored on-device. No live invitations are sent."
            )
        )

        val groups = viewModel.groups.value.orEmpty()
        if (groups.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(
                    ctx,
                    "No travel groups",
                    "Create a group to organize shared itineraries and expenses.",
                    "Create Group"
                ) { openCreateGroupDialog() }
            )
            return
        }

        groups.forEachIndexed { idx, group ->
            val card = SafarGoUi.liquidGlassCard(ctx, 16)
            card.addView(TextView(ctx).apply {
                text = group.name
                textSize = 18f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
            })
            card.addView(TextView(ctx).apply {
                text = "${group.destination} • ${group.members.size} members"
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
                setPadding(0, SafarGoUi.dp(ctx, 2), 0, SafarGoUi.dp(ctx, 6))
            })
            card.addView(TextView(ctx).apply {
                text = group.description
                textSize = 13f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 10))
            })

            card.addView(TextView(ctx).apply {
                text = "Members"
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 6))
            })
            group.members.forEach { m ->
                val row = LinearLayout(ctx).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(0, 0, 0, SafarGoUi.dp(ctx, 6))
                }
                row.addView(SafarGoUi.profileAvatar(ctx, m.name, 30))
                row.addView(TextView(ctx).apply {
                    text = "  ${m.name}${if (m.isCurrentUser) " (You)" else ""} • ${m.role}"
                    textSize = 13f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                })
                card.addView(row)
            }

            card.addView(TextView(ctx).apply {
                text = "Shared Itinerary Highlights"
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 6), 0, SafarGoUi.dp(ctx, 4))
            })
            group.sharedActivities.forEach { act ->
                card.addView(TextView(ctx).apply {
                    text = "• $act"
                    textSize = 12f
                    setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                })
            }

            val btnRow = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    topMargin = SafarGoUi.dp(ctx, 12)
                }
            }
            if (idx == 0) {
                btnRow.addView(SafarGoUi.liquidGlassButton(ctx, "+ Add Member") {
                    openAddMemberDialog()
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                        marginEnd = SafarGoUi.dp(ctx, 6)
                    }
                })
            }
            btnRow.addView(SafarGoUi.liquidGlassButton(ctx, "Invite Preview") {
                Toast.makeText(ctx, "Simulated invite code for ${group.name}: SAFAR-GRP (no invite sent)", Toast.LENGTH_SHORT).show()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                    marginEnd = SafarGoUi.dp(ctx, 6)
                }
            })
            btnRow.addView(SafarGoUi.neoTactileButton(ctx, "Expenses") {
                nav.openBudget()
            }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            })
            card.addView(btnRow)
            body.addView(card)
        }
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
        val etRole = EditText(ctx).apply { hint = "Role (e.g., Photographer)" }
        form.addView(etName)
        form.addView(etRole)

        val dialog = AlertDialog.Builder(ctx)
            .setTitle("Add Sample Member")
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
