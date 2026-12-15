import { FirebaseError } from 'firebase/app';
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signOut,
  User,
} from 'firebase/auth';
import {
  collection,
  doc,
  getDoc,
  getDocs,
  limit,
  orderBy,
  query,
  where,
} from 'firebase/firestore';
import {
  getFirebaseAuth,
  getFirebaseDb,
  isFirebaseConfigured,
} from '../lib/firebase';
import { Trip, UserProfile } from '../types';

type AuthErrorContext = 'signin' | 'signout' | 'session';

const AUTH_ERROR_MESSAGES: Record<string, string> = {
  'auth/invalid-credential': 'Invalid email or password. Please try again.',
  'auth/wrong-password': 'Invalid email or password. Please try again.',
  'auth/user-not-found': 'No account was found with that email address.',
  'auth/invalid-email': 'Please enter a valid email address.',
  'auth/user-disabled': 'This account has been disabled. Please contact support.',
  'auth/too-many-requests': 'Too many attempts. Please wait a few minutes before trying again.',
  'auth/network-request-failed': 'Network error. Please check your connection and try again.',
  'auth/operation-not-allowed': 'Email/password sign-in is not enabled for this project.',
  'auth/configuration-not-found': 'Authentication is not configured for this Firebase project.',
};

/**
 * Maps Firebase Auth errors to clear user-facing messages and logs non-sensitive diagnostics in dev.
 */
export function getFriendlyAuthErrorMessage(
  err: unknown,
  context: AuthErrorContext
): string {
  const code = err instanceof FirebaseError ? err.code : undefined;

  if (import.meta.env.DEV) {
    console.error('[SafarGo Auth]', { context, code: code ?? 'unknown' });
  }

  if (code && AUTH_ERROR_MESSAGES[code]) {
    return AUTH_ERROR_MESSAGES[code];
  }

  if (context === 'signin') {
    return 'Unable to sign in right now. Please check your details and try again.';
  }
  if (context === 'signout') {
    return 'Unable to sign out right now. Please try again.';
  }
  return 'Authentication session error. Please refresh or sign in again.';
}

/**
 * Subscribes to Firebase Authentication state changes.
 * Returns an unsubscribe callback (no-op if Firebase is not configured).
 */
export function subscribeToAuthState(
  onUserChange: (user: User | null) => void,
  onError?: (message: string) => void
): () => void {
  if (!isFirebaseConfigured()) {
    onUserChange(null);
    return () => undefined;
  }

  try {
    const auth = getFirebaseAuth();
    return onAuthStateChanged(
      auth,
      (user) => onUserChange(user),
      (err) => {
        if (onError) {
          onError(getFriendlyAuthErrorMessage(err, 'session'));
        }
      }
    );
  } catch (err) {
    if (onError) {
      onError(getFriendlyAuthErrorMessage(err, 'session'));
    }
    onUserChange(null);
    return () => undefined;
  }
}

/**
 * Signs in an existing traveler with email and password.
 */
export async function signInWithEmail(email: string, password: string): Promise<User> {
  if (!isFirebaseConfigured()) {
    throw new Error('Firebase Web SDK is not configured.');
  }
  const credential = await signInWithEmailAndPassword(getFirebaseAuth(), email.trim(), password);
  return credential.user;
}

/**
 * Signs out the currently authenticated traveler.
 */
export async function signOutTraveler(): Promise<void> {
  if (!isFirebaseConfigured()) {
    return;
  }
  await signOut(getFirebaseAuth());
}

/**
 * Fetches the authenticated user's profile from Firestore `users/{uid}`.
 * Returns null if the profile document does not exist yet.
 */
export async function fetchUserProfile(uid: string): Promise<UserProfile | null> {
  if (!isFirebaseConfigured()) {
    throw new Error('Firebase Web SDK is not configured.');
  }
  const profileSnap = await getDoc(doc(getFirebaseDb(), 'users', uid));
  if (!profileSnap.exists()) {
    return null;
  }
  return profileSnap.data() as UserProfile;
}

