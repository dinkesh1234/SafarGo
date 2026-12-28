import * as admin from "firebase-admin";
import * as crypto from "crypto";
import { db, auth, getEnvironmentConfig } from "../config/firebase";
import { COLLECTIONS, ROLES, UserRole } from "../constants";
import { UserProfile } from "../types";
import { AppError } from "../utils/errors";
import { recordAuditLog } from "../middleware/audit";
import { logger } from "../utils/logger";

function isAlreadyExistsError(err: unknown): boolean {
  if (!err || typeof err !== "object") return false;
  const record = err as { code?: unknown; message?: unknown };
  return (
    record.code === 6 ||
    record.code === "already-exists" ||
    record.code === "ALREADY_EXISTS" ||
    (typeof record.message === "string" && record.message.toUpperCase().includes("ALREADY_EXISTS"))
  );
}

export async function initializeUserProfile(userRecord: {
  uid: string;
  email?: string;
  displayName?: string;
  phoneNumber?: string;
}): Promise<{ created: boolean; durationMs: number }> {
  const startedAt = Date.now();
  const userRef = db.collection(COLLECTIONS.USERS).doc(userRecord.uid);
  const now = startedAt;

  const profile: UserProfile = {
    uid: userRecord.uid,
    email: userRecord.email || "",
    displayName: userRecord.displayName || "SafarGo Traveler",
    phoneNumber: userRecord.phoneNumber,
    role: ROLES.CUSTOMER,
    preferences: {
      currency: "USD",
      language: "en",
      theme: "system",
      notificationsEnabled: true,
    },
    emergencyContacts: [],
    disabled: false,
    createdAt: now,
    updatedAt: now,
  };

  // Use atomic create() for zero-read idempotency: retries will not overwrite
  // updated preferences, createdAt, or promoted custom roles.
  try {
    await userRef.create(profile);
  } catch (err) {
    if (isAlreadyExistsError(err)) {
      // Repair path: if a prior invocation created the Firestore doc but failed
      // before setting custom claims, populate the missing role claim without
      // overwriting or downgrading an existing promoted role.
      if (typeof auth.getUser === "function") {
        try {
          const authUser = await auth.getUser(userRecord.uid);
          if (!authUser.customClaims?.role) {
            const existingDoc = await userRef.get();
            const existingData = existingDoc.data() as Partial<UserProfile> | undefined;
            const roleToRestore = existingData?.role || ROLES.CUSTOMER;
            const claims: Record<string, unknown> = { role: roleToRestore };
            if (existingData?.agencyId) {
              claims.agencyId = existingData.agencyId;
            }
            await auth.setCustomUserClaims(userRecord.uid, claims);
            logger.info("Repaired missing custom claims on retry", {
              uid: userRecord.uid,
              role: roleToRestore,
            });
          }
        } catch (repairErr) {
          logger.error("Failed to verify/repair custom claims on retry", {
            uid: userRecord.uid,
            error: repairErr instanceof Error ? repairErr.message : String(repairErr),
          });
        }
      }
      const durationMs = Date.now() - startedAt;
      logger.info("User profile already initialized; skipping duplicate provisioning", {
        uid: userRecord.uid,
        durationMs,
      });
      return { created: false, durationMs };
    }
    throw err;
  }

  await auth.setCustomUserClaims(userRecord.uid, { role: ROLES.CUSTOMER });
  const durationMs = Date.now() - startedAt;
  logger.info("Initialized user profile and claims", { uid: userRecord.uid, durationMs });
  return { created: true, durationMs };
}

export async function updateUserProfile(
  uid: string,
  data: {
    displayName?: string;
    phoneNumber?: string;
    preferences?: Partial<UserProfile["preferences"]>;
    emergencyContacts?: UserProfile["emergencyContacts"];
  }
): Promise<void> {
  const startedAt = Date.now();
  const updatePayload: Record<string, unknown> = {
    updatedAt: startedAt,
  };

  if (data.displayName !== undefined) updatePayload.displayName = data.displayName;
  if (data.phoneNumber !== undefined) updatePayload.phoneNumber = data.phoneNumber;
  if (data.preferences !== undefined) updatePayload.preferences = data.preferences;
  if (data.emergencyContacts !== undefined) updatePayload.emergencyContacts = data.emergencyContacts;

  await db.collection(COLLECTIONS.USERS).doc(uid).set(updatePayload, { merge: true });
  logger.info("User profile updated", { uid, durationMs: Date.now() - startedAt });
}

function safeTimingCompare(input: string, target: string): boolean {
  const inputBuf = Buffer.from(input, "utf8");
  const targetBuf = Buffer.from(target, "utf8");
  if (inputBuf.length !== targetBuf.length) {
    return false;
  }
  return crypto.timingSafeEqual(inputBuf, targetBuf);
}

