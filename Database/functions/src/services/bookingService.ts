import { db } from "../config/firebase";
import { COLLECTIONS, BOOKING_STATUS, PAYMENT_STATUS } from "../constants";
import { Booking, NotificationItem } from "../types";
import { AppError } from "../utils/errors";
import { logger } from "../utils/logger";
import { recordAuditLog } from "../middleware/audit";

interface CreateBookingParams {
  userId: string;
  idempotencyKey: string;
  type: "flight" | "hotel" | "train" | "package";
  targetId: string;
  title: string;
  currency: string;
  passengers: Array<{
    fullName: string;
    age: number;
    gender: "male" | "female" | "other";
    idDocumentNumber?: string;
  }>;
}

export async function createBookingTransaction(params: CreateBookingParams): Promise<Booking> {
  if (!params.userId?.trim() || !params.idempotencyKey?.trim() || !params.targetId?.trim()) {
    throw new AppError("invalid-argument", "userId, idempotencyKey, and targetId are required.");
  }

  if (!Array.isArray(params.passengers) || params.passengers.length === 0) {
    throw new AppError("invalid-argument", "At least one passenger is required.");
  }

  for (const passenger of params.passengers) {
    if (
      !passenger ||
      typeof passenger.fullName !== "string" ||
      passenger.fullName.trim().length === 0 ||
      typeof passenger.age !== "number" ||
      !Number.isFinite(passenger.age) ||
      passenger.age < 0
    ) {
      throw new AppError("invalid-argument", "Each passenger must have a valid name and non-negative age.");
    }
  }

  const scopedIdempotencyKey = `${params.userId}_${params.idempotencyKey}`;
  const idempotencyRef = db.collection(COLLECTIONS.IDEMPOTENCY_KEYS).doc(scopedIdempotencyKey);
  const bookingRef = db.collection(COLLECTIONS.BOOKINGS).doc();

  // Run in a Firestore transaction to ensure idempotency and atomic booking creation
  const resultBooking = await db.runTransaction(async (transaction) => {
    const existingKeyDoc = await transaction.get(idempotencyRef);
    if (existingKeyDoc.exists) {
      const existingData = existingKeyDoc.data();
      const existingBookingId = existingData?.bookingId;
      logger.warn("Duplicate booking request intercepted via idempotency key", {
        key: params.idempotencyKey,
        bookingId: existingBookingId,
      });
      if (typeof existingBookingId !== "string" || existingBookingId.trim().length === 0) {
        throw new AppError("already-exists", "Request was already processed.");
      }
      // Fetch and return the previously created booking
      const existingBookingDoc = await transaction.get(
        db.collection(COLLECTIONS.BOOKINGS).doc(existingBookingId)
      );
      if (existingBookingDoc.exists) {
        return existingBookingDoc.data() as Booking;
      }
      throw new AppError("already-exists", "Request was already processed.");
    }

    // Determine trusted server-side price (never rely on client-provided price)
    const isPackage = params.type === "package";
    if (!isPackage && params.type !== "hotel" && params.type !== "flight" && params.type !== "train") {
      throw new AppError("failed-precondition", "Unsupported booking type.");
    }

    const collectionName = isPackage ? COLLECTIONS.TRAVEL_PACKAGES : COLLECTIONS.DESTINATIONS;
    const priceField = isPackage ? "pricePerPerson" : "basePrice";
    const entityLabel = isPackage ? "Travel package" : "Destination";

    const targetRef = db.collection(collectionName).doc(params.targetId);
    const targetDoc = await transaction.get(targetRef);
    if (!targetDoc.exists) {
      throw new AppError("not-found", `${entityLabel} not found.`);
    }

    const targetData = targetDoc.data();
    if (targetData?.isPublished === false) {
      throw new AppError("failed-precondition", `${entityLabel} is not published for booking.`);
    }
    let nextBookedParticipants: number | undefined;
    if (isPackage && targetData?.maxParticipants !== undefined) {
      const maxParticipants = targetData.maxParticipants;
      const currentBooked =
        typeof targetData.bookedParticipants === "number" &&
        Number.isFinite(targetData.bookedParticipants) &&
        targetData.bookedParticipants >= 0
          ? targetData.bookedParticipants
          : 0;
      if (
        typeof maxParticipants !== "number" ||
        !Number.isFinite(maxParticipants) ||
        maxParticipants <= 0 ||
        currentBooked + params.passengers.length > maxParticipants
      ) {
        throw new AppError(
          "failed-precondition",
          `Package availability exceeded. Remaining spots: ${Math.max(0, Number(maxParticipants) - currentBooked)}.`
        );
      }
      nextBookedParticipants = currentBooked + params.passengers.length;
    }
    const rawPrice = targetData?.[priceField];
    if (typeof rawPrice !== "number" || !Number.isFinite(rawPrice) || rawPrice <= 0) {
      throw new AppError("failed-precondition", `${entityLabel} does not have a valid positive price.`);
    }

    const rawAgencyId = isPackage ? targetData?.agencyId : undefined;
    const agencyId =
      typeof rawAgencyId === "string" && rawAgencyId.trim().length > 0
        ? rawAgencyId.trim()
        : undefined;

    const unitPrice = rawPrice;

    const totalAmount = unitPrice * params.passengers.length;
    const now = Date.now();

    const booking: Booking = {
      id: bookingRef.id,
      userId: params.userId,
      idempotencyKey: params.idempotencyKey,
      type: params.type,
      targetId: params.targetId,
      title: params.title,
      ...(agencyId !== undefined ? { agencyId } : {}),
      totalAmount,
      currency: params.currency || "USD",
      bookingStatus: BOOKING_STATUS.PENDING,
      paymentStatus: PAYMENT_STATUS.UNPAID,
      passengerDetails: params.passengers,
      createdAt: now,
      updatedAt: now,
    };

    // Reserve package capacity atomically to prevent concurrent overbooking
    if (nextBookedParticipants !== undefined) {
      transaction.update(targetRef, {
        bookedParticipants: nextBookedParticipants,
        updatedAt: now,
      });
    }

    // Store idempotency record
    transaction.set(idempotencyRef, {
      bookingId: bookingRef.id,
      userId: params.userId,
      createdAt: now,
    });

    // Store booking
    transaction.set(bookingRef, booking);

    // Store initial pending booking notification atomically
    const notifRef = db.collection(COLLECTIONS.NOTIFICATIONS).doc();
    const notification: NotificationItem = {
      id: notifRef.id,
      recipientUid: params.userId,
      title: "Booking request received",
      body: `Your booking request for ${params.title} was received. It is pending and NOT confirmed or paid yet.`,
      category: "booking",
      relatedBookingId: bookingRef.id,
      read: false,
      createdAt: now,
    };
    transaction.set(notifRef, notification);

    return booking;
  });

  logger.info("Booking created in pending state", {
    bookingId: resultBooking.id,
    userId: params.userId,
    amount: resultBooking.totalAmount,
  });

  return resultBooking;
}

