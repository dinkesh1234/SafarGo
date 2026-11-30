import { db } from "../config/firebase";
import { COLLECTIONS, BOOKING_STATUS, PAYMENT_STATUS } from "../constants";
import { Booking } from "../types";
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
  const idempotencyRef = db.collection(COLLECTIONS.IDEMPOTENCY_KEYS).doc(params.idempotencyKey);
  const bookingRef = db.collection(COLLECTIONS.BOOKINGS).doc();

  // Run in a Firestore transaction to ensure idempotency and atomic booking creation
  const resultBooking = await db.runTransaction(async (transaction) => {
    const existingKeyDoc = await transaction.get(idempotencyRef);
    if (existingKeyDoc.exists) {
      const existingData = existingKeyDoc.data();
      logger.warn("Duplicate booking request intercepted via idempotency key", {
        key: params.idempotencyKey,
        bookingId: existingData?.bookingId,
      });
      // Fetch and return the previously created booking
      const existingBookingDoc = await transaction.get(
        db.collection(COLLECTIONS.BOOKINGS).doc(existingData?.bookingId)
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

    const targetDoc = await transaction.get(db.collection(collectionName).doc(params.targetId));
    if (!targetDoc.exists) {
      throw new AppError("not-found", `${entityLabel} not found.`);
    }

    const rawPrice = targetDoc.data()?.[priceField];
    if (typeof rawPrice !== "number" || !Number.isFinite(rawPrice) || rawPrice <= 0) {
      throw new AppError("failed-precondition", `${entityLabel} does not have a valid positive price.`);
    }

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
      totalAmount,
      currency: params.currency || "USD",
      bookingStatus: BOOKING_STATUS.PENDING,
      paymentStatus: PAYMENT_STATUS.UNPAID,
      passengerDetails: params.passengers,
      createdAt: now,
      updatedAt: now,
    };

    // Store idempotency record
    transaction.set(idempotencyRef, {
      bookingId: bookingRef.id,
      userId: params.userId,
      createdAt: now,
    });

    // Store booking
    transaction.set(bookingRef, booking);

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
  const bookingDoc = await bookingRef.get();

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

  // Prevent invalid status transitions
  if (currentBooking.bookingStatus === BOOKING_STATUS.CANCELLED) {
    throw new AppError("failed-precondition", "Cannot confirm a cancelled booking.");
  }

  const updatePayload: Partial<Booking> = {
    bookingStatus: params.status,
    providerReference: params.providerReference,
    providerConfirmedAt: Date.now(),
    updatedAt: Date.now(),
  };

  if (params.status === BOOKING_STATUS.CONFIRMED) {
    updatePayload.paymentStatus = PAYMENT_STATUS.PAID;
  }

  await bookingRef.update(updatePayload);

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

