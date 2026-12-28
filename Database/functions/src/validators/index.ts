import { z } from "zod";
import { ROLES, BOOKING_STATUS, TRIP_VISIBILITY } from "../constants";

// --- User Profile & Preferences Schemas ---
export const UpdateProfileSchema = z.object({
  displayName: z.string().trim().min(2).max(100).optional(),
  phoneNumber: z.string().trim().regex(/^\+?[1-9]\d{6,14}$/, "Invalid phone format").optional(),
  preferences: z.object({
    currency: z.string().trim().min(3).max(5).default("USD"),
    language: z.string().trim().min(2).max(10).default("en"),
    theme: z.enum(["light", "dark", "system"]).default("system"),
    notificationsEnabled: z.boolean().default(true),
  }).optional(),
  emergencyContacts: z.array(
    z.object({
      name: z.string().trim().min(1).max(100),
      relationship: z.string().trim().min(1).max(50),
      phoneNumber: z.string().trim().regex(/^\+?[1-9]\d{6,14}$/, "Invalid contact phone"),
    })
  ).max(5).optional(),
});

// --- Admin Role Assignment Schema ---
export const SetUserRoleSchema = z.object({
  targetUid: z.string().trim().min(1, "Target UID is required"),
  role: z.enum([ROLES.CUSTOMER, ROLES.FRANCHISE_ADMIN, ROLES.MAIN_ADMIN]),
  agencyId: z.string().trim().optional(),
});

export const BootstrapAdminSchema = z.object({
  secret: z.string().trim().min(16, "Admin bootstrap secret must be at least 16 characters"),
});

// --- Agency Schemas ---
export const CreateAgencySchema = z.object({
  name: z.string().trim().min(2).max(120),
  code: z.string().trim().min(3).max(20).toUpperCase(),
  address: z.string().trim().min(5).max(300),
  contactEmail: z.string().email(),
  contactPhone: z.string().trim().min(7).max(20),
  commissionRate: z.number().min(0).max(100).default(10),
});

export const AddAgencyMemberSchema = z.object({
  agencyId: z.string().trim().min(1),
  memberUid: z.string().trim().min(1),
  email: z.string().email(),
  role: z.enum(["franchise_admin", "franchise_staff"]),
});

// --- Trip & Itinerary Schemas ---
export const ItineraryItemSchema = z.object({
  dayNumber: z.number().int().min(1).max(60),
  timeSlot: z.string().trim().min(1).max(50),
  title: z.string().trim().min(1).max(150),
  description: z.string().trim().max(1000),
  locationName: z.string().trim().min(1).max(150),
  estimatedCost: z.number().nonnegative().default(0),
  isAiGenerated: z.boolean().optional(),
});

export const CreateTripSchema = z.object({
  title: z.string().trim().min(2).max(120),
  description: z.string().trim().max(1000).optional(),
  destination: z.string().trim().min(2).max(100),
  startDate: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Format must be YYYY-MM-DD"),
  endDate: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Format must be YYYY-MM-DD"),
  visibility: z.enum([TRIP_VISIBILITY.PRIVATE, TRIP_VISIBILITY.SHARED, TRIP_VISIBILITY.PUBLIC]).default(TRIP_VISIBILITY.PRIVATE),
  itinerary: z.array(ItineraryItemSchema).default([]),
});

export const ShareTripSchema = z.object({
  tripId: z.string().trim().min(1),
  targetUid: z.string().trim().min(1),
});

// --- AI Itinerary Suggestion Request Schema ---
export const AiItineraryRequestSchema = z.object({
  destination: z.string().trim().min(2).max(100),
  durationDays: z.number().int().min(1).max(30),
  budgetTier: z.enum(["budget", "moderate", "luxury"]).default("moderate"),
  travelStyle: z.array(z.string().trim().max(30)).max(5).default(["sightseeing"]),
  notes: z.string().trim().max(500).optional(),
});

// --- Booking Schemas ---
export const PassengerDetailSchema = z.object({
  fullName: z.string().trim().min(2).max(100),
  age: z.number().int().min(0).max(120),
  gender: z.enum(["male", "female", "other"]),
  idDocumentNumber: z.string().trim().max(50).optional(),
});

export const CreateBookingSchema = z.object({
  idempotencyKey: z.string().trim().min(16).max(128),
  type: z.enum(["flight", "hotel", "train", "package"]),
  targetId: z.string().trim().min(1),
  title: z.string().trim().min(2).max(150),
  passengers: z.array(PassengerDetailSchema).min(1).max(10),
  currency: z.string().trim().min(3).max(5).default("USD"),
});

export const ConfirmBookingProviderSchema = z.object({
  bookingId: z.string().trim().min(1),
  providerReference: z.string().trim().min(3).max(100),
  status: z.enum([BOOKING_STATUS.CONFIRMED, BOOKING_STATUS.FAILED, BOOKING_STATUS.CANCELLED]),
});

export const GetBookingSchema = z.object({
  bookingId: z.string().trim().min(1, "Booking ID is required"),
});

export const ListBookingsSchema = z.object({
  limit: z.number().int().min(1).max(100).default(20),
});

export const CancelBookingSchema = z.object({
  bookingId: z.string().trim().min(1, "Booking ID is required"),
  reason: z.string().trim().max(300).optional(),
});

// --- Group Expense Schemas ---
export const SplitItemSchema = z.object({
  userId: z.string().trim().min(1),
  shareAmount: z.number().positive(),
});

export const CreateGroupExpenseSchema = z.object({
  tripId: z.string().trim().min(1),
  title: z.string().trim().min(2).max(150),
  amount: z.number().positive(),
  currency: z.string().trim().min(3).max(5).default("USD"),
  splitBetween: z.array(SplitItemSchema).min(1),
});

// --- Safety & Live Location Schemas ---
export const TriggerSosSchema = z.object({
  tripId: z.string().trim().optional(),
  message: z.string().trim().max(300).optional(),
  latitude: z.number().min(-90).max(90).optional(),
  longitude: z.number().min(-180).max(180).optional(),
});

export const UpdateLiveLocationSchema = z.object({
  tripId: z.string().trim().optional(),
  latitude: z.number().min(-90).max(90),
  longitude: z.number().min(-180).max(180),
  accuracyMeters: z.number().positive().max(10000).optional(),
  authorizedRecipientUids: z.array(z.string().trim().min(1)).min(1).max(20),
  durationMinutes: z.number().int().min(5).max(1440).default(60), // Up to 24 hours max
});

export const RevokeLiveLocationSchema = z.object({
  locationShareId: z.string().trim().min(1),
});
