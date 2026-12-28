import { onCall, HttpsError } from "firebase-functions/v2/https";
import * as functionsV1 from "firebase-functions/v1";
import {
  assertAuthenticated,
  assertMainAdmin,
  assertFranchiseAccess,
  verifyAppCheck,
} from "./middleware/auth";
import { assertRateLimit } from "./middleware/rateLimit";

// App Check readiness flag (defaults to false; do not enforce until Android App Check is configured)
const ENFORCE_APP_CHECK = process.env.ENFORCE_APP_CHECK === "true";
import { handleFunctionError } from "./utils/errors";
import {
  UpdateProfileSchema,
  SetUserRoleSchema,
  BootstrapAdminSchema,
  CreateAgencySchema,
  AddAgencyMemberSchema,
  CreateTripSchema,
  ShareTripSchema,
  AiItineraryRequestSchema,
  CreateBookingSchema,
  ConfirmBookingProviderSchema,
  GetBookingSchema,
  ListBookingsSchema,
  CancelBookingSchema,
  CreateGroupExpenseSchema,
  TriggerSosSchema,
  UpdateLiveLocationSchema,
  RevokeLiveLocationSchema,
} from "./validators";
import * as authService from "./services/authService";
import * as tripService from "./services/tripService";
import * as bookingService from "./services/bookingService";
import * as agencyService from "./services/agencyService";
import * as expenseService from "./services/expenseService";
import * as safetyService from "./services/safetyService";
import { ROLES } from "./constants";

// -------------------------------------------------------------
// 1. AUTHENTICATION & USER PROFILE TRIGGERS & CALLABLES
// -------------------------------------------------------------

/**
 * Triggered automatically upon Firebase Authentication account creation.
 * Sets default customer role claim and initializes Firestore profile document.
 */
export const onUserCreated = functionsV1.auth.user().onCreate(async (user) => {
  await authService.initializeUserProfile({
    uid: user.uid,
    email: user.email,
    displayName: user.displayName,
    phoneNumber: user.phoneNumber,
  });
});

/**
 * Update authenticated user's profile details and preferences.
 */
export const updateProfile = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = UpdateProfileSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid profile input.");
    }
    await authService.updateUserProfile(caller.uid, parsed.data);
    return { success: true, message: "Profile updated successfully." };
  } catch (err) {
    handleFunctionError(err);
  }
});

/**
 * One-time Main Admin bootstrap endpoint.
 * Protected by secret token and locks permanently once an admin exists.
 */
export const bootstrapMainAdmin = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = BootstrapAdminSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }
    return await authService.bootstrapMainAdmin(caller.uid, parsed.data.secret);
  } catch (err) {
    handleFunctionError(err);
  }
});

/**
 * Assign or revoke user roles. Restricted exclusively to Main Admin.
 */
export const setUserRole = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    assertMainAdmin(caller);

    const parsed = SetUserRoleSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    await authService.setUserRole({
      callerUid: caller.uid,
      callerRole: caller.role,
      targetUid: parsed.data.targetUid,
      role: parsed.data.role,
      agencyId: parsed.data.agencyId,
    });

    return { success: true, message: "User role updated successfully." };
  } catch (err) {
    handleFunctionError(err);
  }
});

/**
 * Account deletion request for data privacy & retention compliance.
 */
export const requestAccountDeletion = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    await authService.handleAccountDeletionRequest(caller.uid);
    return { success: true, message: "Account scheduled for redaction and disabled." };
  } catch (err) {
    handleFunctionError(err);
  }
});

// -------------------------------------------------------------
// 2. TRIPS & AI ITINERARY CALLABLES
// -------------------------------------------------------------

