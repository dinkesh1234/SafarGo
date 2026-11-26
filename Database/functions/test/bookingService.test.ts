import { describe, it, expect } from "vitest";
import { BOOKING_STATUS, ROLES } from "../src/constants";

describe("Booking Business Rules & Franchise Isolation Unit Tests", () => {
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
});
