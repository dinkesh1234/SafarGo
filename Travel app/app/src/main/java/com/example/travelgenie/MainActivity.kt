package com.example.travelgenie

import android.graphics.Typeface
import android.os.Bundle
import android.view.View
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.fragment.app.Fragment
import com.example.travelgenie.data.local.SharedPreferencesStore
import com.example.travelgenie.data.booking.TransportMode
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.PackageCategory
import com.example.travelgenie.ui.assistant.AiAssistantFragment
import com.example.travelgenie.ui.auth.AuthFlowFragment
import com.example.travelgenie.ui.bookings.BookingsFragment
import com.example.travelgenie.ui.bookings.HotelsFragment
import com.example.travelgenie.ui.bookings.TransportFragment
import com.example.travelgenie.ui.budget.BudgetFragment
import com.example.travelgenie.ui.explore.DestinationDetailFragment
import com.example.travelgenie.ui.explore.ExploreFragment
import com.example.travelgenie.ui.group.GroupTravelFragment
import com.example.travelgenie.ui.home.HomeFragment
import com.example.travelgenie.ui.maps.MapsFragment
import com.example.travelgenie.ui.notifications.NotificationsFragment
import com.example.travelgenie.ui.packages.PackageDetailFragment
import com.example.travelgenie.ui.packages.PackageListFragment
import com.example.travelgenie.ui.packages.PackagesFragment
import com.example.travelgenie.ui.profile.ProfileFragment
import com.example.travelgenie.ui.profile.SettingsFragment
import com.example.travelgenie.ui.safety.SafetyFragment
import com.example.travelgenie.ui.trips.TripDetailFragment
import com.example.travelgenie.ui.trips.TripsFragment
import com.example.travelgenie.ui.viewmodel.SafarGoViewModel
import com.example.travelgenie.util.AnimationUtils

enum class SafarGoTab {
    HOME,
    EXPLORE,
    TRIPS,
    BOOKINGS,
    PROFILE
}

interface SafarGoNavigator {
    fun openTab(tab: SafarGoTab)
    fun openDestinationDetail(destinationId: String)
    fun openPackages(category: PackageCategory? = null)
    fun openPackageDetail(packageId: String)
    fun openHotels()
    fun openTransport(mode: TransportMode? = null)
    fun openTripDetail(tripId: String)
    fun openGroupTravel()
    fun openBudget()
    fun openAiAssistant()
    fun openMaps()
    fun openSafety()
    fun openNotifications()
    fun openSettings()
    fun navigateBack()
}

class MainActivity : AppCompatActivity(), SafarGoNavigator {

    private val viewModel: SafarGoViewModel by viewModels()

    private lateinit var bottomNavContainer: LinearLayout
    private lateinit var navItems: List<Triple<SafarGoTab, LinearLayout, Pair<ImageView, TextView>>>
    private var activeTab: SafarGoTab = SafarGoTab.HOME

    override fun onCreate(savedInstanceState: Bundle?) {
        val prefsStore = SharedPreferencesStore(this)
        val initialMode = when (prefsStore.getThemeMode()) {
            AppThemeMode.LIGHT -> AppCompatDelegate.MODE_NIGHT_NO
            AppThemeMode.DARK -> AppCompatDelegate.MODE_NIGHT_YES
            AppThemeMode.SYSTEM -> AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM
        }
        AppCompatDelegate.setDefaultNightMode(initialMode)

        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)

        viewModel.attachPreferencesStore(prefsStore)
        bindNavViews()
        setupEdgeToEdge()
        observeAuthAndTheme()

