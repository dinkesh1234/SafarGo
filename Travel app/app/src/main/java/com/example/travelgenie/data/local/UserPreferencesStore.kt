package com.example.travelgenie.data.local

import android.content.Context
import android.content.SharedPreferences
import com.example.travelgenie.data.model.AppThemeMode
import com.example.travelgenie.data.model.UserProfile
import java.io.File

/**
 * Local persistence abstraction for non-sensitive UI/session preferences and per-user
 * offline profile cache. Passwords, tokens, and secrets must never be stored here.
 */
interface PreferencesStore {
    fun getThemeMode(): AppThemeMode
    fun setThemeMode(mode: AppThemeMode)
    fun isOnboardingCompleted(): Boolean
    fun setOnboardingCompleted(completed: Boolean)
    fun saveUserProfile(uid: String, profile: UserProfile)
    fun loadUserProfile(uid: String, fallbackEmail: String = "", fallbackName: String = ""): UserProfile?
    fun getAvatarPath(uid: String): String?
    fun setAvatarPath(uid: String, path: String?)
    fun getSavedDestinationIds(uid: String): Set<String>
    fun setSavedDestinationIds(uid: String, ids: Set<String>)
    fun getSavedPackageIds(uid: String): Set<String>
    fun setSavedPackageIds(uid: String, ids: Set<String>)
    fun getRecentlyViewedDestinationIds(uid: String): List<String>
    fun pushRecentlyViewedDestinationId(uid: String, destId: String)
    fun getRecentSearches(uid: String): List<String>
    fun pushRecentSearch(uid: String, query: String)
    fun clearRecentSearches(uid: String)
    fun clearUserData(uid: String)
}

