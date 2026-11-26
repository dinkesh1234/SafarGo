import { CallableRequest } from "firebase-functions/v2/https";
import { AppError } from "../utils/errors";
import { ROLES, UserRole } from "../constants";

export interface AuthenticatedUser {
  uid: string;
  email?: string;
  role: UserRole;
  agencyId?: string;
}

export function assertAuthenticated(request: CallableRequest<unknown>): AuthenticatedUser {
  if (!request.auth || !request.auth.uid) {
    throw new AppError("unauthenticated", "Authentication is required to perform this action.");
  }

  const token = request.auth.token || {};
  const role = (token.role as UserRole) || ROLES.CUSTOMER;
  const agencyId = (token.agencyId as string) || undefined;

  return {
    uid: request.auth.uid,
    email: token.email,
    role,
    agencyId,
  };
}

export function assertRole(user: AuthenticatedUser, allowedRoles: UserRole[]): void {
  if (!allowedRoles.includes(user.role)) {
    throw new AppError(
      "permission-denied",
      `Insufficient permissions. Required role: [${allowedRoles.join(", ")}], caller role: [${user.role}].`
    );
  }
}

export function assertMainAdmin(user: AuthenticatedUser): void {
  assertRole(user, [ROLES.MAIN_ADMIN]);
}

export function assertFranchiseAccess(user: AuthenticatedUser, targetAgencyId: string): void {
  if (user.role === ROLES.MAIN_ADMIN) {
    return; // Main Admin has cross-agency oversight
  }
  if (user.role === ROLES.FRANCHISE_ADMIN) {
    if (!user.agencyId || user.agencyId !== targetAgencyId) {
      throw new AppError("permission-denied", "Cross-agency access is strictly prohibited.");
    }
    return;
  }
  throw new AppError("permission-denied", "Agency administrative privileges required.");
}

/**
 * App Check validation helper.
 * When App Check is enforced, non-emulator environments reject calls without valid App Check tokens.
 */
export function verifyAppCheck(request: CallableRequest<unknown>, enforce = false): void {
  if (enforce && !request.app) {
    throw new AppError("failed-precondition", "App Check verification failed. Unrecognized client.");
  }
}

