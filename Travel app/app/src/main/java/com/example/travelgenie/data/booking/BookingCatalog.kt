package com.example.travelgenie.data.booking

/**
 * Clearly labeled DEMO accommodation & transportation catalog for SafarGo Batch 4.
 * Does NOT represent live hotel inventory, real commercial partnerships, live schedules,
 * seat availability, or confirmed fares.
 */
object BookingCatalog {

    const val DEMO_DISCLOSURE =
        "Illustrative demo listings and estimated fares only. No live provider inventory, seat availability, or confirmed reservations."

    fun getHotels(): List<HotelListing> = listOf(
        HotelListing(
            id = "htl_jaipur_haveli",
            name = "Sample Pink City Heritage Stay",
            destination = "Jaipur",
            state = "Rajasthan",
            type = AccommodationType.HOTEL,
            description = "Illustrative courtyard hotel near Jaipur's walled city.",
            amenities = listOf("Wi-Fi", "Breakfast Option", "AC", "Parking"),
            checkInInfo = "Check-in: 2:00 PM (typical)",
            checkOutInfo = "Check-out: 11:00 AM (typical)",
            cancellationPolicy = "Sample policy: free cancellation request before arrival date.",
            rooms = listOf(
                RoomCategory("rm_std", "Standard Room", 320000L, 2, "Flexible demo policy"),
                RoomCategory("rm_dlx", "Deluxe Courtyard Room", 480000L, 3, "Flexible demo policy")
            ),
            nearbyHighlights = listOf("Hawa Mahal", "City Palace", "Jantar Mantar"),
            latitude = 26.9239,
            longitude = 75.8267,
            coverKey = "heritage"
        ),
        HotelListing(
            id = "htl_goa_resort",
            name = "Sample Palolem Bay Resort",
            destination = "Palolem",
            state = "Goa",
            type = AccommodationType.RESORT,
            description = "Illustrative coastal stay close to South Goa's crescent bay.",
            amenities = listOf("Wi-Fi", "Pool", "AC", "Beach Access"),
            checkInInfo = "Check-in: 2:00 PM (typical)",
            checkOutInfo = "Check-out: 11:00 AM (typical)",
            cancellationPolicy = "Sample policy: subject to seasonal terms.",
            rooms = listOf(
                RoomCategory("rm_gdn", "Garden Cottage", 450000L, 2, "Demo policy"),
                RoomCategory("rm_sea", "Sea View Suite", 690000L, 3, "Demo policy")
            ),
            nearbyHighlights = listOf("Palolem Beach", "Agonda Coast"),
            latitude = 15.0100,
            longitude = 74.0232,
            coverKey = "beach"
        ),
        HotelListing(
            id = "htl_munnar_homestay",
            name = "Sample Tea Ridge Homestay",
            destination = "Munnar",
            state = "Kerala",
            type = AccommodationType.HOMESTAY,
            description = "Illustrative family-run hill homestay overlooking tea terraces.",
            amenities = listOf("Wi-Fi", "Home Meals", "Parking", "Valley View"),
            checkInInfo = "Check-in: 1:00 PM (typical)",
            checkOutInfo = "Check-out: 11:00 AM (typical)",
            cancellationPolicy = "Sample policy: 48-hour prior notice.",
            rooms = listOf(
                RoomCategory("rm_hill", "Hill View Room", 280000L, 2, "Demo policy"),
                RoomCategory("rm_fam", "Family Attic Room", 420000L, 4, "Demo policy")
            ),
            nearbyHighlights = listOf("Mattupetty Dam", "Tea Museum Area"),
            latitude = 10.0889,
            longitude = 77.0595,
            coverKey = "hill_station"
        ),
        HotelListing(
            id = "htl_lonavala_villa",
            name = "Sample Sahyadri Courtyard Villa",
            destination = "Mahabaleshwar",
            state = "Maharashtra",
            type = AccommodationType.VILLA,
            description = "Illustrative private villa suitable for small groups and families.",
            amenities = listOf("Kitchen", "Parking", "Garden", "Wi-Fi"),
            checkInInfo = "Check-in: 2:00 PM (typical)",
            checkOutInfo = "Check-out: 11:00 AM (typical)",
            cancellationPolicy = "Sample policy: deposit terms apply in real bookings.",
            rooms = listOf(
                RoomCategory("rm_3bhk", "3-Bedroom Villa", 950000L, 6, "Demo policy")
            ),
            nearbyHighlights = listOf("Venna Lake", "Arthur's Seat"),
            latitude = 17.9237,
            longitude = 73.6586,
            coverKey = "family_honeymoon"
        ),
        HotelListing(
            id = "htl_manali_hostel",
            name = "Sample Pine Trail Hostel",
            destination = "Manali",
            state = "Himachal Pradesh",
            type = AccommodationType.HOSTEL,
            description = "Illustrative backpacker hostel with mountain common deck.",
            amenities = listOf("Wi-Fi", "Lockers", "Common Lounge", "Cafe"),
            checkInInfo = "Check-in: 1:00 PM (typical)",
            checkOutInfo = "Check-out: 10:30 AM (typical)",
            cancellationPolicy = "Sample policy: flexible dorm cancellations.",
            rooms = listOf(
                RoomCategory("rm_dorm", "Mixed Dorm Bed", 85000L, 1, "Demo policy"),
                RoomCategory("rm_pvt", "Private Twin Room", 220000L, 2, "Demo policy")
            ),
            nearbyHighlights = listOf("Old Manali", "Solang Valley"),
            latitude = 32.2432,
            longitude = 77.1892,
            coverKey = "adventure"
        ),
        HotelListing(
            id = "htl_varanasi_gh",
            name = "Sample Ghatside Guesthouse",
            destination = "Varanasi",
            state = "Uttar Pradesh",
            type = AccommodationType.GUESTHOUSE,
            description = "Illustrative peaceful guesthouse within walking distance of the river ghats.",
            amenities = listOf("Wi-Fi", "AC", "Terrace", "24h Desk"),
            checkInInfo = "Check-in: 12:00 PM (typical)",
            checkOutInfo = "Check-out: 10:00 AM (typical)",
            cancellationPolicy = "Sample policy: 24-hour notice.",
            rooms = listOf(
                RoomCategory("rm_gh_std", "Standard Double", 190000L, 2, "Demo policy")
            ),
            nearbyHighlights = listOf("Dashashwamedh Ghat", "Assi Ghat"),
            latitude = 25.3176,
            longitude = 82.9739,
            coverKey = "spiritual"
        )
    )

