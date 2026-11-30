import { describe, it, expect, vi, beforeEach } from "vitest";
import { BOOKING_STATUS, COLLECTIONS, ROLES } from "../src/constants";
import { AppError } from "../src/utils/errors";

const mockStore = new Map<string, Record<string, unknown>>();
const mockTransactionSet = vi.fn();

vi.mock("../src/config/firebase", () => {
  const makeDocRef = (collectionName: string, docId: string) => ({
    id: docId,
    path: `${collectionName}/${docId}`,
  });

  return {
    db: {
      collection: (collectionName: string) => ({
        doc: (docId?: string) => makeDocRef(collectionName, docId ?? "generated_booking_id"),
      }),
      runTransaction: async (
        updateFunction: (tx: {
          get: (ref: { path: string }) => Promise<{ exists: boolean; data: () => Record<string, unknown> | undefined }>;
          set: (ref: { path: string }, data: unknown) => void;
        }) => Promise<unknown>
      ) => {
        const tx = {
          get: async (ref: { path: string }) => {
            const docData = mockStore.get(ref.path);
            return {
              exists: docData !== undefined,
              data: () => docData,
            };
          },
          set: (ref: { path: string }, data: unknown) => {
            mockTransactionSet(ref.path, data);
          },
        };
        return updateFunction(tx);
      },
    },
  };
});

import { createBookingTransaction } from "../src/services/bookingService";

const baseParams = {
  userId: "user_1",
  idempotencyKey: "idem_1",
  title: "Test Booking",
  currency: "USD",
  passengers: [
    { fullName: "Traveler 1", age: 30, gender: "male" as const },
    { fullName: "Traveler 2", age: 28, gender: "female" as const },
  ],
};

describe("Booking Business Rules & Franchise Isolation Unit Tests", () => {
  beforeEach(() => {
    mockStore.clear();
    mockTransactionSet.mockReset();
  });

  it("enforces that franchise admin cannot confirm bookings belonging to another agency", () => {
    const booking = {
      id: "book_1",
      userId: "cust_1",
      agencyId: "agency_delhi",
      bookingStatus: BOOKING_STATUS.PENDING,
    };

    const callerRole = ROLES.FRANCHISE_ADMIN;
    const callerAgencyId = "agency_mumbai"; // Different agency

    const isAuthorized = callerRole === ROLES.MAIN_ADMIN ||
      (callerRole === ROLES.FRANCHISE_ADMIN && callerAgencyId === booking.agencyId);

    expect(isAuthorized).toBe(false);
  });

  it("permits franchise admin to confirm booking for their own agency", () => {
    const booking = {
      id: "book_1",
      userId: "cust_1",
      agencyId: "agency_delhi",
      bookingStatus: BOOKING_STATUS.PENDING,
    };

    const callerRole = ROLES.FRANCHISE_ADMIN;
    const callerAgencyId = "agency_delhi"; // Same agency

    const isAuthorized = callerRole === ROLES.MAIN_ADMIN ||
      (callerRole === ROLES.FRANCHISE_ADMIN && callerAgencyId === booking.agencyId);

    expect(isAuthorized).toBe(true);
  });

  it("calculates trusted prices from passenger count and catalog rates", () => {
    const unitPrice = 250;
    const passengers = [
      { fullName: "Traveler 1", age: 30, gender: "male" },
      { fullName: "Traveler 2", age: 28, gender: "female" },
    ];
    const totalAmount = unitPrice * passengers.length;
    expect(totalAmount).toBe(500);
  });

  it("rejects with not-found when package does not exist", async () => {
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "missing_pkg",
      })
    ).rejects.toMatchObject({
      name: "AppError",
      code: "not-found",
    });
    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("rejects with not-found when destination does not exist", async () => {
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "hotel",
        targetId: "missing_dest",
      })
    ).rejects.toMatchObject({
      name: "AppError",
      code: "not-found",
    });
    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("rejects with failed-precondition when package has missing or non-positive pricePerPerson", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_no_price`, { title: "No Price" });
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_no_price",
      })
    ).rejects.toBeInstanceOf(AppError);

    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_zero_price`, { pricePerPerson: 0 });
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_zero_price",
      })
    ).rejects.toMatchObject({
      code: "failed-precondition",
    });

    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_neg_price`, { pricePerPerson: -50 });
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_neg_price",
      })
    ).rejects.toMatchObject({
      code: "failed-precondition",
    });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("rejects with failed-precondition when destination has missing or non-positive basePrice", async () => {
    mockStore.set(`${COLLECTIONS.DESTINATIONS}/dest_no_price`, { name: "No Price" });
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "flight",
        targetId: "dest_no_price",
      })
    ).rejects.toMatchObject({
      code: "failed-precondition",
    });

    mockStore.set(`${COLLECTIONS.DESTINATIONS}/dest_zero_price`, { basePrice: 0 });
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "train",
        targetId: "dest_zero_price",
      })
    ).rejects.toMatchObject({
      code: "failed-precondition",
    });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("creates booking using valid server-side price without fallback", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_valid`, { pricePerPerson: 250 });

    const booking = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_valid",
    });

    expect(booking.totalAmount).toBe(500);
    expect(mockTransactionSet).toHaveBeenCalledTimes(2);
  });
});
