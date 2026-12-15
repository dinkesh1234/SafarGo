import React, { useMemo, useState } from 'react';
import { User as FirebaseUser } from 'firebase/auth';
import {
  AlertCircle,
  Calendar,
  Compass,
  Heart,
  LogOut,
  Mail,
  MapPin,
  Phone,
  RefreshCw,
  Search,
  Shield,
  Sparkles,
  User,
  X,
} from 'lucide-react';
import { Destination, DestinationCategory, Trip, UserProfile } from '../types';
import { DestinationCard, DestinationItem } from './DestinationCard';
import { DashboardSection } from './Header';

interface TravelerDashboardProps {
  activeSection: DashboardSection;
  onChangeSection: (section: DashboardSection) => void;
  authUser: FirebaseUser | null;
  authLoading: boolean;
  authError: string | null;
  userProfile: UserProfile | null;
  profileLoading: boolean;
  profileError: string | null;
  destinations: Destination[];
  destinationsLoading: boolean;
  destinationsError: string | null;
  onRetryDestinations: () => void;
  trips: Trip[];
  tripsLoading: boolean;
  tripsError: string | null;
  onRetryTrips: () => void;
  onOpenAuth: () => void;
  onSignOut: () => void;
  signingOut: boolean;
}

const CATEGORY_FILTERS: Array<{ id: DestinationCategory; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'flights', label: 'Flights' },
  { id: 'hotels', label: 'Hotels' },
  { id: 'trains', label: 'Trains' },
  { id: 'packages', label: 'Packages' },
];

