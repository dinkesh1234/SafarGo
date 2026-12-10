package com.example.travelgenie.ui.budget

import android.graphics.Typeface
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.ViewModelProvider
import com.example.travelgenie.R
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.ExpenseItem
import com.example.travelgenie.data.model.ExpenseSplitType
import com.example.travelgenie.ui.components.SafarGoUi
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import java.util.Locale

class BudgetFragment : Fragment() {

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
        viewModel.expenses.observe(viewLifecycleOwner) { render() }
        viewModel.trips.observe(viewLifecycleOwner) { render() }
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Budget & Expenses",
                "Local prototype split & settlement math",
                onBack = { nav.navigateBack() },
                rightAction = SafarGoUi.neoTactileButton(ctx, "+ Expense") { openExpenseDialog(null) }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Local Prototype Calculations: no real payments or money transfers are initiated."
            )
        )

        val totalBudget = viewModel.trips.value.orEmpty().sumOf { it.budgetUsd }
        val expenses = viewModel.expenses.value.orEmpty()
        val actualSpent = expenses.sumOf { it.amountUsd }
        val remaining = totalBudget - actualSpent

        val summary = SafarGoUi.liquidGlassCard(ctx, 16)
        summary.addView(TextView(ctx).apply {
            text = "Total Planned Budget: $${totalBudget.toInt()}"
            textSize = 14f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
        })
        summary.addView(TextView(ctx).apply {
            text = "Actual Expenses: $${String.format(Locale.US, "%.2f", actualSpent)}"
            textSize = 14f
            setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            setPadding(0, SafarGoUi.dp(ctx, 4), 0, SafarGoUi.dp(ctx, 4))
        })
        summary.addView(TextView(ctx).apply {
            text = "Remaining Budget: $${String.format(Locale.US, "%.2f", remaining)}"
            textSize = 15f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(
                ContextCompat.getColor(
                    ctx,
                    if (remaining >= 0) R.color.success_green else R.color.danger_red
                )
            )
        })
        body.addView(summary)

        // Settlement Summary
        body.addView(SafarGoUi.sectionHeader(ctx, "Settlement Summary (Who Paid / Owes)"))
        val settlements = viewModel.computeSettlements()
        val settleCard = SafarGoUi.liquidGlassCard(ctx, 14)
        settlements.forEach { s ->
            val label = when {
                s.netBalanceUsd > 0.01 -> "${s.memberName}: is owed +$${String.format(Locale.US, "%.2f", s.netBalanceUsd)}"
                s.netBalanceUsd < -0.01 -> "${s.memberName}: owes -$${String.format(Locale.US, "%.2f", -s.netBalanceUsd)}"
                else -> "${s.memberName}: settled ($0.00)"
            }
            settleCard.addView(TextView(ctx).apply {
                text = label
                textSize = 13f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(
                    ContextCompat.getColor(
                        ctx,
                        if (s.netBalanceUsd >= 0) R.color.success_green else R.color.warning_amber
                    )
                )
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 4))
            })
        }
        body.addView(settleCard)

        // Expense List
        body.addView(SafarGoUi.sectionHeader(ctx, "Expenses (${expenses.size})"))
        if (expenses.isEmpty()) {
            body.addView(
                SafarGoUi.emptyState(ctx, "No expenses logged", "Add your first trip expense.", "Add Expense") {
                    openExpenseDialog(null)
                }
            )
            return
        }

        expenses.forEach { exp ->
            val card = SafarGoUi.liquidGlassCard(ctx, 14)
            card.addView(TextView(ctx).apply {
                text = "${exp.category.uppercase()} • ${exp.splitType.label} • ${exp.dateLabel}"
                textSize = 11f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.primary_action))
            })
            card.addView(TextView(ctx).apply {
                text = "${exp.title} — $${String.format(Locale.US, "%.2f", exp.amountUsd)}"
                textSize = 15f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(ContextCompat.getColor(ctx, R.color.text_primary))
                setPadding(0, SafarGoUi.dp(ctx, 3), 0, 0)
            })
            card.addView(TextView(ctx).apply {
                text = "Paid by ${exp.paidBy}"
                textSize = 12f
                setTextColor(ContextCompat.getColor(ctx, R.color.text_secondary))
                setPadding(0, 0, 0, SafarGoUi.dp(ctx, 8))
            })
            card.addView(SafarGoUi.liquidGlassButton(ctx, "Edit Expense") { openExpenseDialog(exp) })
            body.addView(card)
        }
    }

    private fun openExpenseDialog(existing: ExpenseItem?) {
        val ctx = requireContext()
        val form = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            val p = SafarGoUi.dp(ctx, 16)
            setPadding(p, p, p, p)
        }
        val etTitle = EditText(ctx).apply {
            hint = "Expense Title *"
            setText(existing?.title ?: "")
        }
        val etCat = EditText(ctx).apply {
            hint = "Category (Stay, Food, Transport, Activity)"
            setText(existing?.category ?: "Food")
        }
        val etAmount = EditText(ctx).apply {
            hint = "Amount USD *"
            setText(existing?.amountUsd?.toString() ?: "")
        }
        val etPaidBy = EditText(ctx).apply {
            hint = "Paid By (e.g., Aarav, Maya, Liam)"
            setText(existing?.paidBy ?: "Aarav")
        }
        var splitType = existing?.splitType ?: ExpenseSplitType.EQUAL
        val splitBtn = SafarGoUi.liquidGlassButton(ctx, "Split: ${splitType.label}") {}
        splitBtn.setOnClickListener {
            splitType = if (splitType == ExpenseSplitType.EQUAL) ExpenseSplitType.CUSTOM else ExpenseSplitType.EQUAL
            splitBtn.text = "Split: ${splitType.label}"
        }
        listOf(etTitle, etCat, etAmount, etPaidBy, splitBtn).forEach { form.addView(it) }

        val dialog = AlertDialog.Builder(ctx)
            .setTitle(if (existing == null) "Add Expense" else "Edit Expense")
            .setView(form)
            .setPositiveButton("Save", null)
            .setNegativeButton("Cancel", null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val title = etTitle.text.toString().trim()
                val amount = etAmount.text.toString().toDoubleOrNull()
                if (title.isEmpty()) {
                    etTitle.error = "Title required"
                    return@setOnClickListener
                }
                if (amount == null || amount <= 0.0) {
                    etAmount.error = "Enter a valid amount > 0"
                    return@setOnClickListener
                }
                val customMap = if (splitType == ExpenseSplitType.CUSTOM) {
                    mapOf("Aarav" to amount * 0.5, "Maya" to amount * 0.25, "Liam" to amount * 0.25)
                } else emptyMap()

                viewModel.saveExpense(
                    editingId = existing?.id,
                    title = title,
                    category = etCat.text.toString(),
                    amountUsd = amount,
                    paidBy = etPaidBy.text.toString(),
                    splitType = splitType,
                    customShares = customMap
                )
                dialog.dismiss()
            }
        }
        dialog.show()
    }
}