export async function verifyAndConfirmProviderBooking(params: {
  bookingId: string;
  providerReference: string;
  status: (typeof BOOKING_STATUS)[keyof typeof BOOKING_STATUS];
  callerUid: string;
  callerRole: string;
  callerAgencyId?: string;
}): Promise<void> {
  const bookingRef = db.collection(COLLECTIONS.BOOKINGS).doc(params.bookingId);

  await db.runTransaction(async (transaction) => {
    const bookingDoc = await transaction.get(bookingRef);

    if (!bookingDoc.exists) {
      throw new AppError("not-found", "Booking not found.");
    }

    const currentBooking = bookingDoc.data() as Booking;

    // Enforce franchise boundary: franchise admin can only modify bookings for their own agency
    if (params.callerRole === "franchise_admin") {
      if (!params.callerAgencyId || currentBooking.agencyId !== params.callerAgencyId) {
        throw new AppError("permission-denied", "Franchise admin can only update bookings for their assigned agency.");
      }
    }

    // Prevent invalid status transitions from terminal states
    if (
      currentBooking.bookingStatus === BOOKING_STATUS.CANCELLED &&
      params.status !== BOOKING_STATUS.CANCELLED
    ) {
      throw new AppError("failed-precondition", "Cannot confirm a cancelled booking.");
    }
    if (
      currentBooking.bookingStatus === BOOKING_STATUS.REFUNDED &&
      params.status !== BOOKING_STATUS.REFUNDED
    ) {
      throw new AppError("failed-precondition", "Cannot modify a refunded booking.");
    }
    if (
      currentBooking.bookingStatus === BOOKING_STATUS.FAILED &&
      params.status === BOOKING_STATUS.CONFIRMED
    ) {
      throw new AppError("failed-precondition", "Cannot confirm a failed booking.");
    }

    const now = Date.now();
    const shouldReleasePackageCapacity =
      currentBooking.type === "package" &&
      (currentBooking.bookingStatus === BOOKING_STATUS.PENDING ||
        currentBooking.bookingStatus === BOOKING_STATUS.CONFIRMED) &&
      (params.status === BOOKING_STATUS.CANCELLED || params.status === BOOKING_STATUS.FAILED);

    // Read package before any writes inside transaction when releasing capacity
    let packageReleaseRef: FirebaseFirestore.DocumentReference | undefined;
    let nextBookedParticipants: number | undefined;
    if (shouldReleasePackageCapacity && currentBooking.targetId) {
      const pkgRef = db.collection(COLLECTIONS.TRAVEL_PACKAGES).doc(currentBooking.targetId);
      const pkgDoc = await transaction.get(pkgRef);
      if (pkgDoc.exists) {
        const pkgData = pkgDoc.data();
        if (typeof pkgData?.bookedParticipants === "number" && Number.isFinite(pkgData.bookedParticipants)) {
          const seatCount = Array.isArray(currentBooking.passengerDetails)
            ? currentBooking.passengerDetails.length
            : 0;
          packageReleaseRef = pkgRef;
          nextBookedParticipants = Math.max(0, pkgData.bookedParticipants - seatCount);
        }
      }
    }

    const updatePayload: Partial<Booking> = {
      bookingStatus: params.status,
      providerReference: params.providerReference,
      providerConfirmedAt: now,
      updatedAt: now,
    };

    if (packageReleaseRef && nextBookedParticipants !== undefined) {
      transaction.update(packageReleaseRef, {
        bookedParticipants: nextBookedParticipants,
        updatedAt: now,
      });
    }

    transaction.update(bookingRef, updatePayload);

    if (params.status !== currentBooking.bookingStatus) {
      const statusCopy: Partial<
        Record<(typeof BOOKING_STATUS)[keyof typeof BOOKING_STATUS], { title: string; body: string }>
      > = {
        [BOOKING_STATUS.CONFIRMED]: {
          title: "Booking confirmed",
          body: `Your booking for ${currentBooking.title} was confirmed by the provider.`,
        },
        [BOOKING_STATUS.FAILED]: {
          title: "Booking could not be completed",
          body: `Your booking for ${currentBooking.title} could not be completed by the provider.`,
        },
        [BOOKING_STATUS.CANCELLED]: {
          title: "Booking cancelled",
          body: `Your booking for ${currentBooking.title} was cancelled.`,
        },
      };

      const template = statusCopy[params.status];
      if (template) {
        const notifRef = db.collection(COLLECTIONS.NOTIFICATIONS).doc();
        const notification: NotificationItem = {
          id: notifRef.id,
          recipientUid: currentBooking.userId,
          title: template.title,
          body: template.body,
          category: "booking",
          relatedBookingId: currentBooking.id || params.bookingId,
          read: false,
          createdAt: now,
        };
        transaction.set(notifRef, notification);
      }
    }
  });

  await recordAuditLog({
    action: "PROVIDER_BOOKING_UPDATE",
    actorUid: params.callerUid,
    actorRole: params.callerRole,
    targetCollection: COLLECTIONS.BOOKINGS,
    targetId: params.bookingId,
    metadata: {
      newStatus: params.status,
      providerReference: params.providerReference,
    },
  });

  logger.info("Booking status updated via provider confirmation", {
    bookingId: params.bookingId,
    status: params.status,
  });
}

