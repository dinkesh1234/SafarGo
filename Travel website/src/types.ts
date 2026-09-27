export interface Destination {
  id: string;
  title: string;
  location: string;
  rating: number;
  reviewsCount: number;
  price: string;
  period: string;
  imageUrl: string;
  category: 'all' | 'flights' | 'hotels' | 'trains' | 'packages' | 'ai_planner';
  isFavorite: boolean;
  tags: string[];
}

export interface TravelCategory {
  id: 'all' | 'flights' | 'hotels' | 'trains' | 'packages' | 'ai_planner';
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
