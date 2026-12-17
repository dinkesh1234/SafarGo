/**
 * SafarGo Backend Constants & Enums
 * Source of truth for roles, statuses, and collection names.
 */

export const COLLECTIONS = {
  USERS: "users",
  AGENCIES: "agencies",
  AGENCY_MEMBERS: "agency_members",
  TRIPS: "trips",
  BOOKINGS: "bookings",
  DESTINATIONS: "destinations",
  TRAVEL_PACKAGES: "travel_packages",
  GROUP_EXPENSES: "group_expenses",
  SAFETY_CHECKINS: "safety_checkins",
  LIVE_LOCATIONS: "live_locations",
  NOTIFICATIONS: "notifications",
  AUDIT_LOGS: "audit_logs",
  IDEMPOTENCY_KEYS: "idempotency_keys",
} as const;

export const ROLES = {
  CUSTOMER: "customer",
  FRANCHISE_STAFF: "franchise_staff",
  FRANCHISE_ADMIN: "franchise_admin",
  MAIN_ADMIN: "main_admin",
} as const;

export type UserRole = (typeof ROLES)[keyof typeof ROLES];

export const BOOKING_STATUS = {
  PENDING: "pending",
  CONFIRMED: "confirmed",
  CANCELLED: "cancelled",
  REFUNDED: "refunded",
  FAILED: "failed",
} as const;

export type BookingStatus = (typeof BOOKING_STATUS)[keyof typeof BOOKING_STATUS];

export const PAYMENT_STATUS = {
  UNPAID: "unpaid",
  PENDING: "pending",
  PAID: "paid",
  FAILED: "failed",
  REFUNDED: "refunded",
} as const;

export type PaymentStatus = (typeof PAYMENT_STATUS)[keyof typeof PAYMENT_STATUS];

export const TRIP_VISIBILITY = {
  PRIVATE: "private",
  SHARED: "shared",
  PUBLIC: "public",
} as const;

export type TripVisibility = (typeof TRIP_VISIBILITY)[keyof typeof TRIP_VISIBILITY];

export const SOS_ALERT_STATUS = {
  ACTIVE: "active",
  RESOLVED: "resolved",
  CANCELLED: "cancelled",
} as const;

export type SosAlertStatus = (typeof SOS_ALERT_STATUS)[keyof typeof SOS_ALERT_STATUS];

