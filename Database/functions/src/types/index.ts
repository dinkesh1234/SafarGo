import { UserRole, BookingStatus, PaymentStatus, TripVisibility, SosAlertStatus } from "../constants";

export interface UserProfile {
  uid: string;
  email: string;
  displayName: string;
  phoneNumber?: string;
  role: UserRole;
  agencyId?: string; // Present only for franchise/sub-admins
  preferences: {
    currency: string;
    language: string;
    theme: "light" | "dark" | "system";
    notificationsEnabled: boolean;
  };
  emergencyContacts: Array<{
    name: string;
    relationship: string;
    phoneNumber: string;
  }>;
  disabled: boolean;
  createdAt: number;
  updatedAt: number;
}

export interface Agency {
  id: string;
  name: string;
  code: string;
  address: string;
  contactEmail: string;
  contactPhone: string;
  isActive: boolean;
  commissionRate: number; // Percentage e.g. 10 = 10%
  createdById: string;
  createdAt: number;
  updatedAt: number;
}

export interface AgencyMember {
  id: string;
  agencyId: string;
  uid: string;
  email: string;
  role: "franchise_admin" | "franchise_staff";
  isActive: boolean;
  assignedBy: string;
  createdAt: number;
}

export interface ItineraryItem {
  dayNumber: number;
  timeSlot: string;
  title: string;
  description: string;
  locationName: string;
  estimatedCost: number;
  isAiGenerated?: boolean;
}

export interface Trip {
  id: string;
  ownerId: string;
  title: string;
  description?: string;
  destination: string;
  startDate: string; // ISO date string YYYY-MM-DD
  endDate: string;
  visibility: TripVisibility;
  participants: string[]; // List of authorized user UIDs
  itinerary: ItineraryItem[];
  agencyId?: string; // Optional if managed by a franchise
  createdAt: number;
  updatedAt: number;
}

export interface Booking {
  id: string;
  userId: string;
  idempotencyKey: string;
  agencyId?: string;
  type: "flight" | "hotel" | "train" | "package";
  targetId: string; // Reference to package, flight code, or hotel ID
  title: string;
  totalAmount: number;
  currency: string;
  bookingStatus: BookingStatus;
  paymentStatus: PaymentStatus;
  passengerDetails: Array<{
    fullName: string;
    age: number;
    gender: "male" | "female" | "other";
    idDocumentNumber?: string;
  }>;
  providerReference?: string;
  providerConfirmedAt?: number;
  createdAt: number;
  updatedAt: number;
}

export interface Destination {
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
}

export interface TravelPackage {
  id: string;
  agencyId?: string; // If created by a franchise; null/undefined if global
  title: string;
  destinationId: string;
  durationDays: number;
  pricePerPerson: number;
  maxParticipants: number;
  isPublished: boolean;
  inclusions: string[];
  exclusions: string[];
  createdAt: number;
  updatedAt: number;
}

export interface GroupExpense {
  id: string;
  tripId: string;
  paidByUserId: string;
  title: string;
  amount: number;
  currency: string;
  splitBetween: Array<{
    userId: string;
    shareAmount: number;
  }>;
  createdAt: number;
}

export interface SafetyCheckin {
  id: string;
  userId: string;
  tripId?: string;
  status: SosAlertStatus;
  message?: string;
  latitude?: number;
  longitude?: number;
  timestamp: number;
  expiresAt: number;
}

export interface LiveLocationShare {
  id: string;
  userId: string;
  tripId?: string;
  latitude: number;
  longitude: number;
  accuracyMeters?: number;
  authorizedRecipientUids: string[];
  expiresAt: number;
  isRevoked: boolean;
  updatedAt: number;
}

export interface NotificationItem {
  id: string;
  recipientUid: string;
  title: string;
  body: string;
  category: "booking" | "trip" | "safety" | "system";
  relatedBookingId?: string;
  actionUrl?: string;
  read: boolean;
  createdAt: number;
}

export interface AuditLog {
  id: string;
  action: string;
  actorUid: string;
  actorRole: string;
  targetCollection: string;
  targetId: string;
  metadata: Record<string, unknown>;
  ipAddress?: string;
  timestamp: number;
}
