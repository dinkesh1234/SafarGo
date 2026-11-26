import { describe, it, expect } from "vitest";
import {
  UpdateProfileSchema,
  SetUserRoleSchema,
  BootstrapAdminSchema,
  CreateAgencySchema,
  CreateTripSchema,
  CreateBookingSchema,
  CreateGroupExpenseSchema,
  UpdateLiveLocationSchema,
  AiItineraryRequestSchema,
} from "../src/validators";

describe("Input Validators Unit Test Suite", () => {
  describe("UpdateProfileSchema", () => {
    it("should accept valid profile updates", () => {
      const valid = {
        displayName: "SafarGo Explorer",
        phoneNumber: "+14155552671",
        preferences: {
          currency: "EUR",
          language: "fr",
          theme: "dark",
          notificationsEnabled: false,
        },
      };
      const result = UpdateProfileSchema.safeParse(valid);
      expect(result.success).toBe(true);
    });

    it("should reject invalid phone numbers", () => {
      const invalid = {
        phoneNumber: "not-a-number",
      };
      const result = UpdateProfileSchema.safeParse(invalid);
      expect(result.success).toBe(false);
    });
  });

  describe("SetUserRoleSchema", () => {
    it("should accept valid role assignments", () => {
      const valid = {
        targetUid: "usr_12345",
        role: "main_admin",
      };
      const result = SetUserRoleSchema.safeParse(valid);
      expect(result.success).toBe(true);
    });

    it("should reject unauthorized roles", () => {
      const invalid = {
        targetUid: "usr_12345",
        role: "super_root_admin",
      };
      const result = SetUserRoleSchema.safeParse(invalid);
      expect(result.success).toBe(false);
    });
  });

  describe("BootstrapAdminSchema", () => {
    it("should enforce minimum secret length", () => {
      const tooShort = { secret: "12345" };
      expect(BootstrapAdminSchema.safeParse(tooShort).success).toBe(false);

      const validSecret = { secret: "secure_bootstrap_key_123456789" };
      expect(BootstrapAdminSchema.safeParse(validSecret).success).toBe(true);
    });
  });

  describe("CreateAgencySchema", () => {
    it("should validate and uppercase agency code", () => {
      const valid = {
        name: "Alpine Safar Travel",
        code: "ALPINE",
        address: "123 Glacier Way, Zermatt",
        contactEmail: "contact@alpine-safar.com",
        contactPhone: "+41791234567",
        commissionRate: 12.5,
      };
      const result = CreateAgencySchema.safeParse(valid);
      expect(result.success).toBe(true);
    });

    it("should reject invalid emails", () => {
      const invalid = {
        name: "Alpine Safar Travel",
        code: "ALPINE",
        address: "123 Glacier Way",
        contactEmail: "invalid-email-address",
        contactPhone: "+41791234567",
      };
      expect(CreateAgencySchema.safeParse(invalid).success).toBe(false);
    });
  });

  describe("CreateTripSchema", () => {
    it("should require valid date formats YYYY-MM-DD", () => {
      const valid = {
        title: "Kashmir Autumn Tour",
        destination: "Srinagar, Kashmir",
        startDate: "2026-10-15",
        endDate: "2026-10-22",
        visibility: "private",
      };
      expect(CreateTripSchema.safeParse(valid).success).toBe(true);

      const invalidDate = {
        ...valid,
        startDate: "15/10/2026",
      };
      expect(CreateTripSchema.safeParse(invalidDate).success).toBe(false);
    });
  });

  describe("CreateBookingSchema", () => {
    it("should require an idempotency key of at least 16 characters", () => {
      const valid = {
        idempotencyKey: "idem_key_unique_1234567890",
        type: "package",
        targetId: "pkg_kashmir_01",
        title: "Kashmir 7-Day Experience",
        passengers: [
          {
            fullName: "John Traveler",
            age: 32,
            gender: "male",
          },
        ],
      };
      expect(CreateBookingSchema.safeParse(valid).success).toBe(true);

      const invalidKey = {
        ...valid,
        idempotencyKey: "short",
      };
      expect(CreateBookingSchema.safeParse(invalidKey).success).toBe(false);
    });
  });

  describe("CreateGroupExpenseSchema", () => {
    it("should validate expense payload structure", () => {
      const valid = {
        tripId: "trip_999",
        title: "Dinner at Lake Palace",
        amount: 150,
        currency: "USD",
        splitBetween: [
          { userId: "usr_1", shareAmount: 75 },
          { userId: "usr_2", shareAmount: 75 },
        ],
      };
      expect(CreateGroupExpenseSchema.safeParse(valid).success).toBe(true);
    });
  });

  describe("UpdateLiveLocationSchema", () => {
    it("should validate latitude and longitude boundaries", () => {
      const valid = {
        latitude: 34.0837,
        longitude: 74.7973,
        accuracyMeters: 10,
        authorizedRecipientUids: ["usr_friend_1", "usr_friend_2"],
        durationMinutes: 120,
      };
      expect(UpdateLiveLocationSchema.safeParse(valid).success).toBe(true);

      const outOfBoundsLat = {
        ...valid,
        latitude: 95.0, // Invalid latitude > 90
      };
      expect(UpdateLiveLocationSchema.safeParse(outOfBoundsLat).success).toBe(false);
    });
  });

  describe("AiItineraryRequestSchema", () => {
    it("should accept valid AI prompts and enforce duration bounds", () => {
      const valid = {
        destination: "Tokyo, Japan",
        durationDays: 7,
        budgetTier: "moderate",
        travelStyle: ["culture", "food"],
      };
      expect(AiItineraryRequestSchema.safeParse(valid).success).toBe(true);

      const exceedsMaxDays = {
        ...valid,
        durationDays: 45, // Exceeds max 30 days
      };
      expect(AiItineraryRequestSchema.safeParse(exceedsMaxDays).success).toBe(false);
    });
  });
});

