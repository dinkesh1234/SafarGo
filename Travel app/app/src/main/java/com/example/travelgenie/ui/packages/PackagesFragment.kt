package com.example.travelgenie.ui.packages

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import com.example.travelgenie.SafarGoNavigator
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.ui.components.SafarGoUi

/**
 * Holiday Packages main screen.
 * Keeps main category cover cards clean: photograph + heading ONLY.
 * Detailed descriptions appear only after opening a category.
 */
class PackagesFragment : androidx.fragment.app.Fragment() {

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
        render()
        return scroll
    }

    private fun render() {
        val ctx = context ?: return
        val nav = activity as? SafarGoNavigator ?: return
        body.removeAllViews()

        body.addView(
            SafarGoUi.subScreenTopBar(
                ctx,
                "Holiday Packages",
                "Choose a travel style across India",
                onBack = { nav.navigateBack() }
            )
        )

        body.addView(
            SafarGoUi.prototypeNoticeBanner(
                ctx,
                "Note: Category cover visuals are generated illustrative artwork, not live destination photographs."
            )
        )

        val categories = PackageCategory.values().toList()
        val rows = categories.chunked(2)
        rows.forEach { pair ->
            val row = LinearLayout(ctx).apply {
                orientation = LinearLayout.HORIZONTAL
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT
                ).apply {
                    bottomMargin = SafarGoUi.dp(ctx, 12)
                }
            }
            pair.forEachIndexed { idx, cat ->
                val card = SafarGoUi.coverHeroCard(
                    context = ctx,
                    coverKey = cat.coverKey,
                    title = cat.label,
                    heightDp = 156,
                    cornerRadiusDp = 18
                ) {
                    nav.openPackages(cat)
                }.apply {
                    layoutParams = LinearLayout.LayoutParams(0, SafarGoUi.dp(ctx, 156), 1f).apply {
                        if (idx == 0 && pair.size > 1) marginEnd = SafarGoUi.dp(ctx, 10)
                    }
                }
                row.addView(card)
            }
            if (pair.size == 1) {
                row.addView(View(ctx).apply {
                    layoutParams = LinearLayout.LayoutParams(0, 1, 1f).apply {
                        marginStart = SafarGoUi.dp(ctx, 10)
                    }
                })
            }
            body.addView(row)
        }
    }
}
