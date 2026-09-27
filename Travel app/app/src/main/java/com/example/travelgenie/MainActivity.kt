package com.example.travelgenie

import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.example.travelgenie.ui.viewmodel.MainViewModel
import com.example.travelgenie.util.AnimationUtils

class MainActivity : AppCompatActivity() {

    private val viewModel: MainViewModel by viewModels()

    private lateinit var headerCard: View
    private lateinit var cardDest1: View
    private lateinit var cardDest2: View
    private lateinit var cardAiGenerator: View
    private lateinit var btnGenerateAi: Button
    private lateinit var aiLoadingBox: LinearLayout
    private lateinit var aiResultBox: LinearLayout
    private lateinit var bottomNavCard: View
    
    private lateinit var navHome: TextView
    private lateinit var navSearch: TextView
    private lateinit var navPlan: TextView
    private lateinit var navProfile: TextView

    private lateinit var chipAll: TextView
    private lateinit var chipFlights: TextView
    private lateinit var chipHotels: TextView
    private lateinit var chipAiGuide: TextView
    private lateinit var etSearch: EditText
    private lateinit var btnSearchSubmit: Button

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)

        bindViews()
        setupEdgeToEdgePadding()
        setupAnimationsAndInteractions()
        observeViewModel()
    }

    private fun bindViews() {
        headerCard = findViewById(R.id.headerCard)
        cardDest1 = findViewById(R.id.cardDest1)
        cardDest2 = findViewById(R.id.cardDest2)
        cardAiGenerator = findViewById(R.id.cardAiGenerator)
        btnGenerateAi = findViewById(R.id.btnGenerateAi)
        aiLoadingBox = findViewById(R.id.aiLoadingBox)
        aiResultBox = findViewById(R.id.aiResultBox)
        bottomNavCard = findViewById(R.id.bottomNavCard)

        navHome = findViewById(R.id.navHome)
        navSearch = findViewById(R.id.navSearch)
        navPlan = findViewById(R.id.navPlan)
        navProfile = findViewById(R.id.navProfile)

        chipAll = findViewById(R.id.chipAll)
        chipFlights = findViewById(R.id.chipFlights)
        chipHotels = findViewById(R.id.chipHotels)
        chipAiGuide = findViewById(R.id.chipAiGuide)
        etSearch = findViewById(R.id.etSearch)
        btnSearchSubmit = findViewById(R.id.btnSearchSubmit)
    }

    private fun setupEdgeToEdgePadding() {
        val rootContainer = findViewById<View>(R.id.rootContainer)
        ViewCompat.setOnApplyWindowInsetsListener(rootContainer) { _, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            rootContainer.setPadding(systemBars.left, systemBars.top, systemBars.right, 0)
            insets
        }
    }

    private fun setupAnimationsAndInteractions() {
        // Initial Staggered Reveal Animation for Cards
        val cards = listOf(headerCard, cardDest1, cardDest2, cardAiGenerator, bottomNavCard)
        AnimationUtils.animateStaggeredList(cards, baseDelayMs = 100L, intervalMs = 60L)

        // Apply Tactile Spring Touch Animations to Buttons & Cards
        AnimationUtils.applyTouchSpringEffect(btnGenerateAi)
        AnimationUtils.applyTouchSpringEffect(btnSearchSubmit)
        AnimationUtils.applyTouchSpringEffect(cardDest1)
        AnimationUtils.applyTouchSpringEffect(cardDest2)
        AnimationUtils.applyTouchSpringEffect(chipAll)
        AnimationUtils.applyTouchSpringEffect(chipFlights)
        AnimationUtils.applyTouchSpringEffect(chipHotels)
        AnimationUtils.applyTouchSpringEffect(chipAiGuide)

        // Category Chips Click Handling
        chipAll.setOnClickListener { selectChip(chipAll, listOf(chipFlights, chipHotels, chipAiGuide)) }
        chipFlights.setOnClickListener { selectChip(chipFlights, listOf(chipAll, chipHotels, chipAiGuide)) }
        chipHotels.setOnClickListener { selectChip(chipHotels, listOf(chipAll, chipFlights, chipAiGuide)) }
        chipAiGuide.setOnClickListener { selectChip(chipAiGuide, listOf(chipAll, chipFlights, chipHotels)) }

        // Search Submit Button Click
        btnSearchSubmit.setOnClickListener {
            val query = etSearch.text.toString().trim()
            if (query.isNotEmpty()) {
                Toast.makeText(this, "Searching for: $query", Toast.LENGTH_SHORT).show()
                AnimationUtils.scaleInSpring(cardDest1)
            } else {
                Toast.makeText(this, "Please enter a destination", Toast.LENGTH_SHORT).show()
            }
        }

        // AI Generator Click
        btnGenerateAi.setOnClickListener {
            viewModel.triggerAiGeneration()
        }

        // Bottom Navigation Bar Clicks
        navHome.setOnClickListener { viewModel.setTab(0) }
        navSearch.setOnClickListener { viewModel.setTab(1) }
        navPlan.setOnClickListener { viewModel.setTab(2) }
        navProfile.setOnClickListener { viewModel.setTab(3) }
    }

    private fun selectChip(selected: TextView, unselectedList: List<TextView>) {
        selected.setBackgroundResource(R.drawable.chip_selected_bg)
        selected.setTextColor(getColor(R.color.white))
        AnimationUtils.scaleInSpring(selected)

        unselectedList.forEach { chip ->
            chip.setBackgroundResource(R.drawable.chip_unselected_bg)
            chip.setTextColor(getColor(R.color.text_primary))
        }
    }

    private fun observeViewModel() {
        // Observe Selected Tab
        viewModel.selectedTab.observe(this) { tab ->
            updateNavState(tab)
        }

        // Observe AI Generation State
        viewModel.isGeneratingAi.observe(this) { isGenerating ->
            if (isGenerating) {
                aiLoadingBox.visibility = View.VISIBLE
                aiResultBox.visibility = View.GONE
                AnimationUtils.slideInUp(aiLoadingBox)

                // Simulate AI completion after 1.5 seconds
                Handler(Looper.getMainLooper()).postDelayed({
                    viewModel.completeAiGeneration()
                }, 1500L)
            } else if (aiLoadingBox.visibility == View.VISIBLE) {
                aiLoadingBox.visibility = View.GONE
                AnimationUtils.scaleInSpring(aiResultBox)
            }
        }
    }

    private fun updateNavState(selectedTab: Int) {
        val navItems = listOf(navHome, navSearch, navPlan, navProfile)
        navItems.forEachIndexed { index, view ->
            if (index == selectedTab) {
                view.setTextColor(getColor(R.color.primary_action))
                AnimationUtils.scaleInSpring(view)
            } else {
                view.setTextColor(getColor(R.color.text_muted))
            }
        }
    }
}