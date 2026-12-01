import { FirebaseApp, FirebaseOptions, getApp, getApps, initializeApp } from "firebase/app";
import { Auth, getAuth } from "firebase/auth";
import { Firestore, getFirestore } from "firebase/firestore";

export const DEFAULT_FIREBASE_PROJECT_ID = "safargo-e3610";

const env = import.meta.env;

export const firebaseConfig: FirebaseOptions = {
  apiKey: (env.VITE_FIREBASE_API_KEY || "").trim(),
  authDomain: (env.VITE_FIREBASE_AUTH_DOMAIN || `${DEFAULT_FIREBASE_PROJECT_ID}.firebaseapp.com`).trim(),
  projectId: (env.VITE_FIREBASE_PROJECT_ID || DEFAULT_FIREBASE_PROJECT_ID).trim(),
  storageBucket: (env.VITE_FIREBASE_STORAGE_BUCKET || `${DEFAULT_FIREBASE_PROJECT_ID}.firebasestorage.app`).trim(),
  messagingSenderId: (env.VITE_FIREBASE_MESSAGING_SENDER_ID || "").trim(),
  appId: (env.VITE_FIREBASE_APP_ID || "").trim(),
};

/**
 * Returns true when required Firebase Web SDK environment variables are present.
 */
export function isFirebaseConfigured(): boolean {
  return Boolean(firebaseConfig.apiKey && firebaseConfig.projectId && firebaseConfig.appId);
}

/**
 * Returns the singleton FirebaseApp instance, initializing it on first call.
 * Throws if required Firebase Web SDK configuration is missing.
 */
export function getFirebaseApp(): FirebaseApp {
  if (getApps().length > 0) {
    return getApp();
  }

  if (!isFirebaseConfigured()) {
    throw new Error(
      "Firebase Web SDK is not configured. Set VITE_FIREBASE_API_KEY, VITE_FIREBASE_PROJECT_ID, and VITE_FIREBASE_APP_ID in .env."
    );
  }

  return initializeApp(firebaseConfig);
}

/**
 * Returns the Firebase Auth instance for the configured SafarGo app.
 */
export function getFirebaseAuth(): Auth {
  return getAuth(getFirebaseApp());
}

/**
 * Returns the Cloud Firestore instance for the configured SafarGo app.
 */
export function getFirebaseDb(): Firestore {
  return getFirestore(getFirebaseApp());
}
