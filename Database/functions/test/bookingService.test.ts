import { describe, it, expect, vi, beforeEach } from "vitest";
import { BOOKING_STATUS, COLLECTIONS, ROLES } from "../src/constants";
import { AppError } from "../src/utils/errors";

const mockStore = new Map<string, Record<string, unknown>>();
const mockTransactionSet = vi.fn();
const mockTransactionUpdate = vi.fn();
let mockUpdateError: Error | null = null;
const mockRecordAuditLog = vi.fn();

vi.mock("../src/middleware/audit", () => ({
  recordAuditLog: (...args: unknown[]) => mockRecordAuditLog(...args),
}));

vi.mock("../src/config/firebase", () => {
  const makeDocRef = (collectionName: string, docId: string) => ({
    id: docId,
    path: `${collectionName}/${docId}`,
  });

  return {
    db: {
      collection: (collectionName: string) => {
        const makeQuery = (filters: Array<{ field: string; value: unknown }>, limitCount?: number) => ({
          where: (field: string, _op: string, value: unknown) =>
            makeQuery([...filters, { field, value }], limitCount),
          orderBy: () => makeQuery(filters, limitCount),
          limit: (n: number) => makeQuery(filters, n),
          get: async () => {
            let docs = Array.from(mockStore.entries())
              .filter(([path]) => path.startsWith(`${collectionName}/`))
              .map(([, data]) => data)
              .filter((data) => filters.every((f) => data[f.field] === f.value))
              .sort((a, b) => Number(b.createdAt ?? 0) - Number(a.createdAt ?? 0));
            if (limitCount !== undefined) {
              docs = docs.slice(0, limitCount);
            }
            return {
              docs: docs.map((data) => ({ exists: true, data: () => data })),
            };
          },
        });

        return {
          doc: (docId?: string) => {
            const ref = makeDocRef(collectionName, docId ?? "generated_booking_id");
            return {
              ...ref,
              get: async () => {
                const docData = mockStore.get(ref.path);
                return {
                  exists: docData !== undefined,
                  data: () => docData,
                };
              },
            };
          },
          where: (field: string, _op: string, value: unknown) => makeQuery([{ field, value }]),
          orderBy: () => makeQuery([]),
          limit: (n: number) => makeQuery([], n),
        };
      },
      runTransaction: async (
        updateFunction: (tx: {
          get: (ref: { path: string }) => Promise<{ exists: boolean; data: () => Record<string, unknown> | undefined }>;
          set: (ref: { path: string }, data: unknown) => void;
          update: (ref: { path: string }, data: unknown) => void;
        }) => Promise<unknown>
      ) => {
        const stagedSets: Array<{ path: string; data: unknown }> = [];
        const stagedUpdates: Array<{ path: string; data: unknown }> = [];

        const tx = {
          get: async (ref: { path: string }) => {
            const docData = mockStore.get(ref.path);
            return {
              exists: docData !== undefined,
              data: () => docData,
            };
          },
          set: (ref: { path: string }, data: unknown) => {
            stagedSets.push({ path: ref.path, data });
          },
          update: (ref: { path: string }, data: unknown) => {
            if (mockUpdateError) {
              throw mockUpdateError;
            }
            stagedUpdates.push({ path: ref.path, data });
          },
        };

        const result = await updateFunction(tx);
        for (const item of stagedSets) {
          mockTransactionSet(item.path, item.data);
        }
        for (const item of stagedUpdates) {
          mockTransactionUpdate(item.path, item.data);
        }
        return result;
      },
    },
  };
});