        if (savedInstanceState == null) {
            supportFragmentManager.beginTransaction()
                .replace(R.id.fragmentContainer, AuthFlowFragment())
                .commit()
        }
    }

    private fun bindNavViews() {
        bottomNavContainer = findViewById(R.id.bottomNavContainer)
        navItems = listOf(
            Triple(
                SafarGoTab.HOME,
                findViewById(R.id.navHome),
                Pair(findViewById(R.id.ivNavHome), findViewById(R.id.tvNavHome))
            ),
            Triple(
                SafarGoTab.EXPLORE,
                findViewById(R.id.navExplore),
                Pair(findViewById(R.id.ivNavExplore), findViewById(R.id.tvNavExplore))
            ),
            Triple(
                SafarGoTab.TRIPS,
                findViewById(R.id.navTrips),
                Pair(findViewById(R.id.ivNavTrips), findViewById(R.id.tvNavTrips))
            ),
            Triple(
                SafarGoTab.BOOKINGS,
                findViewById(R.id.navBookings),
                Pair(findViewById(R.id.ivNavBookings), findViewById(R.id.tvNavBookings))
            ),
            Triple(
                SafarGoTab.PROFILE,
                findViewById(R.id.navProfile),
                Pair(findViewById(R.id.ivNavProfile), findViewById(R.id.tvNavProfile))
            )
        )

        navItems.forEach { (tab, container, _) ->
            AnimationUtils.applyTouchSpringEffect(container)
            container.setOnClickListener { openTab(tab) }
        }
    }

    private fun setupEdgeToEdge() {
        val root = findViewById<View>(R.id.rootContainer)
        val baseMarginBottom = (14 * resources.displayMetrics.density).toInt()
        ViewCompat.setOnApplyWindowInsetsListener(root) { _, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            root.setPadding(bars.left, bars.top, bars.right, 0)
            val lp = bottomNavContainer.layoutParams as androidx.constraintlayout.widget.ConstraintLayout.LayoutParams
            lp.bottomMargin = baseMarginBottom + bars.bottom
            bottomNavContainer.layoutParams = lp
            insets
        }
    }

    private fun observeAuthAndTheme() {
        val syncNavigationForAuth = {
            val authed = viewModel.isAuthenticated.value == true
            val pendingFlow = viewModel.authFlowPending.value == true
            val isRootTab = supportFragmentManager.backStackEntryCount == 0
            if (authed && !pendingFlow) {
                bottomNavContainer.visibility = if (isRootTab) View.VISIBLE else View.GONE
                val current = supportFragmentManager.findFragmentById(R.id.fragmentContainer)
                if (current is AuthFlowFragment) {
                    openTab(SafarGoTab.HOME)
                }
            } else {
                bottomNavContainer.visibility = View.GONE
                if (!authed) {
                    val current = supportFragmentManager.findFragmentById(R.id.fragmentContainer)
                    if (current !is AuthFlowFragment) {
                        supportFragmentManager.popBackStack(null, androidx.fragment.app.FragmentManager.POP_BACK_STACK_INCLUSIVE)
                        supportFragmentManager.beginTransaction()
                            .replace(R.id.fragmentContainer, AuthFlowFragment())
                            .commit()
                    }
                }
            }
        }
        viewModel.isAuthenticated.observe(this) { syncNavigationForAuth() }
        viewModel.authFlowPending.observe(this) { syncNavigationForAuth() }

        viewModel.profile.observe(this) { profile ->
            val targetMode = when (profile.themeMode) {
                AppThemeMode.LIGHT -> AppCompatDelegate.MODE_NIGHT_NO
                AppThemeMode.DARK -> AppCompatDelegate.MODE_NIGHT_YES
                AppThemeMode.SYSTEM -> AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM
            }
            if (AppCompatDelegate.getDefaultNightMode() != targetMode) {
                AppCompatDelegate.setDefaultNightMode(targetMode)
            }
        }

        supportFragmentManager.addOnBackStackChangedListener {
            val authed = viewModel.isAuthenticated.value == true
            val pendingFlow = viewModel.authFlowPending.value == true
            val isRootTab = supportFragmentManager.backStackEntryCount == 0
            bottomNavContainer.visibility = if (authed && !pendingFlow && isRootTab) View.VISIBLE else View.GONE
        }
    }

    override fun openTab(tab: SafarGoTab) {
        activeTab = tab
        updateNavSelection(tab)
        supportFragmentManager.popBackStack(null, androidx.fragment.app.FragmentManager.POP_BACK_STACK_INCLUSIVE)
        val fragment: Fragment = when (tab) {
            SafarGoTab.HOME -> HomeFragment()
            SafarGoTab.EXPLORE -> ExploreFragment()
            SafarGoTab.TRIPS -> TripsFragment()
            SafarGoTab.BOOKINGS -> BookingsFragment()
            SafarGoTab.PROFILE -> ProfileFragment()
        }
        supportFragmentManager.beginTransaction()
            .setCustomAnimations(R.anim.fade_in, android.R.anim.fade_out)
            .replace(R.id.fragmentContainer, fragment)
            .commit()
    }

    private fun pushSecondary(fragment: Fragment) {
        bottomNavContainer.visibility = View.GONE
        supportFragmentManager.beginTransaction()
            .setCustomAnimations(
                R.anim.slide_in_bottom,
                android.R.anim.fade_out,
                R.anim.fade_in,
                android.R.anim.fade_out
            )
            .replace(R.id.fragmentContainer, fragment)
            .addToBackStack(null)
            .commit()
    }

    override fun openDestinationDetail(destinationId: String) {
        viewModel.selectDestination(destinationId)
        pushSecondary(DestinationDetailFragment())
    }

    override fun openPackages(category: PackageCategory?) {
        viewModel.selectPackageCategory(category)
        if (category == null) {
            pushSecondary(PackagesFragment())
        } else {
            pushSecondary(PackageListFragment())
        }
    }

    override fun openPackageDetail(packageId: String) {
        viewModel.selectPackage(packageId)
        pushSecondary(PackageDetailFragment())
    }

    override fun openHotels() = pushSecondary(HotelsFragment())

    override fun openTransport(mode: TransportMode?) {
        viewModel.selectTransportMode(mode)
        pushSecondary(TransportFragment())
    }

    override fun openTripDetail(tripId: String) {
        viewModel.selectTrip(tripId)
        pushSecondary(TripDetailFragment())
    }

    override fun openGroupTravel() = pushSecondary(GroupTravelFragment())
    override fun openBudget() = pushSecondary(BudgetFragment())
    override fun openAiAssistant() = pushSecondary(AiAssistantFragment())
    override fun openMaps() = pushSecondary(MapsFragment())
    override fun openSafety() = pushSecondary(SafetyFragment())
    override fun openNotifications() = pushSecondary(NotificationsFragment())
    override fun openSettings() = pushSecondary(SettingsFragment())

    override fun navigateBack() {
        if (supportFragmentManager.backStackEntryCount > 0) {
            supportFragmentManager.popBackStack()
        } else {
            openTab(activeTab)
        }
    }

    private fun updateNavSelection(selected: SafarGoTab) {
        val secondaryColor = ContextCompat.getColor(this, R.color.text_secondary)
        navItems.forEach { (tab, container, views) ->
            val (icon, label) = views
            if (tab == selected) {
                container.setBackgroundResource(R.drawable.bg_nav_pill_active)
                icon.setColorFilter(ContextCompat.getColor(this, R.color.white))
                label.setTextColor(ContextCompat.getColor(this, R.color.white))
                label.typeface = Typeface.DEFAULT_BOLD
                AnimationUtils.scaleInSpring(container)
            } else {
                container.background = null
                icon.setColorFilter(secondaryColor)
                label.setTextColor(secondaryColor)
                label.typeface = Typeface.DEFAULT
            }
        }
    }
}
