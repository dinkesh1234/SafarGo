package com.example.travelgenie.data.repository

import com.google.firebase.FirebaseNetworkException
import com.google.firebase.auth.EmailAuthProvider
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseAuthException
import com.google.firebase.auth.FirebaseUser
import com.google.firebase.auth.UserProfileChangeRequest

data class AuthUser(
    val uid: String,
    val email: String,
    val displayName: String,
    val isEmailVerified: Boolean
)

interface AuthRepository {
    fun getCurrentUser(): AuthUser?
    fun addAuthStateListener(onAuthStateChanged: (AuthUser?) -> Unit): () -> Unit
    fun signIn(
        email: String,
        password: String,
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    )

    fun signUp(
        fullName: String,
        email: String,
        password: String,
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    )

    fun sendPasswordReset(
        email: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun sendEmailVerification(
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun reloadCurrentUser(
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    )

    fun updateDisplayName(
        displayName: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun reauthenticateAndUpdatePassword(
        currentPassword: String,
        newPassword: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun deleteAccount(
        currentPassword: String?,
        beforeDelete: ((uid: String, onReady: () -> Unit) -> Unit)? = null,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    )

    fun signOut()
}

class FirebaseAuthRepository(
    private val auth: FirebaseAuth = FirebaseAuth.getInstance()
) : AuthRepository {

    override fun getCurrentUser(): AuthUser? = auth.currentUser?.toAuthUser()

    override fun addAuthStateListener(onAuthStateChanged: (AuthUser?) -> Unit): () -> Unit {
        val listener = FirebaseAuth.AuthStateListener { firebaseAuth ->
            onAuthStateChanged(firebaseAuth.currentUser?.toAuthUser())
        }
        auth.addAuthStateListener(listener)
        return { auth.removeAuthStateListener(listener) }
    }

    override fun signIn(
        email: String,
        password: String,
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    ) {
        val cleanEmail = email.trim()
        auth.signInWithEmailAndPassword(cleanEmail, password)
            .addOnSuccessListener { result ->
                val user = result.user?.toAuthUser()
                if (user != null) {
                    onSuccess(user)
                } else {
                    onError("Sign in succeeded, but user session could not be loaded.")
                }
            }
            .addOnFailureListener { error ->
                onError(mapAuthErrorMessage(error))
            }
    }

    override fun signUp(
        fullName: String,
        email: String,
        password: String,
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    ) {
        val cleanName = fullName.trim()
        val cleanEmail = email.trim()
        auth.createUserWithEmailAndPassword(cleanEmail, password)
            .addOnSuccessListener { result ->
                val firebaseUser = result.user
                if (firebaseUser == null) {
                    onError("Account was created, but user session could not be loaded.")
                    return@addOnSuccessListener
                }
                if (cleanName.isNotEmpty()) {
                    val profileUpdate = UserProfileChangeRequest.Builder()
                        .setDisplayName(cleanName)
                        .build()
                    firebaseUser.updateProfile(profileUpdate)
                        .addOnCompleteListener {
                            onSuccess(
                                firebaseUser.toAuthUser().copy(displayName = cleanName)
                            )
                        }
                } else {
                    onSuccess(firebaseUser.toAuthUser())
                }
            }
            .addOnFailureListener { error ->
                onError(mapAuthErrorMessage(error))
            }
    }

    override fun sendPasswordReset(
        email: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        auth.sendPasswordResetEmail(email.trim())
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
    }

    override fun sendEmailVerification(
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) {
            onError("No signed-in user found.")
            return
        }
        user.sendEmailVerification()
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
    }

    override fun reloadCurrentUser(
        onSuccess: (AuthUser) -> Unit,
        onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) {
            onError("No signed-in user found.")
            return
        }
        user.reload()
            .addOnSuccessListener {
                val refreshed = auth.currentUser?.toAuthUser()
                if (refreshed != null) {
                    onSuccess(refreshed)
                } else {
                    onError("Session expired. Please sign in again.")
                }
            }
            .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
    }

    override fun updateDisplayName(
        displayName: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) {
            onError("No signed-in user found.")
            return
        }
        val cleanName = displayName.trim()
        if (cleanName.length < 2) {
            onError("Name must be at least 2 characters.")
            return
        }
        val request = UserProfileChangeRequest.Builder()
            .setDisplayName(cleanName)
            .build()
        user.updateProfile(request)
            .addOnSuccessListener { onSuccess() }
            .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
    }

    override fun reauthenticateAndUpdatePassword(
        currentPassword: String,
        newPassword: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        val email = user?.email
        if (user == null || email.isNullOrBlank()) {
            onError("No email-authenticated user session found.")
            return
        }
        if (newPassword.length < 6) {
            onError("New password must be at least 6 characters.")
            return
        }
        val credential = EmailAuthProvider.getCredential(email, currentPassword)
        user.reauthenticate(credential)
            .addOnSuccessListener {
                user.updatePassword(newPassword)
                    .addOnSuccessListener { onSuccess() }
                    .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
            }
            .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
    }

    override fun deleteAccount(
        currentPassword: String?,
        beforeDelete: ((uid: String, onReady: () -> Unit) -> Unit)?,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) {
            onError("No signed-in user found.")
            return
        }
        val performDelete = {
            val uid = user.uid
            val finalize = {
                user.delete()
                    .addOnSuccessListener {
                        auth.signOut()
                        onSuccess()
                    }
                    .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
            }
            if (beforeDelete != null) {
                beforeDelete(uid) { finalize() }
            } else {
                finalize()
            }
        }
        val email = user.email
        if (!currentPassword.isNullOrBlank() && !email.isNullOrBlank()) {
            val credential = EmailAuthProvider.getCredential(email, currentPassword)
            user.reauthenticate(credential)
                .addOnSuccessListener { performDelete() }
                .addOnFailureListener { error -> onError(mapAuthErrorMessage(error)) }
        } else {
            performDelete()
        }
    }