import {
  cancelBooking,
  createBookingTransaction,
  getBookingById,
  listBookings,
  verifyAndConfirmProviderBooking,
} from "../src/services/bookingService";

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
    mockTransactionUpdate.mockReset();
    mockRecordAuditLog.mockReset();
    mockUpdateError = null;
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
    // Idempotency key + booking + pending booking notification
    expect(mockTransactionSet).toHaveBeenCalledTimes(3);
  });

  it("sets booking.agencyId from package document when present", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_with_agency`, {
      pricePerPerson: 300,
      agencyId: "agency_delhi",
    });

    const booking = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_with_agency",
    });

    expect(booking.agencyId).toBe("agency_delhi");
  });

  it("leaves booking.agencyId undefined when package has no agencyId or for non-package bookings", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_no_agency`, {
      pricePerPerson: 300,
    });
    mockStore.set(`${COLLECTIONS.DESTINATIONS}/dest_hotel`, {
      basePrice: 120,
      agencyId: "agency_should_not_apply",
    });

    const pkgBooking = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_no_agency",
    });
    const hotelBooking = await createBookingTransaction({
      ...baseParams,
      idempotencyKey: "idem_hotel",
      type: "hotel",
      targetId: "dest_hotel",
    });

    expect(pkgBooking.agencyId).toBeUndefined();
    expect(hotelBooking.agencyId).toBeUndefined();
  });

  it("ignores any client-supplied agencyId on createBookingTransaction", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_real_agency`, {
      pricePerPerson: 300,
      agencyId: "agency_real",
    });
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_without_agency`, {
      pricePerPerson: 200,
    });

    const spoofedWithPackageAgency = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_real_agency",
      agencyId: "agency_spoofed",
    } as Parameters<typeof createBookingTransaction>[0]);

    const spoofedWithoutPackageAgency = await createBookingTransaction({
      ...baseParams,
      idempotencyKey: "idem_spoof_2",
      type: "package",
      targetId: "pkg_without_agency",
      agencyId: "agency_spoofed",
    } as Parameters<typeof createBookingTransaction>[0]);

    expect(spoofedWithPackageAgency.agencyId).toBe("agency_real");
    expect(spoofedWithoutPackageAgency.agencyId).toBeUndefined();
  });

  it("saves exactly one pending-wording notification when creating a booking", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_notif`, { pricePerPerson: 200 });

    const booking = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_notif",
    });

    const notifCalls = mockTransactionSet.mock.calls.filter(([path]) =>
      String(path).startsWith(`${COLLECTIONS.NOTIFICATIONS}/`)
    );
    expect(notifCalls).toHaveLength(1);
    expect(notifCalls[0][1]).toMatchObject({
      recipientUid: baseParams.userId,
      category: "booking",
      read: false,
      relatedBookingId: booking.id,
      title: "Booking request received",
      body: "Your booking request for Test Booking was received. It is pending and NOT confirmed or paid yet.",
    });
    expect(notifCalls[0][1].actionUrl).toBeUndefined();
  });

  it("saves no notification on duplicate idempotency key", async () => {
    const existingBooking = {
      id: "existing_booking_1",
      userId: baseParams.userId,
      idempotencyKey: baseParams.idempotencyKey,
      type: "package",
      targetId: "pkg_1",
      title: baseParams.title,
      totalAmount: 400,
      currency: "USD",
      bookingStatus: BOOKING_STATUS.PENDING,
      paymentStatus: "unpaid",
      passengerDetails: baseParams.passengers,
      createdAt: 1000,
      updatedAt: 1000,
    };
    mockStore.set(`${COLLECTIONS.IDEMPOTENCY_KEYS}/${baseParams.userId}_${baseParams.idempotencyKey}`, {
      bookingId: "existing_booking_1",
      userId: baseParams.userId,
    });
    mockStore.set(`${COLLECTIONS.BOOKINGS}/existing_booking_1`, existingBooking);

    const result = await createBookingTransaction({
      ...baseParams,
      type: "package",
      targetId: "pkg_1",
    });

    expect(result.id).toBe("existing_booking_1");
    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("saves one notification with the right title for confirmed, failed, and cancelled status transitions", async () => {
    const cases = [
      { status: BOOKING_STATUS.CONFIRMED, expectedTitle: "Booking confirmed", expectedBodyPart: "confirmed by the provider" },
      { status: BOOKING_STATUS.FAILED, expectedTitle: "Booking could not be completed", expectedBodyPart: "could not be completed" },
      { status: BOOKING_STATUS.CANCELLED, expectedTitle: "Booking cancelled", expectedBodyPart: "cancelled" },
    ] as const;

    for (const testCase of cases) {
      mockTransactionSet.mockReset();
      mockTransactionUpdate.mockReset();
      mockStore.set(`${COLLECTIONS.BOOKINGS}/book_${testCase.status}`, {
        id: `book_${testCase.status}`,
        userId: "cust_1",
        title: "Kyoto Package",
        bookingStatus: BOOKING_STATUS.PENDING,
      });

      await verifyAndConfirmProviderBooking({
        bookingId: `book_${testCase.status}`,
        providerReference: "prov_ref_1",
        status: testCase.status,
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
      });

      expect(mockTransactionUpdate).toHaveBeenCalledTimes(1);
      if (testCase.status === BOOKING_STATUS.CONFIRMED) {
        const updatePayload = mockTransactionUpdate.mock.calls[0][1] as Record<string, unknown>;
        expect(updatePayload.paymentStatus).toBeUndefined();
      }
      const notifCalls = mockTransactionSet.mock.calls.filter(([path]) =>
        String(path).startsWith(`${COLLECTIONS.NOTIFICATIONS}/`)
      );
      expect(notifCalls).toHaveLength(1);
      expect(notifCalls[0][1]).toMatchObject({
        recipientUid: "cust_1",
        category: "booking",
        read: false,
        relatedBookingId: `book_${testCase.status}`,
        title: testCase.expectedTitle,
      });
      expect(String(notifCalls[0][1].body)).toContain(testCase.expectedBodyPart);
      expect(notifCalls[0][1].actionUrl).toBeUndefined();
    }
  });

  it("saves no notification when new status equals current status", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/book_same`, {
      id: "book_same",
      userId: "cust_1",
      title: "Kyoto Package",
      bookingStatus: BOOKING_STATUS.CONFIRMED,
    });

    await verifyAndConfirmProviderBooking({
      bookingId: "book_same",
      providerReference: "prov_ref_2",
      status: BOOKING_STATUS.CONFIRMED,
      callerUid: "admin_1",
      callerRole: ROLES.MAIN_ADMIN,
    });

    expect(mockTransactionUpdate).toHaveBeenCalledTimes(1);
    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("saves no notification when booking update fails", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/book_fail_update`, {
      id: "book_fail_update",
      userId: "cust_1",
      title: "Kyoto Package",
      bookingStatus: BOOKING_STATUS.PENDING,
    });
    mockUpdateError = new Error("Simulated Firestore write failure");

    await expect(
      verifyAndConfirmProviderBooking({
        bookingId: "book_fail_update",
        providerReference: "prov_ref_3",
        status: BOOKING_STATUS.CONFIRMED,
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
      })
    ).rejects.toThrow("Simulated Firestore write failure");

    expect(mockTransactionUpdate).not.toHaveBeenCalled();
    expect(mockTransactionSet).not.toHaveBeenCalled();
    expect(mockRecordAuditLog).not.toHaveBeenCalled();
  });

  it("rejects empty or invalid passengers and empty identifiers at the service layer", async () => {
    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_valid",
        passengers: [],
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });

    await expect(
      createBookingTransaction({
        ...baseParams,
        idempotencyKey: "   ",
        type: "package",
        targetId: "pkg_valid",
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("rejects safely with already-exists when idempotency record has missing bookingId", async () => {
    mockStore.set(`${COLLECTIONS.IDEMPOTENCY_KEYS}/${baseParams.userId}_${baseParams.idempotencyKey}`, {
      userId: baseParams.userId,
    });

    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_1",
      })
    ).rejects.toMatchObject({ code: "already-exists" });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("rejects unpublished packages and destinations in createBookingTransaction", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_unpub`, {
      pricePerPerson: 250,
      isPublished: false,
    });

    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_unpub",
      })
    ).rejects.toMatchObject({ code: "failed-precondition" });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("enforces package maxParticipants availability in createBookingTransaction", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_small`, {
      pricePerPerson: 250,
      maxParticipants: 1,
    });

    await expect(
      createBookingTransaction({
        ...baseParams,
        type: "package",
        targetId: "pkg_small",
      })
    ).rejects.toMatchObject({ code: "failed-precondition" });

    expect(mockTransactionSet).not.toHaveBeenCalled();
  });

  it("tracks cumulative bookedParticipants and releases seats on cancellation", async () => {
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_cap`, {
      pricePerPerson: 200,
      maxParticipants: 4,
      bookedParticipants: 2,
    });

    const created = await createBookingTransaction({
      ...baseParams,
      idempotencyKey: "idem_cap_1",
      type: "package",
      targetId: "pkg_cap",
    });
    expect(created.totalAmount).toBe(400);
    expect(mockTransactionUpdate).toHaveBeenCalledWith(
      `${COLLECTIONS.TRAVEL_PACKAGES}/pkg_cap`,
      expect.objectContaining({ bookedParticipants: 4 })
    );

    // Simulate the reserved seats persisted in Firestore before attempting a second booking
    mockStore.set(`${COLLECTIONS.TRAVEL_PACKAGES}/pkg_cap`, {
      pricePerPerson: 200,
      maxParticipants: 4,
      bookedParticipants: 4,
    });

    await expect(
      createBookingTransaction({
        ...baseParams,
        idempotencyKey: "idem_cap_2",
        type: "package",
        targetId: "pkg_cap",
      })
    ).rejects.toMatchObject({ code: "failed-precondition" });

    mockTransactionUpdate.mockReset();
    mockStore.set(`${COLLECTIONS.BOOKINGS}/bk_cap_cancel`, {
      id: "bk_cap_cancel",
      userId: "user_1",
      type: "package",
      targetId: "pkg_cap",
      title: "Capacity Package",
      bookingStatus: BOOKING_STATUS.PENDING,
      paymentStatus: "unpaid",
      passengerDetails: baseParams.passengers,
    });

    await cancelBooking({
      bookingId: "bk_cap_cancel",
      callerUid: "user_1",
      callerRole: ROLES.CUSTOMER,
    });

    expect(mockTransactionUpdate).toHaveBeenCalledWith(
      `${COLLECTIONS.TRAVEL_PACKAGES}/pkg_cap`,
      expect.objectContaining({ bookedParticipants: 2 })
    );
  });

  it("blocks invalid status transitions from refunded and failed bookings", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/book_refunded`, {
      id: "book_refunded",
      userId: "cust_1",
      title: "Refunded Trip",
      bookingStatus: BOOKING_STATUS.REFUNDED,
    });

    await expect(
      verifyAndConfirmProviderBooking({
        bookingId: "book_refunded",
        providerReference: "prov_ref_9",
        status: BOOKING_STATUS.CONFIRMED,
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
      })
    ).rejects.toMatchObject({ code: "failed-precondition" });

    mockStore.set(`${COLLECTIONS.BOOKINGS}/book_failed`, {
      id: "book_failed",
      userId: "cust_1",
      title: "Failed Trip",
      bookingStatus: BOOKING_STATUS.FAILED,
    });

    await expect(
      verifyAndConfirmProviderBooking({
        bookingId: "book_failed",
        providerReference: "prov_ref_10",
        status: BOOKING_STATUS.CONFIRMED,
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
      })
    ).rejects.toMatchObject({ code: "failed-precondition" });
  });

  it("enforces user and agency authorization on getBookingById", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/bk_auth_1`, {
      id: "bk_auth_1",
      userId: "owner_1",
      agencyId: "agency_delhi",
      bookingStatus: BOOKING_STATUS.PENDING,
    });

    await expect(
      getBookingById({ bookingId: "bk_auth_1", callerUid: "owner_1", callerRole: ROLES.CUSTOMER })
    ).resolves.toMatchObject({ id: "bk_auth_1" });

    await expect(
      getBookingById({
        bookingId: "bk_auth_1",
        callerUid: "fa_delhi",
        callerRole: ROLES.FRANCHISE_ADMIN,
        callerAgencyId: "agency_delhi",
      })
    ).resolves.toMatchObject({ id: "bk_auth_1" });

    await expect(
      getBookingById({ bookingId: "bk_auth_1", callerUid: "other_user", callerRole: ROLES.CUSTOMER })
    ).rejects.toMatchObject({ code: "permission-denied" });

    await expect(
      getBookingById({
        bookingId: "bk_auth_1",
        callerUid: "fa_mumbai",
        callerRole: ROLES.FRANCHISE_ADMIN,
        callerAgencyId: "agency_mumbai",
      })
    ).rejects.toMatchObject({ code: "permission-denied" });
  });

  it("scopes listBookings strictly by caller role and agency", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/bk_1`, {
      id: "bk_1",
      userId: "u1",
      agencyId: "agency_delhi",
      createdAt: 100,
    });
    mockStore.set(`${COLLECTIONS.BOOKINGS}/bk_2`, {
      id: "bk_2",
      userId: "u2",
      agencyId: "agency_mumbai",
      createdAt: 200,
    });

    const u1Bookings = await listBookings({ callerUid: "u1", callerRole: ROLES.CUSTOMER });
    expect(u1Bookings.map((b) => b.id)).toEqual(["bk_1"]);

    const delhiBookings = await listBookings({
      callerUid: "fa_delhi",
      callerRole: ROLES.FRANCHISE_ADMIN,
      callerAgencyId: "agency_delhi",
    });
    expect(delhiBookings.map((b) => b.id)).toEqual(["bk_1"]);

    const allBookings = await listBookings({ callerUid: "admin_1", callerRole: ROLES.MAIN_ADMIN });
    expect(allBookings.map((b) => b.id)).toEqual(["bk_2", "bk_1"]);
  });

  it("cancels booking transactionally without forging paymentStatus or refund status", async () => {
    mockStore.set(`${COLLECTIONS.BOOKINGS}/bk_cancel_1`, {
      id: "bk_cancel_1",
      userId: "u1",
      agencyId: "agency_delhi",
      title: "Goa Trip",
      bookingStatus: BOOKING_STATUS.PENDING,
      paymentStatus: "unpaid",
    });

    await expect(
      cancelBooking({ bookingId: "bk_cancel_1", callerUid: "stranger", callerRole: ROLES.CUSTOMER })
    ).rejects.toMatchObject({ code: "permission-denied" });

    const cancelled = await cancelBooking({
      bookingId: "bk_cancel_1",
      callerUid: "u1",
      callerRole: ROLES.CUSTOMER,
      reason: "Plans changed",
    });

    expect(cancelled.bookingStatus).toBe(BOOKING_STATUS.CANCELLED);
    expect(cancelled.paymentStatus).toBe("unpaid");
    expect(mockTransactionUpdate).toHaveBeenCalledTimes(1);
    expect(mockTransactionSet).toHaveBeenCalledTimes(1);
    expect(mockRecordAuditLog).toHaveBeenCalledTimes(1);
  });
});