export async function bootstrapMainAdmin(callerUid: string, secret: string): Promise<{ success: boolean; message: string }> {
  const config = getEnvironmentConfig();
  if (!config.bootstrapSecret || config.bootstrapSecret.trim() === "") {
    throw new AppError("failed-precondition", "Admin bootstrap secret is not configured in the backend environment.");
  }

  const lockRef = db.collection("system_config").doc("bootstrap_lock");

  // Run atomically in a transaction to prevent race conditions and brute-force attacks
  await db.runTransaction(async (transaction) => {
    const lockDoc = await transaction.get(lockRef);
    const lockData = lockDoc.data() || { isBootstrapped: false, failedAttempts: 0 };

    if (lockData.isBootstrapped) {
      throw new AppError("already-exists", "Main Admin is already initialized. Bootstrap is locked.");
    }

    // Rate-limiting / lockout against brute force attempts (max 5 failed attempts)
    if ((lockData.failedAttempts || 0) >= 5) {
      logger.error("Bootstrap permanently locked due to excessive failed attempts", { callerUid });
      throw new AppError("resource-exhausted", "Bootstrap locked due to excessive failed attempts. Contact system owner.");
    }

    const isValidSecret = safeTimingCompare(secret, config.bootstrapSecret);
    if (!isValidSecret) {
      const newAttempts = (lockData.failedAttempts || 0) + 1;
      transaction.set(lockRef, {
        isBootstrapped: false,
        failedAttempts: newAttempts,
        lastFailedAt: Date.now(),
        lastFailedUid: callerUid,
      }, { merge: true });

      logger.warn(`Failed bootstrap attempt ${newAttempts}/5`, { callerUid });
      throw new AppError("permission-denied", "Invalid bootstrap credentials.");
    }

    // Secret is valid - seal bootstrap lock permanently
    transaction.set(lockRef, {
      isBootstrapped: true,
      bootstrappedBy: callerUid,
      bootstrappedAt: Date.now(),
      failedAttempts: 0,
    });
  });

  // Promote caller to Main Admin
  await auth.setCustomUserClaims(callerUid, { role: ROLES.MAIN_ADMIN });
  await db.collection(COLLECTIONS.USERS).doc(callerUid).set(
    {
      role: ROLES.MAIN_ADMIN,
      updatedAt: Date.now(),
    },
    { merge: true }
  );

  await recordAuditLog({
    action: "BOOTSTRAP_MAIN_ADMIN",
    actorUid: callerUid,
    actorRole: ROLES.MAIN_ADMIN,
    targetCollection: COLLECTIONS.USERS,
    targetId: callerUid,
    metadata: { note: "Initial system owner bootstrap completed atomically" },
  });

  return {
    success: true,
    message: "Main Admin bootstrap completed successfully. Secure your bootstrap credentials immediately.",
  };
}

export async function setUserRole(params: {
  callerUid: string;
  callerRole: string;
  targetUid: string;
  role: UserRole;
  agencyId?: string;
}): Promise<void> {
  if (params.callerRole !== ROLES.MAIN_ADMIN) {
    throw new AppError("permission-denied", "Only Main Admins may assign roles.");
  }

  if (params.role === ROLES.FRANCHISE_ADMIN && !params.agencyId) {
    throw new AppError("invalid-argument", "An agencyId is mandatory when assigning the franchise_admin role.");
  }

  const claims: Record<string, unknown> = { role: params.role };
  if (params.agencyId) {
    claims.agencyId = params.agencyId;
  }

  const updatePayload: Record<string, unknown> = {
    role: params.role,
    agencyId: params.agencyId ? params.agencyId : admin.firestore.FieldValue.delete(),
    updatedAt: Date.now(),
  };

  const [claimsResult, profileResult] = await Promise.allSettled([
    auth.setCustomUserClaims(params.targetUid, claims),
    db.collection(COLLECTIONS.USERS).doc(params.targetUid).set(updatePayload, { merge: true }),
  ]);

  if (claimsResult.status === "rejected" || profileResult.status === "rejected") {
    logger.error("Partial failure in setUserRole", {
      targetUid: params.targetUid,
      role: params.role,
      claimsUpdated: claimsResult.status === "fulfilled",
      profileUpdated: profileResult.status === "fulfilled",
    });
    if (claimsResult.status === "rejected") {
      throw claimsResult.reason;
    }
    if (profileResult.status === "rejected") {
      throw profileResult.reason;
    }
  }

  await recordAuditLog({
    action: "ASSIGN_ROLE",
    actorUid: params.callerUid,
    actorRole: params.callerRole,
    targetCollection: COLLECTIONS.USERS,
    targetId: params.targetUid,
    metadata: { newRole: params.role, agencyId: params.agencyId },
  });
}

export async function handleAccountDeletionRequest(callerUid: string): Promise<void> {
  const userRef = db.collection(COLLECTIONS.USERS).doc(callerUid);
  const userDoc = await userRef.get();

  if (!userDoc.exists) {
    throw new AppError("not-found", "User profile not found.");
  }

  const actualRole = (userDoc.data()?.role as string) || ROLES.CUSTOMER;

  // Soft-delete profile, disable Auth user, and revoke refresh tokens in parallel
  // with explicit partial-failure reporting.
  const [profileResult, disableResult, revokeResult] = await Promise.allSettled([
    userRef.set(
      {
        displayName: "Deleted User",
        email: "deleted@safargo.internal",
        phoneNumber: null,
        emergencyContacts: [],
        disabled: true,
        updatedAt: Date.now(),
      },
      { merge: true }
    ),
    auth.updateUser(callerUid, { disabled: true }),
    auth.revokeRefreshTokens(callerUid),
  ]);

  if (
    profileResult.status === "rejected" ||
    disableResult.status === "rejected" ||
    revokeResult.status === "rejected"
  ) {
    logger.error("Partial failure in handleAccountDeletionRequest", {
      callerUid,
      profileRedacted: profileResult.status === "fulfilled",
      authDisabled: disableResult.status === "fulfilled",
      tokensRevoked: revokeResult.status === "fulfilled",
    });
    const firstFailure = [disableResult, revokeResult, profileResult].find(
      (r): r is PromiseRejectedResult => r.status === "rejected"
    );
    throw firstFailure ? firstFailure.reason : new Error("Account deletion incomplete.");
  }

  await recordAuditLog({
    action: "ACCOUNT_DELETION_REQUESTED",
    actorUid: callerUid,
    actorRole: actualRole,
    targetCollection: COLLECTIONS.USERS,
    targetId: callerUid,
    metadata: { note: "Personal details redacted; account disabled; refresh tokens revoked" },
  });
}