export const createTrip = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = CreateTripSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid trip input.");
    }

    const trip = await tripService.createTrip({
      userId: caller.uid,
      title: parsed.data.title,
      description: parsed.data.description,
      destination: parsed.data.destination,
      startDate: parsed.data.startDate,
      endDate: parsed.data.endDate,
      visibility: parsed.data.visibility,
      itinerary: parsed.data.itinerary,
    });

    return { success: true, trip };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const shareTrip = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = ShareTripSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    await tripService.shareTrip({
      tripId: parsed.data.tripId,
      callerUid: caller.uid,
      targetUid: parsed.data.targetUid,
    });

    return { success: true, message: "Trip access shared successfully." };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const generateAiItinerarySuggestion = onCall(async (request) => {
  try {
    verifyAppCheck(request, ENFORCE_APP_CHECK);
    const caller = assertAuthenticated(request);
    await assertRateLimit({
      action: "generateAiItinerarySuggestion",
      identifier: caller.uid,
      maxRequests: 10,
      windowMs: 60_000,
    });
    const parsed = AiItineraryRequestSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid AI prompt input.");
    }

    const result = await tripService.generateAiItinerarySuggestion(parsed.data);
    return { success: true, data: result };
  } catch (err) {
    handleFunctionError(err);
  }
});

// -------------------------------------------------------------
// 3. BOOKINGS & PROVIDER INTEGRATION CALLABLES
// -------------------------------------------------------------

export const createBooking = onCall(async (request) => {
  try {
    verifyAppCheck(request, ENFORCE_APP_CHECK);
    const caller = assertAuthenticated(request);
    await assertRateLimit({
      action: "createBooking",
      identifier: caller.uid,
      maxRequests: 10,
      windowMs: 60_000,
    });
    const parsed = CreateBookingSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid booking payload.");
    }

    const booking = await bookingService.createBookingTransaction({
      userId: caller.uid,
      idempotencyKey: parsed.data.idempotencyKey,
      type: parsed.data.type,
      targetId: parsed.data.targetId,
      title: parsed.data.title,
      passengers: parsed.data.passengers,
      currency: parsed.data.currency,
    });

    return { success: true, booking };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const confirmBookingProvider = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    // Only franchise admin or main admin can manually verify provider status
    if (caller.role !== ROLES.MAIN_ADMIN && caller.role !== ROLES.FRANCHISE_ADMIN) {
      throw new HttpsError("permission-denied", "Unauthorized to update provider booking status.");
    }

    const parsed = ConfirmBookingProviderSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    await bookingService.verifyAndConfirmProviderBooking({
      bookingId: parsed.data.bookingId,
      providerReference: parsed.data.providerReference,
      status: parsed.data.status,
      callerUid: caller.uid,
      callerRole: caller.role,
      callerAgencyId: caller.agencyId,
    });

    return { success: true, message: "Booking confirmed with provider." };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const getBookingById = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = GetBookingSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    const booking = await bookingService.getBookingById({
      bookingId: parsed.data.bookingId,
      callerUid: caller.uid,
      callerRole: caller.role,
      callerAgencyId: caller.agencyId,
    });

    return { success: true, booking };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const listBookings = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = ListBookingsSchema.safeParse(request.data || {});
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    const bookings = await bookingService.listBookings({
      callerUid: caller.uid,
      callerRole: caller.role,
      callerAgencyId: caller.agencyId,
      limit: parsed.data.limit,
    });

    return { success: true, bookings };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const cancelBooking = onCall(async (request) => {
  try {
    verifyAppCheck(request, ENFORCE_APP_CHECK);
    const caller = assertAuthenticated(request);
    await assertRateLimit({
      action: "cancelBooking",
      identifier: caller.uid,
      maxRequests: 10,
      windowMs: 60_000,
    });
    const parsed = CancelBookingSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    const booking = await bookingService.cancelBooking({
      bookingId: parsed.data.bookingId,
      callerUid: caller.uid,
      callerRole: caller.role,
      callerAgencyId: caller.agencyId,
      reason: parsed.data.reason,
    });

    return { success: true, booking };
  } catch (err) {
    handleFunctionError(err);
  }
});

// -------------------------------------------------------------
// 4. AGENCY & FRANCHISE CALLABLES
// -------------------------------------------------------------

export const createAgency = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    assertMainAdmin(caller);

    const parsed = CreateAgencySchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid agency input.");
    }

    const agency = await agencyService.createAgency({
      callerUid: caller.uid,
      callerRole: caller.role,
      name: parsed.data.name,
      code: parsed.data.code,
      address: parsed.data.address,
      contactEmail: parsed.data.contactEmail,
      contactPhone: parsed.data.contactPhone,
      commissionRate: parsed.data.commissionRate,
    });

    return { success: true, agency };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const addAgencyMember = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = AddAgencyMemberSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid member input.");
    }

    assertFranchiseAccess(caller, parsed.data.agencyId);

    const member = await agencyService.addAgencyMember({
      callerUid: caller.uid,
      callerRole: caller.role,
      callerAgencyId: caller.agencyId,
      agencyId: parsed.data.agencyId,
      memberUid: parsed.data.memberUid,
      email: parsed.data.email,
      role: parsed.data.role,
    });

    return { success: true, member };
  } catch (err) {
    handleFunctionError(err);
  }
});