    override fun signOut() {
        auth.signOut()
    }

    private fun FirebaseUser.toAuthUser(): AuthUser = AuthUser(
        uid = uid,
        email = email.orEmpty(),
        displayName = displayName.orEmpty(),
        isEmailVerified = isEmailVerified
    )

    companion object {
        private val EMAIL_REGEX = Regex("^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$")
        private val PHONE_REGEX = Regex("^\\+?[1-9]\\d{6,14}$")

        fun isValidEmail(email: String): Boolean = EMAIL_REGEX.matches(email.trim())

        fun isValidPhone(phone: String): Boolean {
            val trimmed = phone.trim()
            return trimmed.isEmpty() || PHONE_REGEX.matches(trimmed)
        }

        fun mapAuthErrorMessage(error: Throwable?): String {
            if (error is FirebaseNetworkException) {
                return "Network error. Please check your internet connection and try again."
            }
            if (error is FirebaseAuthException) {
                return mapAuthErrorCode(error.errorCode)
            }
            val msg = error?.message.orEmpty()
            return if (msg.isBlank()) {
                "Authentication failed. Please try again."
            } else {
                msg
            }
        }

        fun mapAuthErrorCode(errorCode: String?): String {
            return when (errorCode) {
                "ERROR_INVALID_EMAIL" -> "Please enter a valid email address."
                "ERROR_WRONG_PASSWORD", "ERROR_INVALID_CREDENTIAL", "ERROR_INVALID_LOGIN_CREDENTIALS" ->
                    "Incorrect email or password. Please try again."
                "ERROR_USER_NOT_FOUND" -> "No account found with this email address."
                "ERROR_USER_DISABLED" -> "This account has been disabled."
                "ERROR_EMAIL_ALREADY_IN_USE" -> "An account already exists with this email address."
                "ERROR_CREDENTIAL_ALREADY_IN_USE" -> "This credential is already linked to another account."
                "ERROR_WEAK_PASSWORD" -> "Password is too weak. Use at least 6 characters."
                "ERROR_TOO_MANY_REQUESTS" -> "Too many attempts. Please wait a moment and try again."
                "ERROR_REQUIRES_RECENT_LOGIN" ->
                    "For security, please enter your current password to continue."
                "ERROR_OPERATION_NOT_ALLOWED" ->
                    "This sign-in method is not enabled in Firebase Console yet."
                "ERROR_NETWORK_REQUEST_FAILED" ->
                    "Network error. Please check your internet connection."
                else -> "Authentication failed. Please try again."
            }
        }
    }
}
