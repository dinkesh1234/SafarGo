# SafarGo Android Application (Batches 1–5 Complete)

SafarGo is a Kotlin + XML/Views + MVVM Android travel companion integrated with Firebase Authentication and Cloud Firestore (Spark-plan compatible).

## Feature Inventory

### Batch 1 — Foundation, Authentication, Profile & Settings
- Firebase Auth email/password sign-in, registration, password reset, email verification, session restoration, re-authenticated password change, and logout.
- Honest account deletion flow: deletes Firebase Auth user, clears local per-UID cache/avatar, and redacts writable Firestore profile fields (`displayName`, `preferences`, `emergencyContacts`). Full server-side `users/{uid}` deletion requires Blaze Cloud Functions or admin cleanup.
- User profile view/edit, on-device profile photo storage, completion percentage, Firestore sync & offline cache.
- Settings: Light/Dark/System theme, language, preferred currency, notification & privacy consent toggles, Help/FAQ, About/Attributions, Terms, and Privacy Policy.

### Batch 2 — Home, Explore, Destination Details & Holiday Packages
- Personalized Home screen with quick-access toolkit, trending categories, clean Holiday Package covers, upcoming trip preview, rule-based preference recommendations (not AI), recently viewed & saved destinations.
- Explore screen with `RecyclerView` + `ListAdapter`/`DiffUtil`, pagination (`pageSize = 8`), 300 ms debounced search, recent searches, state/district/category/sort filters.
- Destination Details with overview, coordinates, typical visiting season only (no fabricated ratings/fees/hours/weather), `geo:` map directions, Share, Save, Add to My Trips, related destinations, and source attribution.
- Holiday Packages across all 7 categories (Spiritual, Adventure, Heritage, Beach, Nature & Wildlife, Hill Station, Family & Honeymoon) with clean cover+heading cards, day-wise itineraries, inclusions/exclusions, demo-estimate pricing, and demo booking requests.
- Bundled offline curated catalog (`IndiaTravelCatalog.kt`): 27 Indian destinations & 14 demo packages. Cover images are illustrative generated artwork (not live site photography).

### Batch 3 — Trip Management, History, Budget Planner & Expense Tracking
- Full trip CRUD, destination picker, YYYY-MM-DD date validation, travelers, currency, accommodation, transportation, reminders, draft trips, countdown, duplication, sharing, packing checklist, and day-wise itinerary reordering/deletion.
- Trip History & Reports with completed/cancelled filtering, search/sort, deterministic stats (destinations, travel days, spending grouped strictly **by currency**), monthly/yearly breakdown, shareable report, and Recreate Trip.
- Budget Planner (`MoneyMath.kt`) using exact integer minor units (`Long`): overall & category-wise allocations, utilization %, overspending warnings, and explicit currency-mismatch isolation.
- Expense Tracking with add/edit/delete, payment methods, shared/personal flag, thread-safe `idempotencyKey` deduplication, category bar chart, daily spending, group settlement summary, and formula-safe RFC 4180 CSV export.

### Batch 4 — Hotel & Transportation Booking (Request-Only Demo)
- Hotel discovery across 6 accommodation types (Hotel, Resort, Homestay, Villa, Hostel, Guesthouse), amenity/sort/saved filters, room categories, itemized minor-unit estimate review, map directions, trip linking, and demo request creation.
- Unified Transportation across all 6 modes (Flights, Trains, Buses, Cabs & Taxis, Car Rentals, Other), one-way/round-trip, passenger/vehicle pricing, itemized demo estimate review.
- Unified Bookings Center with search, category chips, Upcoming vs History tabs, shareable reference, cancellation requests (`requested_demo` → `cancellation_requested`), and sync status.
- Payment readiness models (`PaymentStatus`, `RefundStatus`, `PaymentVerificationGateway`) — **zero card/CVV/UPI PIN collection** and unpaid requests never distort actual expenses.

### Batch 5 — Group Travel, Notifications, Maps & Travel Safety
- Group Travel with member roles, shareable invite codes, group announcements, shared packing checklists, split reconciliation summary, and Firestore security rules on `/travel_groups/{groupId}`.
- Notification Center with unread filter, category chips, mark individual/all read, ID deduplication, preferences shortcut, and deep-link navigation.
- Maps & Locations with destination coordinates, Haversine straight-line distance calculator (explicitly distinguished from road/rail distance), search, consent toggle, and external `geo:` maps launcher (zero billing-dependent Maps SDK keys).
- Travel Safety with verified Government of India emergency helplines (`112`, `1363`, `100`, `108`, `101`, `1091`) via native `ACTION_DIAL`, personal emergency contacts, local safe check-in & simulated SOS log, and consent revocation.

## Build & Testing

Set `JAVA_HOME` to JDK 17 before running Gradle or the local Firebase emulator:

```powershell
$env:JAVA_HOME='C:\Program Files\Microsoft\jdk-17.0.21.103-hotspot'
$env:PATH="$env:JAVA_HOME\bin;$env:PATH"

# Android unit tests + debug APK
Set-Location 'd:\Mega-Project\Travel app'
.\gradlew.bat testDebugUnitTest assembleDebug --no-daemon

# Backend lint, build & unit tests
Set-Location 'd:\Mega-Project\Database\functions'
npm run lint; npm run build; npx vitest run --exclude test/firestoreRules.emulator.test.ts

# Firestore emulator security rules
Set-Location 'd:\Mega-Project\Database'
.\node_modules\.bin\firebase.cmd emulators:exec --only firestore "npm --prefix functions run test:rules"
```

## Firebase Collections & Security Rules
- `/users/{userId}` (owner read/create/limited update; `delete: false`)
  - `/favorites/{itemId}` (owner CRUD)
  - `/package_requests/{requestId}` (owner create/read, immutable, `requested_demo`, `isDemoEstimate: true`)
  - `/budgets/{tripId}` (owner CRUD, ISO currency, non-negative minor units)
  - `/expenses/{expenseId}` (owner CRUD, positive minor units, ISO currency, `idempotencyKey`)
  - `/booking_requests/{requestId}` (owner create/read, `delete: false`, strict `requested_demo` + `unpaid` + `totalMinor == subtotal + taxes + fees`, cancel-only transition)
- `/travel_groups/{groupId}` (member read/limited update, organizer create/update/delete)
- `/trips/{tripId}`, `/destinations/{destId}`, `/travel_packages/{packageId}`, `/bookings/{bookingId}`, `/notifications/{notifId}`, `/group_expenses/{expenseId}`, `/safety_checkins/{checkinId}`, `/live_locations/{userId}`

## Known Limitations & External Dependencies
- **Firebase Spark Plan:** Cloud Functions and Firebase Storage are unavailable without enabling Blaze billing. Profile photos stay on-device; base `users/{uid}` deletion, live FCM push sending, and trusted server-side payment verification require Blaze.
- **Google Sign-In:** Requires adding the Android debug/release SHA-1 fingerprint to Firebase Console so `google-services.json` includes `client_type: 1`.
- **Live Booking Providers:** Commercial hotel/flight/rail/bus inventory, real fares, seat availability, and confirmed reservations require authorized provider APIs and payment gateway webhooks.
- **AI Integration:** The SafarGo v3.0.0 travel dataset remains preserved separately inside `AI Data/` and is intentionally **not** uploaded into Firestore or bundled into the APK.
