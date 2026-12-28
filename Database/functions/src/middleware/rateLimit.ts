import { db } from "../config/firebase";
import { AppError } from "../utils/errors";
import { logger } from "../utils/logger";

export interface RateLimitOptions {
  /** Logical endpoint or action name (e.g., "createBooking"). */
  action: string;
  /** Caller identifier (typically Firebase Auth UID). */
  identifier: string;
  /** Maximum requests allowed within windowMs. */
  maxRequests: number;
  /** Window size in milliseconds. */
  windowMs: number;
}

const RATE_LIMITS_COLLECTION = "rate_limits";

/**
 * Free, zero-dependency, Firestore-backed transactional fixed-window rate limiter.
 * The `rate_limits` collection is server-only under default-deny Firestore rules.
 */
export async function assertRateLimit(options: RateLimitOptions): Promise<void> {
  const { action, identifier, maxRequests, windowMs } = options;
  if (!action || !identifier || maxRequests <= 0 || windowMs <= 0) {
    return;
  }

  const safeDocId = `${action}_${identifier}`.replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 200);
  const limitRef = db.collection(RATE_LIMITS_COLLECTION).doc(safeDocId);
  const now = Date.now();

  await db.runTransaction(async (transaction) => {
    const snap = await transaction.get(limitRef);
    const data = snap.data() as { count?: number; windowStart?: number } | undefined;

    const windowStart = typeof data?.windowStart === "number" ? data.windowStart : 0;
    const count = typeof data?.count === "number" ? data.count : 0;
    const windowExpired = now - windowStart >= windowMs;

    if (windowExpired || !snap.exists) {
      transaction.set(limitRef, {
        action,
        identifier,
        count: 1,
        windowStart: now,
        expiresAt: now + windowMs,
        updatedAt: now,
      });
      return;
    }

    if (count >= maxRequests) {
      logger.warn("Rate limit exceeded", { action, identifier, count, maxRequests, windowMs });
      throw new AppError(
        "resource-exhausted",
        "Too many requests. Please wait a moment and try again."
      );
    }

    transaction.set(
      limitRef,
      {
        action,
        identifier,
        count: count + 1,
        windowStart,
        expiresAt: windowStart + windowMs,
        updatedAt: now,
      },
      { merge: true }
    );
  });
}
