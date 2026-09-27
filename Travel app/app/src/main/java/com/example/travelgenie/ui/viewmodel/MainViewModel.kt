package com.example.travelgenie.ui.viewmodel

import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.ViewModel
import com.example.travelgenie.data.model.Destination
import com.example.travelgenie.data.model.FlightResult
import com.example.travelgenie.data.model.ItineraryDay

class MainViewModel : ViewModel() {

    private val _destinations = MutableLiveData<List<Destination>>()
    val destinations: LiveData<List<Destination>> = _destinations

    private val _flights = MutableLiveData<List<FlightResult>>()
    val flights: LiveData<List<FlightResult>> = _flights

    private val _itinerary = MutableLiveData<List<ItineraryDay>>()
    val itinerary: LiveData<List<ItineraryDay>> = _itinerary

    private val _isGeneratingAi = MutableLiveData<Boolean>(false)
    val isGeneratingAi: LiveData<Boolean> = _isGeneratingAi

    private val _selectedTab = MutableLiveData<Int>(0) // 0: Home, 1: Search, 2: AI Plan, 3: Profile
    val selectedTab: LiveData<Int> = _selectedTab

    init {
        loadMockData()
    }

    private fun loadMockData() {
        _destinations.value = listOf(
            Destination("1", "Kyoto Temples & Gardens", "Kyoto, Japan", "$1,240", 4.9, "Popular"),
            Destination("2", "Santorini Cliffside", "Santorini, Greece", "$1,850", 4.8, "Trending"),
            Destination("3", "Swiss Alps Escape", "Interlaken, Switzerland", "$2,100", 4.95, "Featured"),
            Destination("4", "Bali Tropical Retreat", "Ubud, Indonesia", "$980", 4.7, "Best Value")
        )

        _flights.value = listOf(
            FlightResult("f1", "Air France", "08:30 AM", "04:45 PM", "8h 15m", "$680"),
            FlightResult("f2", "Emirates", "01:15 PM", "11:30 PM", "10h 15m", "$890"),
            FlightResult("f3", "Japan Airlines", "10:00 PM", "02:20 PM", "11h 20m", "$1,050")
        )

        _itinerary.value = listOf(
            ItineraryDay(1, "Arrival & Historic Center", listOf("Check in at boutique hotel", "Sunset walk through Arashiyama Bamboo Grove", "Welcome dinner at Gion")),
            ItineraryDay(2, "Temple Exploration", listOf("Early morning at Fushimi Inari Shrine", "Traditional Matcha Tea Ceremony", "Philosopher's Path stroll")),
            ItineraryDay(3, "Culinary & Crafts", listOf("Nishiki Market food tour", "Kiyomizu-dera evening view", "Bullet train connection"))
        )
    }

    fun setTab(index: Int) {
        _selectedTab.value = index
    }

    fun triggerAiGeneration() {
        _isGeneratingAi.value = true
    }

    fun completeAiGeneration() {
        _isGeneratingAi.value = false
    }
}
