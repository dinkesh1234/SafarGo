import { describe, it, expect } from "vitest";
import { assertRole, assertMainAdmin, assertFranchiseAccess, AuthenticatedUser } from "../src/middleware/auth";
import { AppError } from "../src/utils/errors";
import { ROLES } from "../src/constants";
import { sanitizeObject } from "../src/utils/logger";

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