function assertBookingAccess(
  booking: Booking,
  callerUid: string,
  callerRole: string,
  callerAgencyId?: string
): void {
  if (callerRole === "main_admin") {
    return;
  }
  if (booking.userId === callerUid) {
    return;
  }
  if (
    callerRole === "franchise_admin" &&
    callerAgencyId &&
    booking.agencyId &&
    booking.agencyId === callerAgencyId
  ) {
    return;
  }
  throw new AppError("permission-denied", "Not authorized to access this booking.");
}

export async function getBookingById(params: {
  bookingId: string;
  callerUid: string;
  callerRole: string;
  callerAgencyId?: string;
}): Promise<Booking> {
  if (!params.bookingId?.trim()) {
    throw new AppError("invalid-argument", "bookingId is required.");
  }

  const bookingDoc = await db.collection(COLLECTIONS.BOOKINGS).doc(params.bookingId).get();
  if (!bookingDoc.exists) {
    throw new AppError("not-found", "Booking not found.");
  }

  const booking = bookingDoc.data() as Booking;
  assertBookingAccess(booking, params.callerUid, params.callerRole, params.callerAgencyId);
  return booking;
}

export async function listBookings(params: {
  callerUid: string;
  callerRole: string;
  callerAgencyId?: string;
  limit?: number;
}): Promise<Booking[]> {
  const safeLimit = Math.min(Math.max(Math.floor(params.limit ?? 20), 1), 100);
  let query: FirebaseFirestore.Query = db.collection(COLLECTIONS.BOOKINGS);

  if (params.callerRole === "main_admin") {
    // Main admin can list all bookings
  } else if (params.callerRole === "franchise_admin") {
    if (!params.callerAgencyId) {
      throw new AppError("permission-denied", "Franchise admin has no assigned agency.");
    }
    query = query.where("agencyId", "==", params.callerAgencyId);
  } else {
    query = query.where("userId", "==", params.callerUid);
  }

  const snapshot = await query.orderBy("createdAt", "desc").limit(safeLimit).get();
  return snapshot.docs.map((doc) => doc.data() as Booking);
}

