import React, { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { User as FirebaseUser } from 'firebase/auth';
import { Header, DashboardSection } from './components/Header';
import { TravelerDashboard } from './components/TravelerDashboard';
import { Destination, Trip, UserProfile } from './types';
import { fetchPublishedDestinations } from './services/destinations';
import {
  fetchUpcomingTrips,
  fetchUserProfile,
  getFriendlyAuthErrorMessage,
  getFriendlyTripsErrorMessage,
  signOutTraveler,
  subscribeToAuthState,
} from './services/traveler';

const AuthModal = lazy(() =>
  import('./components/AuthModal').then((mod) => ({ default: mod.AuthModal }))
);

export const App: React.FC = () => {
  const [activeSection, setActiveSection] = useState<DashboardSection>('dashboard');
  const [authModalOpen, setAuthModalOpen] = useState(false);

  const [authUser, setAuthUser] = useState<FirebaseUser | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);
  const [signingOut, setSigningOut] = useState(false);

  const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [destinations, setDestinations] = useState<Destination[]>([]);
  const [destinationsLoading, setDestinationsLoading] = useState(true);
  const [destinationsError, setDestinationsError] = useState<string | null>(null);

  const [trips, setTrips] = useState<Trip[]>([]);
  const [tripsLoading, setTripsLoading] = useState(false);
  const [tripsError, setTripsError] = useState<string | null>(null);

  const isMountedRef = useRef(true);
  const activeUidRef = useRef<string | null>(null);
  const profileReqIdRef = useRef(0);
  const tripsReqIdRef = useRef(0);
  const destinationsReqIdRef = useRef(0);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const loadDestinations = useCallback(async () => {
    const reqId = ++destinationsReqIdRef.current;
    setDestinationsLoading(true);
    setDestinationsError(null);
    try {
      const items = await fetchPublishedDestinations();
      if (!isMountedRef.current || reqId !== destinationsReqIdRef.current) return;
      setDestinations(items);
    } catch (err) {
      if (!isMountedRef.current || reqId !== destinationsReqIdRef.current) return;
      setDestinations([]);
      setDestinationsError(
        err instanceof Error ? err.message : 'Unable to load destinations.'
      );
    } finally {
      if (isMountedRef.current && reqId === destinationsReqIdRef.current) {
        setDestinationsLoading(false);
      }
    }
  }, []);

  const loadTrips = useCallback(async (uid: string) => {
    const reqId = ++tripsReqIdRef.current;
    setTripsLoading(true);
    setTripsError(null);
    try {
      const items = await fetchUpcomingTrips(uid);
      if (
        !isMountedRef.current ||
        activeUidRef.current !== uid ||
        reqId !== tripsReqIdRef.current
      ) {
        return;
      }
      setTrips(items);
    } catch (err) {
      if (
        !isMountedRef.current ||
        activeUidRef.current !== uid ||
        reqId !== tripsReqIdRef.current
      ) {
        return;
      }
      setTrips([]);
      setTripsError(getFriendlyTripsErrorMessage(err));
    } finally {
      if (
        isMountedRef.current &&
        activeUidRef.current === uid &&
        reqId === tripsReqIdRef.current
      ) {
        setTripsLoading(false);
      }
    }
  }, []);

  const loadProfile = useCallback(async (uid: string) => {
    const reqId = ++profileReqIdRef.current;
    setProfileLoading(true);
    setProfileError(null);
    try {
      const profile = await fetchUserProfile(uid);
      if (
        !isMountedRef.current ||
        activeUidRef.current !== uid ||
        reqId !== profileReqIdRef.current
      ) {
        return;
      }
      setUserProfile(profile);
    } catch (err) {
      if (
        !isMountedRef.current ||
        activeUidRef.current !== uid ||
        reqId !== profileReqIdRef.current
      ) {
        return;
      }
      if (import.meta.env.DEV) {
        console.error('[SafarGo Profile]', err);
      }
      setUserProfile(null);
      setProfileError(err instanceof Error ? err.message : 'Unable to load traveler profile.');
    } finally {
      if (
        isMountedRef.current &&
        activeUidRef.current === uid &&
        reqId === profileReqIdRef.current
      ) {
        setProfileLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void loadDestinations();
  }, [loadDestinations]);

  useEffect(() => {
    const unsubscribe = subscribeToAuthState(
      (user) => {
        if (!isMountedRef.current) return;

        const nextUid = user?.uid ?? null;
        const uidChanged = activeUidRef.current !== nextUid;
        activeUidRef.current = nextUid;

        setAuthUser(user);
        setAuthLoading(false);
        setAuthError(null);

        if (uidChanged) {
          // Clear previous user's data immediately when switching accounts or signing out
          profileReqIdRef.current += 1;
          tripsReqIdRef.current += 1;
          setUserProfile(null);
          setProfileError(null);
          setProfileLoading(false);
          setTrips([]);
          setTripsError(null);
          setTripsLoading(false);
        }

        if (user) {
          void loadProfile(user.uid);
          void loadTrips(user.uid);
        }
      },
      (message) => {
        if (!isMountedRef.current) return;
        setAuthError(message);
        setAuthLoading(false);
      }
    );
    return unsubscribe;
  }, [loadProfile, loadTrips]);

  const handleSignOut = async () => {
    setSigningOut(true);
    setAuthError(null);
    try {
      await signOutTraveler();
    } catch (err) {
      if (isMountedRef.current) {
        setAuthError(getFriendlyAuthErrorMessage(err, 'signout'));
      }
    } finally {
      if (isMountedRef.current) {
        setSigningOut(false);
      }
    }
  };

  const displayName =
    userProfile?.displayName?.trim() ||
    authUser?.displayName?.trim() ||
    authUser?.email?.split('@')[0] ||
    undefined;

  return (
    <div className="min-h-screen flex flex-col bg-[#F3F6F9] text-[#0F172A]">
      <Header
        activeTab={activeSection}
        setActiveTab={setActiveSection}
        onOpenAuth={() => setAuthModalOpen(true)}
        onSignOut={() => void handleSignOut()}
        isAuthenticated={Boolean(authUser)}
        displayName={displayName}
        signingOut={signingOut}
      />

      <main className="flex-1 w-full">
        <TravelerDashboard
          activeSection={activeSection}
          onChangeSection={setActiveSection}
          authUser={authUser}
          authLoading={authLoading}
          authError={authError}
          userProfile={userProfile}
          profileLoading={profileLoading}
          profileError={profileError}
          destinations={destinations}
          destinationsLoading={destinationsLoading}
          destinationsError={destinationsError}
          onRetryDestinations={() => void loadDestinations()}
          trips={trips}
          tripsLoading={tripsLoading}
          tripsError={tripsError}
          onRetryTrips={() => {
            if (authUser) {
              void loadTrips(authUser.uid);
            }
          }}
          onOpenAuth={() => setAuthModalOpen(true)}
          onSignOut={() => void handleSignOut()}
          signingOut={signingOut}
        />
      </main>

      <footer className="border-t border-slate-200/80 bg-white/70 py-5 px-4 text-center text-xs text-slate-500">
        SafarGo — Your Journey. Reimagined.
      </footer>

      <Suspense fallback={null}>
        <AuthModal isOpen={authModalOpen} onClose={() => setAuthModalOpen(false)} />
      </Suspense>
    </div>
  );
};
