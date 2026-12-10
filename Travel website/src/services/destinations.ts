import { collection, getDocs, limit, query, where } from 'firebase/firestore';
import { getFirebaseDb, isFirebaseConfigured } from '../lib/firebase';
import { Destination, DestinationCategory, FirestoreDestination } from '../types';

const DEFAULT_CURRENCY = 'USD';
const VALID_CATEGORIES = new Set<DestinationCategory>([
  'all',
  'flights',
  'hotels',
  'trains',
  'packages',
  'ai_planner',
]);

function formatPrice(basePrice: unknown, currency: unknown): string {
  if (typeof basePrice !== 'number' || !Number.isFinite(basePrice) || basePrice <= 0) {
    return 'Price unavailable';
  }
  const resolvedCurrency =
    typeof currency === 'string' && currency.trim().length === 3
      ? currency.trim().toUpperCase()
      : DEFAULT_CURRENCY;
  try {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: resolvedCurrency,
      maximumFractionDigits: 0,
    }).format(basePrice);
  } catch {
    return `${resolvedCurrency} ${basePrice}`;
  }
}

/**
 * Maps a Firestore `destinations` document into the website display model.
 */
export function mapFirestoreDestination(
  id: string,
  data: Partial<FirestoreDestination> & Record<string, unknown>
): Destination & { createdAt: number } {
  const name = typeof data.name === 'string' && data.name.trim() ? data.name.trim() : 'Untitled Destination';
  const stateOrProvince = typeof data.stateOrProvince === 'string' ? data.stateOrProvince.trim() : '';
  const country = typeof data.country === 'string' ? data.country.trim() : '';
  const location = [stateOrProvince, country].filter(Boolean).join(', ') || 'Location unavailable';

  const tags = Array.isArray(data.tags)
    ? data.tags.filter((tag): tag is string => typeof tag === 'string' && tag.trim().length > 0)
    : [];

  const category =
    typeof data.category === 'string' && VALID_CATEGORIES.has(data.category as DestinationCategory)
      ? (data.category as DestinationCategory)
      : 'all';

  const imageUrl =
    typeof data.featuredImageUrl === 'string' && data.featuredImageUrl.trim().length > 0
      ? data.featuredImageUrl.trim()
      : undefined;

  const basePrice =
    typeof data.basePrice === 'number' && Number.isFinite(data.basePrice) && data.basePrice > 0
      ? data.basePrice
      : undefined;

  const rating =
    typeof data.rating === 'number' && Number.isFinite(data.rating) && data.rating >= 0
      ? data.rating
      : undefined;

  const reviewsCount =
    typeof data.reviewsCount === 'number' && Number.isFinite(data.reviewsCount) && data.reviewsCount >= 0
      ? data.reviewsCount
      : undefined;

  const period =
    typeof data.period === 'string' && data.period.trim().length > 0
      ? data.period.trim()
      : undefined;

  const description =
    typeof data.description === 'string' && data.description.trim().length > 0
      ? data.description.trim()
      : undefined;

  const createdAt =
    typeof data.createdAt === 'number' && Number.isFinite(data.createdAt) ? data.createdAt : 0;

  return {
    id,
    title: name,
    location,
    description,
    basePrice,
    rating,
    reviewsCount,
    price: formatPrice(data.basePrice, data.currency),
    period,
    imageUrl,
    category,
    isFavorite: false,
    tags,
    createdAt,
  };
}

/**
 * Fetches published destinations from Firestore (read-only).
 * Sorts client-side by `createdAt` descending to avoid requiring a composite index.
 */
export async function fetchPublishedDestinations(maxResults = 50): Promise<Destination[]> {
  if (!isFirebaseConfigured()) {
    throw new Error('Firebase Web SDK is not configured. Check your local .env settings.');
  }

  const db = getFirebaseDb();
  const destinationsQuery = query(
    collection(db, 'destinations'),
    where('isPublished', '==', true),
    limit(maxResults)
  );

  const snapshot = await getDocs(destinationsQuery);
  const mapped = snapshot.docs.map((docSnap) =>
    mapFirestoreDestination(docSnap.id, docSnap.data() as Record<string, unknown>)
  );

  mapped.sort((a, b) => b.createdAt - a.createdAt);

  return mapped.map(({ createdAt: _createdAt, ...destination }) => destination);
}
