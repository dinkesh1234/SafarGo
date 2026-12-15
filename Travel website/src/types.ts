export type DestinationCategory = 'all' | 'flights' | 'hotels' | 'trains' | 'packages' | 'ai_planner';

export interface FirestoreDestination {
  id: string;
  name: string;
  stateOrProvince: string;
  country: string;
  description: string;
  basePrice: number;
  featuredImageUrl?: string;
  tags: string[];
  isPublished: boolean;
  createdAt: number;
  currency?: string;
  category?: Exclude<DestinationCategory, 'all' | 'ai_planner'>;
  rating?: number;
  reviewsCount?: number;
  period?: string;
}

export interface Destination {
  id: string;
  title: string;
  location: string;
  description?: string;
  basePrice?: number;
  rating?: number;
  reviewsCount?: number;
  price: string;
  period?: string;
  imageUrl?: string;
  category: DestinationCategory;
  isFavorite: boolean;
  tags: string[];
}

export interface TravelCategory {
  id: DestinationCategory;
  title: string;
  icon: string;
}

export interface TravelOffer {
  id: string;
  title: string;
  discount: string;
  code: string;
  expiry: string;
  bgGradient: string;
}

export interface UserProfile {
  uid: string;
  email: string;
  displayName: string;
  phoneNumber?: string;
  role: string;
  agencyId?: string;
  preferences?: {
    currency?: string;
    language?: string;
    theme?: 'light' | 'dark' | 'system';
    notificationsEnabled?: boolean;
  };
  emergencyContacts?: Array<{
    name: string;
    relationship: string;
    phoneNumber: string;
  }>;
  disabled?: boolean;
  createdAt?: number;
  updatedAt?: number;
}

export interface Trip {
  id: string;
  ownerId: string;
  title: string;
  description?: string;
  destination: string;
  startDate: string;
  endDate: string;
  visibility: 'private' | 'shared' | 'public';
  participants: string[];
  createdAt?: number;
  updatedAt?: number;
}