export async function cancelBooking(params: {
  bookingId: string;
  callerUid: string;
  callerRole: string;
  callerAgencyId?: string;
  reason?: string;
}): Promise<Booking> {
  if (!params.bookingId?.trim()) {
    throw new AppError("invalid-argument", "bookingId is required.");
  }

  const bookingRef = db.collection(COLLECTIONS.BOOKINGS).doc(params.bookingId);
  const cancelledBooking = await db.runTransaction(async (transaction) => {
    const bookingDoc = await transaction.get(bookingRef);
    if (!bookingDoc.exists) {
      throw new AppError("not-found", "Booking not found.");
    }

    const currentBooking = bookingDoc.data() as Booking;
    assertBookingAccess(currentBooking, params.callerUid, params.callerRole, params.callerAgencyId);

    if (
      currentBooking.bookingStatus === BOOKING_STATUS.CANCELLED ||
      currentBooking.bookingStatus === BOOKING_STATUS.REFUNDED ||
      currentBooking.bookingStatus === BOOKING_STATUS.FAILED
    ) {
      throw new AppError(
        "failed-precondition",
        `Booking cannot be cancelled from status '${currentBooking.bookingStatus}'.`
      );
    }

    const now = Date.now();
    // Release package capacity atomically if this booking reserved seats
    let packageReleaseRef: FirebaseFirestore.DocumentReference | undefined;
    let nextBookedParticipants: number | undefined;
    if (currentBooking.type === "package" && currentBooking.targetId) {
      const pkgRef = db.collection(COLLECTIONS.TRAVEL_PACKAGES).doc(currentBooking.targetId);
      const pkgDoc = await transaction.get(pkgRef);
      if (pkgDoc.exists) {
        const pkgData = pkgDoc.data();
        if (typeof pkgData?.bookedParticipants === "number" && Number.isFinite(pkgData.bookedParticipants)) {
          const seatCount = Array.isArray(currentBooking.passengerDetails)
            ? currentBooking.passengerDetails.length
            : 0;
          packageReleaseRef = pkgRef;
          nextBookedParticipants = Math.max(0, pkgData.bookedParticipants - seatCount);
        }
      }
    }

    if (packageReleaseRef && nextBookedParticipants !== undefined) {
      transaction.update(packageReleaseRef, {
        bookedParticipants: nextBookedParticipants,
        updatedAt: now,
      });
    }

    // Never fabricate a refund/paid status without genuine payment gateway verification.
    const updates = {
      bookingStatus: BOOKING_STATUS.CANCELLED,
      updatedAt: now,
    };
    transaction.update(bookingRef, updates);

    const notifRef = db.collection(COLLECTIONS.NOTIFICATIONS).doc();
    const notification: NotificationItem = {
      id: notifRef.id,
      recipientUid: currentBooking.userId,
      title: "Booking cancelled",
      body: `Your booking for ${currentBooking.title} was cancelled.${params.reason ? ` Reason: ${params.reason}` : ""}`,
      category: "booking",
      relatedBookingId: currentBooking.id || params.bookingId,
      read: false,
      createdAt: now,
    };
    transaction.set(notifRef, notification);

    return {
      ...currentBooking,
      ...updates,
    };
  });

  await recordAuditLog({
    action: "BOOKING_CANCELLED",
    actorUid: params.callerUid,
    actorRole: params.callerRole,
    targetCollection: COLLECTIONS.BOOKINGS,
    targetId: params.bookingId,
    metadata: {
      reason: params.reason,
      previousPaymentStatus: cancelledBooking.paymentStatus,
    },
  });

  logger.info("Booking cancelled", {
    bookingId: params.bookingId,
    actorUid: params.callerUid,
  });

  return cancelledBooking;
}

