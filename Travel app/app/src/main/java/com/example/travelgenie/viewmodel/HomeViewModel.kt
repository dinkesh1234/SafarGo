package com.example.travelgenie.viewmodel

import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.ViewModel
import com.example.travelgenie.models.Destination
import com.example.travelgenie.models.TravelCategory
import com.example.travelgenie.models.TravelOffer

class HomeViewModel : ViewModel() {

    private val _destinations = MutableLiveData<List<Destination>>()
    val destinations: LiveData<List<Destination>> = _destinations

    private val _categories = MutableLiveData<List<TravelCategory>>()
    val categories: LiveData<List<TravelCategory>> = _categories

    private val _offers = MutableLiveData<List<TravelOffer>>()
    val offers: LiveData<List<TravelOffer>> = _offers

    private val _searchQuery = MutableLiveData<String>("")
    val searchQuery: LiveData<String> = _searchQuery

    private val _selectedCategoryId = MutableLiveData<String>("all")
    val selectedCategoryId: LiveData<String> = _selectedCategoryId

    private val _activeTab = MutableLiveData<Int>(0)
    val activeTab: LiveData<Int> = _activeTab

    init {
        loadHomeData()
    }

    private fun loadHomeData() {
        _categories.value = listOf(
            TravelCategory("all", "All", "explore", true),
            TravelCategory("flights", "Flights", "flight", false),
            TravelCategory("hotels", "Hotels", "hotel", false),
            TravelCategory("trains", "Trains", "train", false),
            TravelCategory("packages", "Packages", "package", false),
            TravelCategory("ai_planner", "AI Guide", "auto_awesome", false)
        )

        _destinations.value = listOf(
            Destination(
                id = "dest_1",
                title = "Santorini Caldera",
                location = "Greece",
                rating = 4.9,
                price = "$1,250",
                period = "5 Days",
                imageUrl = "https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=800&q=80",
                category = "packages",
                isFavorite = true,
                description = "Iconic white cliffside villas overlooking azure Mediterranean waters."
            ),
            Destination(
                id = "dest_2",
                title = "Kyoto Arashiyama",
                location = "Japan",
                rating = 4.95,
                price = "$1,420",
                period = "7 Days",
                imageUrl = "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=800&q=80",
                category = "packages",
                isFavorite = false,
                description = "Ancient bamboo groves, serene zen gardens, and historic shrine gates."
            ),
            Destination(
                id = "dest_3",
                title = "Amalfi Cliffside",
                location = "Italy",
                rating = 4.88,
                price = "$1,680",
                period = "6 Days",
                imageUrl = "https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=800&q=80",
                category = "hotels",
                isFavorite = true,
                description = "Dramatic pastel villages clinging to steep coastal cliffs."
            ),
            Destination(
                id = "dest_4",
                title = "Swiss Alps Chalet",
                location = "Switzerland",
                rating = 4.92,
                price = "$1,950",
                period = "4 Days",
                imageUrl = "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?auto=format&fit=crop&w=800&q=80",
                category = "hotels",
                isFavorite = false,
                description = "Breathtaking mountain peaks, scenic alpine trains, and cozy chalets."
            )
        )

        _offers.value = listOf(
            TravelOffer(
                id = "offer_1",
                title = "Summer Flight Sale",
                discount = "20% OFF",
                code = "GENIE20",
                expiry = "Valid til Oct 15",
                bgGradientHex = "#2563EB"
            )
        )
    }

    fun onSearchQueryChanged(query: String) {
        _searchQuery.value = query
    }

    fun selectCategory(categoryId: String) {
        _selectedCategoryId.value = categoryId
        val updatedCategories = _categories.value?.map {
            it.copy(isSelected = it.id == categoryId)
        }
        _categories.value = updatedCategories
    }

    fun toggleFavorite(destinationId: String) {
        val updated = _destinations.value?.map {
            if (it.id == destinationId) it.copy(isFavorite = !it.isFavorite) else it
        }
        _destinations.value = updated
    }

    fun selectTab(tabIndex: Int) {
        _activeTab.value = tabIndex
    }
}