export const TravelerDashboard: React.FC<TravelerDashboardProps> = ({
  activeSection,
  onChangeSection,
  authUser,
  authLoading,
  authError,
  userProfile,
  profileLoading,
  profileError,
  destinations,
  destinationsLoading,
  destinationsError,
  onRetryDestinations,
  trips,
  tripsLoading,
  tripsError,
  onRetryTrips,
  onOpenAuth,
  onSignOut,
  signingOut,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState<DestinationCategory>('all');
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [favoriteIds, setFavoriteIds] = useState<Set<string>>(() => new Set());
  const [selectedDestination, setSelectedDestination] = useState<Destination | null>(null);

  const travelerName = useMemo(() => {
    const profileName = userProfile?.displayName?.trim();
    if (profileName) return profileName;
    const authName = authUser?.displayName?.trim();
    if (authName) return authName;
    const emailPrefix = authUser?.email?.split('@')[0]?.trim();
    if (emailPrefix) return emailPrefix;
    return 'Traveler';
  }, [userProfile, authUser]);

  const toggleFavorite = (id: string) => {
    setFavoriteIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const filteredDestinations = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return destinations.filter((dest) => {
      const matchesCategory = activeCategory === 'all' || dest.category === activeCategory;
      const matchesFavorite = !favoritesOnly || favoriteIds.has(dest.id);
      const matchesSearch =
        !query ||
        dest.title.toLowerCase().includes(query) ||
        dest.location.toLowerCase().includes(query) ||
        dest.tags.some((tag) => tag.toLowerCase().includes(query));
      return matchesCategory && matchesFavorite && matchesSearch;
    });
  }, [destinations, activeCategory, favoritesOnly, favoriteIds, searchQuery]);

  const showDestinations = activeSection === 'dashboard' || activeSection === 'destinations';
  const showTrips = activeSection === 'dashboard' || activeSection === 'trips';
  const showProfileSidebar = activeSection === 'dashboard' || activeSection === 'profile';

  const toCardItem = (dest: Destination): DestinationItem => ({
    id: dest.id,
    title: dest.title,
    location: dest.location,
    price: dest.price,
    rating: dest.rating,
    tag: dest.period || dest.tags[0],
    imageUrl: dest.imageUrl,
    description: dest.description,
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* A. Personalized Welcome Banner */}
      <section className="rounded-3xl bg-gradient-to-r from-[#0F172A] via-[#1E293B] to-[#1E3A8A] text-white p-6 sm:p-8 shadow-xl relative overflow-hidden">
        <div className="absolute -right-12 -top-12 w-56 h-56 rounded-full bg-sky-400/20 blur-3xl pointer-events-none" />
        <div className="relative z-10 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-semibold text-sky-300">
              <Sparkles className="w-3.5 h-3.5" />
              <span>SafarGo Traveler Dashboard</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white font-['Outfit']">
              {authLoading ? 'Loading your workspace...' : `Welcome back, ${travelerName}`}
            </h1>
            <p className="text-sm text-slate-300 max-w-2xl">
              {authUser
                ? 'Explore published SafarGo destinations, manage your saved favorites, and track your upcoming trips.'
                : 'Browse live published SafarGo destinations below, or sign in to view your profile and upcoming trips.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => onChangeSection('destinations')}
              className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs sm:text-sm font-semibold shadow-md transition-colors flex items-center gap-2"
            >
              <Compass className="w-4 h-4" />
              <span>Explore Destinations</span>
            </button>
            {authUser ? (
              <button
                type="button"
                onClick={() => onChangeSection('profile')}
                className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs sm:text-sm font-semibold border border-white/20 transition-colors flex items-center gap-2"
              >
                <User className="w-4 h-4" />
                <span>View Profile</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={onOpenAuth}
                className="px-4 py-2.5 rounded-xl bg-white text-slate-900 hover:bg-slate-100 text-xs sm:text-sm font-semibold shadow-sm transition-colors flex items-center gap-2"
              >
                <User className="w-4 h-4" />
                <span>Sign In</span>
              </button>
            )}
          </div>
        </div>
      </section>

      {authError && (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{authError}</span>
        </div>
      )}

      {/* Main Responsive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Main Column: Destinations + Upcoming Trips */}
        <div className={`${activeSection === 'profile' ? 'hidden' : 'lg:col-span-8'} space-y-8`}>
          {/* C. Live Destination Discovery */}
          {showDestinations && (
            <section className="space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold text-slate-900 font-['Outfit']">
                    Published Destinations
                  </h2>
                  <p className="text-xs text-slate-500">
                    Live catalog from Firestore • Curated by SafarGo AI
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => setFavoritesOnly((prev) => !prev)}
                  className={`self-start sm:self-auto px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors flex items-center gap-1.5 ${
                    favoritesOnly
                      ? 'bg-red-50 text-red-600 border-red-200'
                      : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <Heart className={`w-3.5 h-3.5 ${favoritesOnly ? 'fill-red-500 text-red-500' : ''}`} />
                  <span>Favorites ({favoriteIds.size})</span>
                </button>
              </div>

              {/* Search & Category Controls */}
              <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search destinations, countries, or tags..."
                    className="w-full pl-10 pr-9 py-2.5 text-sm rounded-2xl bg-white border border-slate-200 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 shadow-sm"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      aria-label="Clear search"
                      className="absolute right-3 top-3 text-slate-400 hover:text-slate-600"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  )}
                </div>

                <div className="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1 sm:pb-0">
                  {CATEGORY_FILTERS.map((cat) => {
                    const isActive = activeCategory === cat.id;
                    return (
                      <button
                        key={cat.id}
                        type="button"
                        onClick={() => setActiveCategory(cat.id)}
                        className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors ${
                          isActive
                            ? 'bg-blue-600 text-white shadow-sm'
                            : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
                        }`}
                      >
                        {cat.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Destination States */}
              {destinationsLoading ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                  {[0, 1].map((idx) => (
                    <div
                      key={idx}
                      className="bg-white rounded-3xl overflow-hidden border border-slate-200/80 shadow-sm animate-pulse"
                    >
                      <div className="h-48 bg-slate-200" />
                      <div className="p-5 space-y-3">
                        <div className="h-4 w-32 bg-slate-200 rounded" />
                        <div className="h-3 w-24 bg-slate-200 rounded" />
                        <div className="h-8 w-full bg-slate-100 rounded-xl" />
                      </div>
                    </div>
                  ))}
                </div>
              ) : destinationsError ? (
                <div className="p-6 rounded-3xl bg-white border border-red-200 text-center space-y-3 shadow-sm">
                  <p className="text-sm font-semibold text-red-600">
                    Failed to load published destinations
                  </p>
                  <p className="text-xs text-slate-500">{destinationsError}</p>
                  <button
                    type="button"
                    onClick={onRetryDestinations}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    <span>Retry</span>
                  </button>
                </div>
              ) : destinations.length === 0 ? (
                <div className="p-8 rounded-3xl bg-white border border-slate-200 text-center space-y-2 shadow-sm">
                  <Compass className="w-8 h-8 text-blue-500 mx-auto" />
                  <p className="text-sm font-bold text-slate-900">
                    No published destinations yet
                  </p>
                  <p className="text-xs text-slate-500 max-w-md mx-auto">
                    Published destinations from Firestore will appear here automatically once added.
                  </p>
                </div>
              ) : filteredDestinations.length === 0 ? (
                <div className="p-8 rounded-3xl bg-white border border-slate-200 text-center space-y-2 shadow-sm">
                  <p className="text-sm font-semibold text-slate-900">
                    No destinations match your current filters
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQuery('');
                      setActiveCategory('all');
                      setFavoritesOnly(false);
                    }}
                    className="text-xs font-semibold text-blue-600 hover:underline"
                  >
                    Reset filters
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                  {filteredDestinations.map((dest) => (
                    <DestinationCard
                      key={dest.id}
                      destination={toCardItem(dest)}
                      onSelect={() => setSelectedDestination(dest)}
                      onSave={toggleFavorite}
                      isSaved={favoriteIds.has(dest.id)}
                    />
                  ))}
                </div>
              )}
            </section>
          )}

          {/* D. Upcoming Trips */}
          {showTrips && (
            <section className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-slate-900 font-['Outfit']">
                    Upcoming Trips
                  </h2>
                  <p className="text-xs text-slate-500">
                    Synced from your Firestore trips
                  </p>
                </div>
                {authUser && (
                  <button
                    type="button"
                    onClick={onRetryTrips}
                    className="text-xs font-semibold text-blue-600 hover:underline flex items-center gap-1"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    <span>Refresh</span>
                  </button>
                )}
              </div>

              {!authUser ? (
                <div className="p-6 rounded-3xl bg-white border border-slate-200 text-center space-y-3 shadow-sm">
                  <Calendar className="w-7 h-7 text-blue-500 mx-auto" />
                  <p className="text-sm font-semibold text-slate-900">
                    Sign in to view your upcoming trips
                  </p>
                  <p className="text-xs text-slate-500">
                    Your personal and shared trips are protected by Firestore security rules.
                  </p>
                  <button
                    type="button"
                    onClick={onOpenAuth}
                    className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors"
                  >
                    Sign In
                  </button>
                </div>
              ) : tripsLoading ? (
                <div className="p-6 rounded-3xl bg-white border border-slate-200 space-y-3 animate-pulse">
                  <div className="h-4 w-40 bg-slate-200 rounded" />
                  <div className="h-3 w-56 bg-slate-100 rounded" />
                </div>
              ) : tripsError ? (
                <div className="p-6 rounded-3xl bg-white border border-red-200 text-center space-y-2 shadow-sm">
                  <p className="text-sm font-semibold text-red-600">Unable to load trips</p>
                  <p className="text-xs text-slate-500">{tripsError}</p>
                  <button
                    type="button"
                    onClick={onRetryTrips}
                    className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold"
                  >
                    Retry
                  </button>
                </div>
              ) : trips.length === 0 ? (
                <div className="p-6 rounded-3xl bg-white border border-slate-200 text-center space-y-1.5 shadow-sm">
                  <Calendar className="w-7 h-7 text-slate-400 mx-auto" />
                  <p className="text-sm font-semibold text-slate-900">No upcoming trips</p>
                  <p className="text-xs text-slate-500">
                    You do not have any upcoming trips recorded in Firestore yet.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {trips.map((trip) => (
                    <div
                      key={trip.id}
                      className="p-5 rounded-3xl bg-white border border-slate-200 shadow-sm space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold uppercase bg-blue-50 text-blue-600">
                          {trip.visibility}
                        </span>
                        <span className="text-xs text-slate-500">
                          {trip.startDate} → {trip.endDate}
                        </span>
                      </div>
                      <h3 className="text-base font-bold text-slate-900 font-['Outfit']">
                        {trip.title}
                      </h3>
                      <div className="flex items-center gap-1.5 text-xs text-slate-600">
                        <MapPin className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                        <span>{trip.destination}</span>
                      </div>
                      {trip.description && (
                        <p className="text-xs text-slate-500 line-clamp-2">{trip.description}</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
        </div>

        {/* B. Traveler Profile Column */}
        {showProfileSidebar && (
          <aside className={`${activeSection === 'profile' ? 'lg:col-span-12 max-w-2xl w-full mx-auto' : 'lg:col-span-4'} space-y-5`}>
            <div className="p-6 rounded-3xl bg-white border border-slate-200 shadow-sm space-y-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-2xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold text-lg font-['Outfit']">
                    {travelerName.slice(0, 2).toUpperCase()}
                  </div>
                  <div>
                    <h2 className="text-lg font-bold text-slate-900 font-['Outfit']">
                      Traveler Profile
                    </h2>
                    <p className="text-xs text-slate-500">
                      {authUser ? 'Authenticated account' : 'Guest session'}
                    </p>
                  </div>
                </div>
                {userProfile?.role && (
                  <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700 capitalize">
                    {userProfile.role.replace('_', ' ')}
                  </span>
                )}
              </div>

              {authLoading || profileLoading ? (
                <div className="space-y-3 animate-pulse">
                  <div className="h-4 w-3/4 bg-slate-200 rounded" />
                  <div className="h-4 w-1/2 bg-slate-100 rounded" />
                  <div className="h-10 w-full bg-slate-100 rounded-xl" />
                </div>
              ) : !authUser ? (
                <div className="space-y-4">
                  <p className="text-xs text-slate-600 leading-relaxed">
                    Sign in with your SafarGo account to view your saved profile details, preferences, and upcoming trips.
                  </p>
                  <button
                    type="button"
                    onClick={onOpenAuth}
                    className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-sm transition-colors"
                  >
                    Sign In
                  </button>
                </div>
              ) : (
                <div className="space-y-4">
                  {profileError && (
                    <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs flex items-start gap-2">
                      <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                      <span>{profileError}</span>
                    </div>
                  )}

                  <div className="space-y-2.5 text-xs text-slate-600">
                    <div className="flex items-center justify-between py-2 border-b border-slate-100">
                      <span className="flex items-center gap-1.5 text-slate-500">
                        <User className="w-3.5 h-3.5" />
                        Display Name
                      </span>
                      <span className="font-semibold text-slate-900">{travelerName}</span>
                    </div>

                    <div className="flex items-center justify-between py-2 border-b border-slate-100 gap-2">
                      <span className="flex items-center gap-1.5 text-slate-500 shrink-0">
                        <Mail className="w-3.5 h-3.5" />
                        Email
                      </span>
                      <span className="font-semibold text-slate-900 truncate">
                        {userProfile?.email || authUser.email || 'Not set'}
                      </span>
                    </div>

                    <div className="flex items-center justify-between py-2 border-b border-slate-100">
                      <span className="flex items-center gap-1.5 text-slate-500">
                        <Phone className="w-3.5 h-3.5" />
                        Phone
                      </span>
                      <span className="font-semibold text-slate-900">
                        {userProfile?.phoneNumber || 'Not set'}
                      </span>
                    </div>

                    <div className="flex items-center justify-between py-2 border-b border-slate-100">
                      <span className="flex items-center gap-1.5 text-slate-500">
                        <Shield className="w-3.5 h-3.5" />
                        Emergency Contacts
                      </span>
                      <span className="font-semibold text-slate-900">
                        {userProfile?.emergencyContacts?.length ?? 0} on file
                      </span>
                    </div>

                    {userProfile?.preferences && (
                      <div className="flex items-center justify-between py-2">
                        <span className="text-slate-500">Preferences</span>
                        <span className="font-semibold text-slate-900">
                          {[userProfile.preferences.currency, userProfile.preferences.language]
                            .filter(Boolean)
                            .join(' • ') || 'Default'}
                        </span>
                      </div>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={onSignOut}
                    disabled={signingOut}
                    className="w-full py-2.5 rounded-xl border border-red-200 text-red-600 hover:bg-red-50 text-xs font-semibold transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>{signingOut ? 'Signing out...' : 'Sign Out'}</span>
                  </button>
                </div>
              )}
            </div>
          </aside>
        )}
      </div>

      {/* Destination Details Modal */}
      {selectedDestination && (
        <div
          onClick={() => setSelectedDestination(null)}
          className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-lg bg-white rounded-3xl overflow-hidden shadow-2xl border border-slate-100"
          >
            {selectedDestination.imageUrl && (
              <img
                src={selectedDestination.imageUrl}
                alt={selectedDestination.title}
                className="w-full h-56 object-cover"
              />
            )}
            <div className="p-6 space-y-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <span className="text-xs font-semibold text-blue-600 uppercase tracking-wide">
                    {selectedDestination.location}
                  </span>
                  <h3 className="text-2xl font-bold text-slate-900 font-['Outfit']">
                    {selectedDestination.title}
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedDestination(null)}
                  className="p-2 rounded-full text-slate-400 hover:text-slate-600 hover:bg-slate-100"
                  aria-label="Close destination details"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {selectedDestination.description && (
                <p className="text-sm text-slate-600 leading-relaxed">
                  {selectedDestination.description}
                </p>
              )}

              {selectedDestination.tags.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {selectedDestination.tags.map((tag) => (
                    <span
                      key={tag}
                      className="px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              )}

              <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
                <div>
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold block">
                    Starting from
                  </span>
                  <span className="text-xl font-extrabold text-blue-600 font-['Outfit']">
                    {selectedDestination.price}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => toggleFavorite(selectedDestination.id)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 flex items-center gap-1.5"
                >
                  <Heart
                    className={`w-4 h-4 ${
                      favoriteIds.has(selectedDestination.id) ? 'fill-red-500 text-red-500' : ''
                    }`}
                  />
                  <span>
                    {favoriteIds.has(selectedDestination.id) ? 'Saved' : 'Save Destination'}
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