const ISO_DATE_REGEX = /^\d{4}-\d{2}-\d{2}$/;

function getLocalIsoDate(date = new Date()): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function isValidIsoDate(value: unknown): value is string {
  if (typeof value !== 'string' || !ISO_DATE_REGEX.test(value)) {
    return false;
  }
  const [y, m, d] = value.split('-').map(Number);
  const parsed = new Date(Date.UTC(y, m - 1, d));
  return (
    parsed.getUTCFullYear() === y &&
    parsed.getUTCMonth() === m - 1 &&
    parsed.getUTCDate() === d
  );
}

/**
 * Maps Firestore trips query errors to understandable user-facing messages.
 */
export function getFriendlyTripsErrorMessage(err: unknown): string {
  const code = err instanceof FirebaseError ? err.code : undefined;
  if (import.meta.env.DEV) {
    console.error('[SafarGo Trips]', { code: code ?? 'unknown' });
  }
  if (code === 'failed-precondition') {
    return 'Upcoming trips query requires Firestore indexes that are not deployed yet.';
  }
  if (code === 'permission-denied') {
    return 'You do not have permission to view these trips.';
  }
  if (code === 'unavailable') {
    return 'Trips service is temporarily unavailable. Please check your connection.';
  }
  return 'Unable to load upcoming trips right now.';
}

/**
 * Fetches upcoming trips owned by or shared with the authenticated user.
 *
 * Uses the traveler's local calendar day (`YYYY-MM-DD`) for `endDate >= todayIso`
 * and orders by `endDate` ascending so trips ending soonest are prioritized within the limit,
 * then sorts the merged result by `startDate` ascending.
 *
 * Required composite indexes in `Database/firestore.indexes.json`:
 * 1. Collection `trips`: `ownerId` (ASCENDING) + `endDate` (ASCENDING)
 * 2. Collection `trips`: `participants` (CONTAINS) + `endDate` (ASCENDING)
 */
export async function fetchUpcomingTrips(uid: string): Promise<Trip[]> {
  if (!isFirebaseConfigured()) {
    throw new Error('Firebase Web SDK is not configured.');
  }

  const db = getFirebaseDb();
  const tripsCollection = collection(db, 'trips');
  const todayIso = getLocalIsoDate();

  const [ownedSnap, participantSnap] = await Promise.all([
    getDocs(
      query(
        tripsCollection,
        where('ownerId', '==', uid),
        where('endDate', '>=', todayIso),
        orderBy('endDate', 'asc'),
        limit(50)
      )
    ),
    getDocs(
      query(
        tripsCollection,
        where('participants', 'array-contains', uid),
        where('endDate', '>=', todayIso),
        orderBy('endDate', 'asc'),
        limit(50)
      )
    ),
  ]);

  const byId = new Map<string, Trip>();
  for (const snap of [...ownedSnap.docs, ...participantSnap.docs]) {
    const data = snap.data() as Partial<Trip>;
    if (
      typeof data.title !== 'string' ||
      !isValidIsoDate(data.startDate) ||
      !isValidIsoDate(data.endDate) ||
      data.endDate < todayIso
    ) {
      continue;
    }
    byId.set(snap.id, {
      id: snap.id,
      ownerId: typeof data.ownerId === 'string' ? data.ownerId : uid,
      title: data.title,
      description: typeof data.description === 'string' ? data.description : undefined,
      destination: typeof data.destination === 'string' ? data.destination : 'Destination TBD',
      startDate: data.startDate,
      endDate: data.endDate,
      visibility:
        data.visibility === 'public' || data.visibility === 'shared'
          ? data.visibility
          : 'private',
      participants: Array.isArray(data.participants) ? data.participants : [uid],
      createdAt: typeof data.createdAt === 'number' ? data.createdAt : undefined,
      updatedAt: typeof data.updatedAt === 'number' ? data.updatedAt : undefined,
    });
  }

  return Array.from(byId.values()).sort(
    (a, b) => a.startDate.localeCompare(b.startDate) || a.endDate.localeCompare(b.endDate)
  );
}
