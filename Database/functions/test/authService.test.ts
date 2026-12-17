import { describe, it, expect, vi, beforeEach } from "vitest";
import { assertRole, assertMainAdmin, assertFranchiseAccess, AuthenticatedUser } from "../src/middleware/auth";
import { AppError } from "../src/utils/errors";
import { COLLECTIONS, ROLES } from "../src/constants";
import { sanitizeObject } from "../src/utils/logger";

const mockUsers = new Map<string, Record<string, unknown>>();
const mockSetCustomUserClaims = vi.fn();
const mockUpdateUser = vi.fn();
const mockRevokeRefreshTokens = vi.fn();
const mockAuditLog = vi.fn();

vi.mock("../src/middleware/audit", () => ({
  recordAuditLog: (...args: unknown[]) => mockAuditLog(...args),
}));

vi.mock("../src/config/firebase", () => ({
  db: {
    collection: (collectionName: string) => ({
      doc: (docId: string) => ({
        get: async () => {
          const data = collectionName === COLLECTIONS.USERS ? mockUsers.get(docId) : undefined;
          return { exists: data !== undefined, data: () => data };
        },
        set: async (data: Record<string, unknown>, opts?: { merge?: boolean }) => {
          if (collectionName === COLLECTIONS.USERS) {
            const existing = opts?.merge ? mockUsers.get(docId) || {} : {};
            mockUsers.set(docId, { ...existing, ...data });
          }
        },
      }),
    }),
  },
  auth: {
    setCustomUserClaims: (...args: unknown[]) => mockSetCustomUserClaims(...args),
    updateUser: (...args: unknown[]) => mockUpdateUser(...args),
    revokeRefreshTokens: (...args: unknown[]) => mockRevokeRefreshTokens(...args),
  },
  getEnvironmentConfig: () => ({
    environment: "test",
    projectId: "safargo-test",
    bootstrapSecret: "",
  }),
}));

import {
  handleAccountDeletionRequest,
  initializeUserProfile,
  setUserRole,
} from "../src/services/authService";

describe("Authorization & Security Middleware Tests", () => {
  it("should permit action when user possesses required role", () => {
    const adminUser: AuthenticatedUser = {
      uid: "adm_1",
      role: ROLES.MAIN_ADMIN,
    };
    expect(() => assertMainAdmin(adminUser)).not.toThrow();
  });

  it("should block action with AppError permission-denied when user lacks role", () => {
    const customerUser: AuthenticatedUser = {
      uid: "cust_1",
      role: ROLES.CUSTOMER,
    };
    expect(() => assertMainAdmin(customerUser)).toThrowError(AppError);
  });

  it("should allow franchise admin access only to their assigned agency", () => {
    const franchiseUser: AuthenticatedUser = {
      uid: "fran_1",
      role: ROLES.FRANCHISE_ADMIN,
      agencyId: "agency_delhi",
    };

    // Same agency -> allowed
    expect(() => assertFranchiseAccess(franchiseUser, "agency_delhi")).not.toThrow();

    // Different agency -> blocked
    expect(() => assertFranchiseAccess(franchiseUser, "agency_mumbai")).toThrowError(AppError);
  });

  it("should permit Main Admin cross-agency oversight", () => {
    const mainAdmin: AuthenticatedUser = {
      uid: "main_1",
      role: ROLES.MAIN_ADMIN,
    };
    expect(() => assertFranchiseAccess(mainAdmin, "agency_mumbai")).not.toThrow();
  });

  it("should redact sensitive fields in logger", () => {
    const sensitivePayload = {
      user: "test@example.com",
      password: "SuperSecretPassword123",
      apiKey: "secret_live_abcdef123456",
      auth_token: "jwt.token.here",
      normalField: "visible data",
      payment: {
        cardNumber: "4111 2222 3333 4444",
        cvv: "123",
      },
    };

    const sanitized = sanitizeObject(sensitivePayload);
    expect(sanitized.password).toBe("[REDACTED]");
    expect(sanitized.apiKey).toBe("[REDACTED]");
    expect(sanitized.auth_token).toBe("[REDACTED]");
    expect(sanitized.normalField).toBe("visible data");
    expect((sanitized.payment as Record<string, unknown>).cvv).toBe("[REDACTED]");
  });
});

describe("Auth Service Profile, Role & Account Deletion Tests", () => {
  beforeEach(() => {
    mockUsers.clear();
    mockSetCustomUserClaims.mockReset();
    mockUpdateUser.mockReset();
    mockAuditLog.mockReset();
  });

  it("initializes default customer profile and claims on user creation", async () => {
    await initializeUserProfile({
      uid: "new_user_1",
      email: "traveler@example.com",
    });

    const saved = mockUsers.get("new_user_1");
    expect(saved).toMatchObject({
      uid: "new_user_1",
      email: "traveler@example.com",
      displayName: "SafarGo Traveler",
      role: ROLES.CUSTOMER,
      disabled: false,
    });
    expect(mockSetCustomUserClaims).toHaveBeenCalledWith("new_user_1", { role: ROLES.CUSTOMER });
  });

  it("enforces main_admin authorization and agencyId validation in setUserRole", async () => {
    await expect(
      setUserRole({
        callerUid: "cust_1",
        callerRole: ROLES.CUSTOMER,
        targetUid: "target_1",
        role: ROLES.MAIN_ADMIN,
      })
    ).rejects.toMatchObject({ code: "permission-denied" });

    await expect(
      setUserRole({
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
        targetUid: "target_1",
        role: ROLES.FRANCHISE_ADMIN,
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });

    await setUserRole({
      callerUid: "admin_1",
      callerRole: ROLES.MAIN_ADMIN,
      targetUid: "target_1",
      role: ROLES.FRANCHISE_ADMIN,
      agencyId: "agency_delhi",
    });

    expect(mockSetCustomUserClaims).toHaveBeenCalledWith("target_1", {
      role: ROLES.FRANCHISE_ADMIN,
      agencyId: "agency_delhi",
    });
    expect(mockUsers.get("target_1")).toMatchObject({
      role: ROLES.FRANCHISE_ADMIN,
      agencyId: "agency_delhi",
    });
    expect(mockAuditLog).toHaveBeenCalledTimes(1);
  });

  it("redacts user profile and disables Auth user on account deletion request", async () => {
    await expect(handleAccountDeletionRequest("missing_uid")).rejects.toMatchObject({
      code: "not-found",
    });

    mockUsers.set("user_del", {
      uid: "user_del",
      email: "real@example.com",
      displayName: "Real Name",
      disabled: false,
    });

    await handleAccountDeletionRequest("user_del");

    expect(mockUsers.get("user_del")).toMatchObject({
      displayName: "Deleted User",
      email: "deleted@safargo.internal",
      disabled: true,
    });
    expect(mockUpdateUser).toHaveBeenCalledWith("user_del", { disabled: true });
    expect(mockRevokeRefreshTokens).toHaveBeenCalledWith("user_del");
    expect(mockAuditLog).toHaveBeenCalledTimes(1);
  });
});