    fun getTransportOptions(): List<TransportOption> = listOf(
        TransportOption(
            id = "tr_flt_1",
            mode = TransportMode.FLIGHT,
            providerName = "Sample Air",
            title = "BOM → JAI Sample Flight",
            source = "Mumbai",
            destination = "Jaipur",
            departureLabel = "Illustrative morning departure",
            arrivalLabel = "Illustrative ~1h 50m arrival",
            durationLabel = "~1h 50m",
            travelClassOrVehicle = "Economy",
            capacityLabel = "Per passenger",
            estimatedFareMinor = 460000L,
            policySummary = "Demo estimate excludes baggage add-ons and live airline taxes.",
            routeSummary = "Direct domestic corridor (sample)."
        ),
        TransportOption(
            id = "tr_flt_2",
            mode = TransportMode.FLIGHT,
            providerName = "Sample Air",
            title = "DEL → GOI Sample Flight",
            source = "Delhi",
            destination = "Goa",
            departureLabel = "Illustrative afternoon departure",
            arrivalLabel = "Illustrative ~2h 35m arrival",
            durationLabel = "~2h 35m",
            travelClassOrVehicle = "Economy",
            capacityLabel = "Per passenger",
            estimatedFareMinor = 540000L,
            policySummary = "Demo estimate; verify official airline schedules before booking.",
            routeSummary = "Direct domestic corridor (sample)."
        ),
        TransportOption(
            id = "tr_trn_1",
            mode = TransportMode.TRAIN,
            providerName = "Sample Rail",
            title = "Mumbai → Madgaon Express (Sample)",
            source = "Mumbai",
            destination = "Goa",
            departureLabel = "Illustrative overnight departure",
            arrivalLabel = "Illustrative morning arrival",
            durationLabel = "~10h 30m",
            travelClassOrVehicle = "3A AC",
            capacityLabel = "Per passenger",
            estimatedFareMinor = 145000L,
            policySummary = "Demo estimate only. Official bookings require authorized rail portals.",
            routeSummary = "Konkan coastal rail corridor (sample)."
        ),
        TransportOption(
            id = "tr_trn_2",
            mode = TransportMode.TRAIN,
            providerName = "Sample Rail",
            title = "Delhi → Varanasi Express (Sample)",
            source = "Delhi",
            destination = "Varanasi",
            departureLabel = "Illustrative morning departure",
            arrivalLabel = "Illustrative afternoon arrival",
            durationLabel = "~8h 00m",
            travelClassOrVehicle = "AC Chair Car",
            capacityLabel = "Per passenger",
            estimatedFareMinor = 185000L,
            policySummary = "Illustrative estimate only; not a live IRCTC seat status.",
            routeSummary = "Northern rail corridor (sample)."
        ),
        TransportOption(
            id = "tr_bus_1",
            mode = TransportMode.BUS,
            providerName = "Sample Coach",
            title = "Delhi → Manali AC Sleeper (Sample)",
            source = "Delhi",
            destination = "Manali",
            departureLabel = "Illustrative evening departure",
            arrivalLabel = "Illustrative morning arrival",
            durationLabel = "~12h 30m",
            travelClassOrVehicle = "AC Sleeper",
            capacityLabel = "Per seat",
            estimatedFareMinor = 155000L,
            policySummary = "Illustrative fare; highway duration varies with weather.",
            routeSummary = "NH44 / Chandigarh approach (sample)."
        ),
        TransportOption(
            id = "tr_cab_1",
            mode = TransportMode.CAB,
            providerName = "Sample Cab",
            title = "Intercity Sedan Transfer (Sample)",
            source = "Pune",
            destination = "Mahabaleshwar",
            departureLabel = "Flexible pickup time",
            arrivalLabel = "Estimated ~3h 30m",
            durationLabel = "~3h 30m",
            travelClassOrVehicle = "AC Sedan",
            capacityLabel = "Up to 4 passengers",
            estimatedFareMinor = 290000L,
            policySummary = "Per vehicle demo estimate; tolls and parking may differ.",
            routeSummary = "NH48 hill approach (sample)."
        ),
        TransportOption(
            id = "tr_car_1",
            mode = TransportMode.CAR_RENTAL,
            providerName = "Sample Drive",
            title = "Compact Hatchback Self-Drive (Sample)",
            source = "Kochi",
            destination = "Munnar",
            departureLabel = "Flexible pickup day",
            arrivalLabel = "Daily rental estimate",
            durationLabel = "Per day",
            travelClassOrVehicle = "Hatchback",
            capacityLabel = "Up to 4 passengers",
            estimatedFareMinor = 220000L,
            policySummary = "Fuel, security deposit, and license checks apply in real rentals.",
            routeSummary = "Self-drive estimate (sample)."
        ),
        TransportOption(
            id = "tr_oth_1",
            mode = TransportMode.OTHER,
            providerName = "Sample Ferry",
            title = "Alleppey Backwater Boat Transfer (Sample)",
            source = "Alappuzha",
            destination = "Vembanad",
            departureLabel = "Illustrative morning slot",
            arrivalLabel = "Estimated ~2h 00m",
            durationLabel = "~2h 00m",
            travelClassOrVehicle = "Shared Ferry",
            capacityLabel = "Per passenger",
            estimatedFareMinor = 45000L,
            policySummary = "Illustrative local waterway estimate.",
            routeSummary = "Backwater canal route (sample)."
        )
    )
}