// -------------------------------------------------------------
// 5. GROUP EXPENSES CALLABLES
// -------------------------------------------------------------

export const createGroupExpense = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = CreateGroupExpenseSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid expense input.");
    }

    const expense = await expenseService.createGroupExpense({
      callerUid: caller.uid,
      tripId: parsed.data.tripId,
      title: parsed.data.title,
      amount: parsed.data.amount,
      currency: parsed.data.currency,
      splitBetween: parsed.data.splitBetween,
    });

    return { success: true, expense };
  } catch (err) {
    handleFunctionError(err);
  }
});

// -------------------------------------------------------------
// 6. SAFETY & LIVE LOCATION CALLABLES
// -------------------------------------------------------------

export const triggerSafetySos = onCall(async (request) => {
  try {
    verifyAppCheck(request, ENFORCE_APP_CHECK);
    const caller = assertAuthenticated(request);
    await assertRateLimit({
      action: "triggerSafetySos",
      identifier: caller.uid,
      maxRequests: 5,
      windowMs: 60_000,
    });
    const parsed = TriggerSosSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid SOS payload.");
    }

    const result = await safetyService.triggerSafetySos({
      callerUid: caller.uid,
      tripId: parsed.data.tripId,
      message: parsed.data.message,
      latitude: parsed.data.latitude,
      longitude: parsed.data.longitude,
    });

    return { success: true, ...result };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const updateLiveLocation = onCall(async (request) => {
  try {
    verifyAppCheck(request, ENFORCE_APP_CHECK);
    const caller = assertAuthenticated(request);
    await assertRateLimit({
      action: "updateLiveLocation",
      identifier: caller.uid,
      maxRequests: 60,
      windowMs: 60_000,
    });
    const parsed = UpdateLiveLocationSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid location payload.");
    }

    const locationShare = await safetyService.updateLiveLocationShare({
      callerUid: caller.uid,
      tripId: parsed.data.tripId,
      latitude: parsed.data.latitude,
      longitude: parsed.data.longitude,
      accuracyMeters: parsed.data.accuracyMeters,
      authorizedRecipientUids: parsed.data.authorizedRecipientUids,
      durationMinutes: parsed.data.durationMinutes,
    });

    return { success: true, locationShare };
  } catch (err) {
    handleFunctionError(err);
  }
});

export const revokeLiveLocation = onCall(async (request) => {
  try {
    const caller = assertAuthenticated(request);
    const parsed = RevokeLiveLocationSchema.safeParse(request.data);
    if (!parsed.success) {
      throw new HttpsError("invalid-argument", parsed.error.issues[0]?.message || "Invalid input.");
    }

    await safetyService.revokeLiveLocationShare({
      callerUid: caller.uid,
      locationShareId: parsed.data.locationShareId,
    });

    return { success: true, message: "Location sharing revoked." };
  } catch (err) {
    handleFunctionError(err);
  }
});