class SharedPreferencesStore(
    context: Context
) : PreferencesStore {

    private val prefs: SharedPreferences =
        context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    override fun getThemeMode(): AppThemeMode {
        val raw = prefs.getString(KEY_THEME_MODE, AppThemeMode.SYSTEM.name)
        return AppThemeMode.values().firstOrNull { it.name == raw } ?: AppThemeMode.SYSTEM
    }

    override fun setThemeMode(mode: AppThemeMode) {
        prefs.edit().putString(KEY_THEME_MODE, mode.name).apply()
    }

    override fun isOnboardingCompleted(): Boolean =
        prefs.getBoolean(KEY_ONBOARDING_DONE, false)

    override fun setOnboardingCompleted(completed: Boolean) {
        prefs.edit().putBoolean(KEY_ONBOARDING_DONE, completed).apply()
    }

    override fun saveUserProfile(uid: String, profile: UserProfile) {
        if (uid.isBlank()) return
        val prefix = userPrefix(uid)
        prefs.edit()
            .putString("${prefix}name", profile.name)
            .putString("${prefix}email", profile.email)
            .putString("${prefix}phone", profile.phoneNumber)
            .putString("${prefix}homeCity", profile.homeCity)
            .putString("${prefix}travelStyle", profile.travelStyle)
            .putString("${prefix}language", profile.language)
            .putString("${prefix}currency", profile.preferredCurrency)
            .putString("${prefix}bio", profile.bio)
            .putBoolean("${prefix}notifications", profile.notificationsEnabled)
            .putBoolean("${prefix}locationSharing", profile.locationSharingEnabled)
            .putBoolean("${prefix}privacyConsent", profile.privacyConsentAccepted)
            .putBoolean("${prefix}analyticsOptIn", profile.analyticsOptIn)
            .putString("${prefix}themeMode", profile.themeMode.name)
            .putLong("${prefix}updatedAtMs", profile.updatedAtMs)
            .putBoolean("${prefix}hasProfile", true)
            .apply()
        setThemeMode(profile.themeMode)
    }

    override fun loadUserProfile(
        uid: String,
        fallbackEmail: String,
        fallbackName: String
    ): UserProfile? {
        if (uid.isBlank()) return null
        val prefix = userPrefix(uid)
        if (!prefs.getBoolean("${prefix}hasProfile", false)) return null
        val themeRaw = prefs.getString("${prefix}themeMode", getThemeMode().name)
        val themeMode = AppThemeMode.values().firstOrNull { it.name == themeRaw } ?: getThemeMode()
        return UserProfile(
            name = prefs.getString("${prefix}name", null).orEmpty().ifBlank { fallbackName.ifBlank { "SafarGo Traveler" } },
            email = prefs.getString("${prefix}email", null).orEmpty().ifBlank { fallbackEmail },
            homeCity = prefs.getString("${prefix}homeCity", null).orEmpty().ifBlank { "Mumbai, India" },
            travelStyle = prefs.getString("${prefix}travelStyle", null).orEmpty().ifBlank { "Culture & Scenic Rail" },
            language = prefs.getString("${prefix}language", null).orEmpty().ifBlank { "English" },
            notificationsEnabled = prefs.getBoolean("${prefix}notifications", true),
            locationSharingEnabled = prefs.getBoolean("${prefix}locationSharing", false),
            themeMode = themeMode,
            phoneNumber = prefs.getString("${prefix}phone", "").orEmpty(),
            bio = prefs.getString("${prefix}bio", "").orEmpty(),
            preferredCurrency = prefs.getString("${prefix}currency", "INR").orEmpty().ifBlank { "INR" },
            photoLocalPath = getAvatarPath(uid),
            privacyConsentAccepted = prefs.getBoolean("${prefix}privacyConsent", false),
            analyticsOptIn = prefs.getBoolean("${prefix}analyticsOptIn", false),
            updatedAtMs = prefs.getLong("${prefix}updatedAtMs", 0L)
        )
    }

    override fun getAvatarPath(uid: String): String? {
        if (uid.isBlank()) return null
        val path = prefs.getString("${userPrefix(uid)}avatarPath", null) ?: return null
        return path.takeIf { File(it).isFile }
    }

    override fun setAvatarPath(uid: String, path: String?) {
        if (uid.isBlank()) return
        val key = "${userPrefix(uid)}avatarPath"
        val oldPath = prefs.getString(key, null)
        if (oldPath != null && oldPath != path) {
            runCatching { File(oldPath).delete() }
        }
        val editor = prefs.edit()
        if (path.isNullOrBlank()) {
            editor.remove(key)
        } else {
            editor.putString(key, path)
        }
        editor.apply()
    }

    override fun getSavedDestinationIds(uid: String): Set<String> =
        prefs.getStringSet("${userPrefix(uid)}savedDests", emptySet())?.toSet().orEmpty()

    override fun setSavedDestinationIds(uid: String, ids: Set<String>) {
        if (uid.isBlank()) return
        prefs.edit().putStringSet("${userPrefix(uid)}savedDests", ids.toSet()).apply()
    }

    override fun getSavedPackageIds(uid: String): Set<String> =
        prefs.getStringSet("${userPrefix(uid)}savedPkgs", emptySet())?.toSet().orEmpty()

    override fun setSavedPackageIds(uid: String, ids: Set<String>) {
        if (uid.isBlank()) return
        prefs.edit().putStringSet("${userPrefix(uid)}savedPkgs", ids.toSet()).apply()
    }

    override fun getRecentlyViewedDestinationIds(uid: String): List<String> =
        readOrderedList("${userPrefix(uid)}recentDests")

    override fun pushRecentlyViewedDestinationId(uid: String, destId: String) {
        if (uid.isBlank() || destId.isBlank()) return
        pushOrderedList("${userPrefix(uid)}recentDests", destId.trim(), MAX_RECENT_ITEMS)
    }

    override fun getRecentSearches(uid: String): List<String> =
        readOrderedList("${userPrefix(uid)}recentSearches")

    override fun pushRecentSearch(uid: String, query: String) {
        val clean = query.trim()
        if (uid.isBlank() || clean.length < 2) return
        pushOrderedList("${userPrefix(uid)}recentSearches", clean.take(60), MAX_RECENT_SEARCHES)
    }

    override fun clearRecentSearches(uid: String) {
        if (uid.isBlank()) return
        prefs.edit().remove("${userPrefix(uid)}recentSearches").apply()
    }

    private fun readOrderedList(key: String): List<String> {
        val raw = prefs.getString(key, "").orEmpty()
        if (raw.isBlank()) return emptyList()
        return raw.split(LIST_DELIMITER).map { it.trim() }.filter { it.isNotEmpty() }
    }

    private fun pushOrderedList(key: String, item: String, maxSize: Int) {
        val current = readOrderedList(key).filterNot { it.equals(item, ignoreCase = true) }
        val updated = (listOf(item) + current).take(maxSize)
        prefs.edit().putString(key, updated.joinToString(LIST_DELIMITER)).apply()
    }

    override fun clearUserData(uid: String) {
        if (uid.isBlank()) return
        val prefix = userPrefix(uid)
        val avatarPath = prefs.getString("${prefix}avatarPath", null)
        if (!avatarPath.isNullOrBlank()) {
            runCatching { File(avatarPath).delete() }
        }
        val editor = prefs.edit()
        prefs.all.keys.filter { it.startsWith(prefix) }.forEach { editor.remove(it) }
        editor.apply()
    }

    private fun userPrefix(uid: String): String = "user_${uid}_"

    companion object {
        private const val PREFS_NAME = "safargo_prefs"
        private const val KEY_THEME_MODE = "global_theme_mode"
        private const val KEY_ONBOARDING_DONE = "global_onboarding_completed"
        private const val LIST_DELIMITER = "\u001F"
        private const val MAX_RECENT_ITEMS = 10
        private const val MAX_RECENT_SEARCHES = 8
    }
}
