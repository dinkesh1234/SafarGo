import { describe, it, expect, beforeAll, beforeEach, afterAll } from "vitest";
import * as fs from "fs";
import * as path from "path";
import {
  initializeTestEnvironment,
  RulesTestEnvironment,
  assertFails,
  assertSucceeds,
} from "@firebase/rules-unit-testing";

const EMULATOR_HOST = process.env.FIRESTORE_EMULATOR_HOST || "127.0.0.1:8080";
const rulesFilePath = path.resolve(__dirname, "../../firestore.rules");
let testEnv: RulesTestEnvironment | null = null;

describe("Live Firestore Emulator Security Rules Evaluation", () => {
  beforeAll(async () => {
    const [host, portStr] = EMULATOR_HOST.split(":");
    const port = parseInt(portStr || "8080", 10);

    let emulatorAvailable = false;
    try {
      const response = await fetch(`http://${EMULATOR_HOST}/`, { signal: AbortSignal.timeout(1500) });
      if (response.ok || response.status === 404 || response.status === 400) {
        emulatorAvailable = true;
      }
    } catch {
      emulatorAvailable = false;
    }

    if (!emulatorAvailable) {
      throw new Error(
        `Firestore emulator is not running at ${EMULATOR_HOST}. Start it with 'firebase emulators:start --only firestore' or run via 'firebase emulators:exec --only firestore "npm --prefix functions run test:rules"'.`
      );
    }

    testEnv = await initializeTestEnvironment({
      projectId: "safargo-rules-test",
      firestore: {
        rules: fs.readFileSync(rulesFilePath, "utf8"),
        host,
        port,
      },
    });
  });

  beforeEach(async () => {
    if (!testEnv) {
      throw new Error("RulesTestEnvironment was not initialized.");
    }
    await testEnv.clearFirestore();

    await testEnv.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();

      await adminDb.collection("users").doc("alice_123").set({
        uid: "alice_123",
        email: "alice@example.com",
        role: "customer",
      });

      await adminDb.collection("trips").doc("trip_1").set({
        id: "trip_1",
        ownerId: "alice_123",
        title: "Kyoto Spring",
        destination: "Kyoto",
        startDate: "2026-04-01",
        endDate: "2026-04-07",
        visibility: "shared",
        participants: ["alice_123", "bob_456"],
        itinerary: [],
        createdAt: 1000,
        updatedAt: 1000,
      });

      await adminDb.collection("group_expenses").doc("exp_1").set({
        id: "exp_1",
        tripId: "trip_1",
        paidByUserId: "alice_123",
        title: "Shinkansen Tickets",
        amount: 200,
        currency: "USD",
        splitBetween: [
          { userId: "alice_123", shareAmount: 100 },
          { userId: "bob_456", shareAmount: 100 },
        ],
        createdAt: 1000,
      });
    });
  });

  afterAll(async () => {
    if (testEnv) {
      await testEnv.cleanup();
    }
  });

  it("enforces user profile and booking write protections", async () => {
    expect(testEnv).not.toBeNull();
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();

    await assertFails(unauthedDb.collection("users").doc("alice_123").get());
    await assertSucceeds(aliceDb.collection("users").doc("alice_123").get());
    await assertFails(bobDb.collection("users").doc("alice_123").get());
    await assertFails(aliceDb.collection("bookings").doc("booking_99").set({ totalAmount: 1 }));
  });

  it("restricts group_expenses reads to authorized trip participants, trip owner, or main_admin", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    await assertFails(unauthedDb.collection("group_expenses").doc("exp_1").get());
    await assertFails(charlieDb.collection("group_expenses").doc("exp_1").get());
    await assertSucceeds(aliceDb.collection("group_expenses").doc("exp_1").get());
    await assertSucceeds(bobDb.collection("group_expenses").doc("exp_1").get());
    await assertSucceeds(adminDb.collection("group_expenses").doc("exp_1").get());

    // Direct client writes to group_expenses remain denied
    await assertFails(
      aliceDb.collection("group_expenses").doc("exp_1").update({ amount: 1 })
    );
  });

  it("prevents trip participants from modifying ownerId, participants, or restricted trip fields", async () => {
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();

    // Non-participant cannot update trip
    await assertFails(
      charlieDb.collection("trips").doc("trip_1").update({ title: "Hacked" })
    );

    // Non-owner participant CAN update collaborative fields
    await assertSucceeds(
      bobDb.collection("trips").doc("trip_1").update({
        title: "Kyoto Spring Updated",
        updatedAt: 2000,
      })
    );

    // Non-owner participant CANNOT change ownerId
    await assertFails(
      bobDb.collection("trips").doc("trip_1").update({
        ownerId: "bob_456",
      })
    );

    // Non-owner participant CANNOT remove owner or manipulate participants
    await assertFails(
      bobDb.collection("trips").doc("trip_1").update({
        participants: ["bob_456"],
      })
    );
    await assertFails(
      bobDb.collection("trips").doc("trip_1").update({
        participants: ["alice_123", "bob_456", "charlie_789"],
      })
    );

    // Non-owner participant CANNOT change visibility or agencyId
    await assertFails(
      bobDb.collection("trips").doc("trip_1").update({
        visibility: "public",
      })
    );
    await assertFails(
      bobDb.collection("trips").doc("trip_1").update({
        agencyId: "agency_1",
      })
    );

    // Owner CANNOT transfer ownership or remove themselves from participants
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        ownerId: "bob_456",
      })
    );
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        participants: ["bob_456"],
      })
    );

    // Owner CAN legitimately add/remove other participants and update visibility
    await assertSucceeds(
      aliceDb.collection("trips").doc("trip_1").update({
        participants: ["alice_123", "bob_456", "charlie_789"],
        visibility: "public",
        updatedAt: 3000,
      })
    );

    // Owner CANNOT inject arbitrary fields, change restricted fields, or set invalid visibility/participants
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        arbitraryField: "unexpected",
      })
    );
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        agencyId: "agency_1",
      })
    );
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        createdAt: 9999,
      })
    );
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        visibility: "unlisted",
      })
    );
    await assertFails(
      aliceDb.collection("trips").doc("trip_1").update({
        participants: "alice_123",
      })
    );
  });

  it("handles malformed/missing participants and group_expenses query edge cases safely", async () => {
    await testEnv!.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();

      // Trip with missing participants field
      await adminDb.collection("trips").doc("trip_missing_part").set({
        id: "trip_missing_part",
        ownerId: "alice_123",
        title: "Missing Participants",
        destination: "Oslo",
        startDate: "2026-05-01",
        endDate: "2026-05-03",
        visibility: "private",
        createdAt: 1000,
        updatedAt: 1000,
      });

      // Trip with malformed participants (string instead of list)
      await adminDb.collection("trips").doc("trip_bad_part").set({
        id: "trip_bad_part",
        ownerId: "alice_123",
        title: "Bad Participants",
        destination: "Zurich",
        startDate: "2026-06-01",
        endDate: "2026-06-03",
        visibility: "private",
        participants: "bob_456",
        createdAt: 1000,
        updatedAt: 1000,
      });

      await adminDb.collection("group_expenses").doc("exp_missing_part").set({
        id: "exp_missing_part",
        tripId: "trip_missing_part",
        paidByUserId: "alice_123",
        title: "Hotel",
        amount: 100,
        currency: "USD",
        splitBetween: [{ userId: "alice_123", shareAmount: 100 }],
        createdAt: 1000,
      });

      await adminDb.collection("group_expenses").doc("exp_bad_part").set({
        id: "exp_bad_part",
        tripId: "trip_bad_part",
        paidByUserId: "alice_123",
        title: "Train",
        amount: 50,
        currency: "USD",
        splitBetween: [{ userId: "alice_123", shareAmount: 50 }],
        createdAt: 1000,
      });

      // Orphaned expense pointing to non-existent trip
      await adminDb.collection("group_expenses").doc("exp_orphan").set({
        id: "exp_orphan",
        tripId: "trip_does_not_exist",
        paidByUserId: "alice_123",
        title: "Orphan",
        amount: 25,
        currency: "USD",
        splitBetween: [{ userId: "alice_123", shareAmount: 25 }],
        createdAt: 1000,
      });

      // Malformed expense missing tripId
      await adminDb.collection("group_expenses").doc("exp_no_tripid").set({
        id: "exp_no_tripid",
        paidByUserId: "alice_123",
        title: "No Trip ID",
        amount: 15,
        currency: "USD",
        splitBetween: [{ userId: "alice_123", shareAmount: 15 }],
        createdAt: 1000,
      });
    });

    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    // Malformed/missing participants on trips: non-owner denied read/update; owner still reads expense
    await assertFails(bobDb.collection("trips").doc("trip_missing_part").get());
    await assertFails(bobDb.collection("trips").doc("trip_bad_part").get());
    await assertFails(bobDb.collection("trips").doc("trip_bad_part").update({ title: "Nope" }));
    await assertFails(bobDb.collection("group_expenses").doc("exp_missing_part").get());
    await assertFails(bobDb.collection("group_expenses").doc("exp_bad_part").get());
    await assertSucceeds(aliceDb.collection("group_expenses").doc("exp_missing_part").get());

    // Orphaned and missing-tripId expenses fail closed for users, readable by main_admin
    await assertFails(aliceDb.collection("group_expenses").doc("exp_orphan").get());
    await assertFails(aliceDb.collection("group_expenses").doc("exp_no_tripid").get());
    await assertSucceeds(adminDb.collection("group_expenses").doc("exp_orphan").get());

    // Scoped collection query by tripId succeeds for authorized participant, fails for non-participant
    await assertSucceeds(
      bobDb.collection("group_expenses").where("tripId", "==", "trip_1").get()
    );
    await assertFails(
      charlieDb.collection("group_expenses").where("tripId", "==", "trip_1").get()
    );

    // Unbounded collection query on group_expenses fails for regular users, succeeds for main_admin
    await assertFails(aliceDb.collection("group_expenses").get());
    await assertSucceeds(adminDb.collection("group_expenses").get());
  });

  it("enforces trips read access across public, private, and shared visibility", async () => {
    await testEnv!.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();

      await adminDb.collection("trips").doc("trip_private").set({
        id: "trip_private",
        ownerId: "alice_123",
        title: "Alice Private Trip",
        destination: "Nara",
        startDate: "2026-07-01",
        endDate: "2026-07-03",
        visibility: "private",
        participants: ["alice_123"],
        itinerary: [],
        createdAt: 1000,
        updatedAt: 1000,
      });

      await adminDb.collection("trips").doc("trip_public").set({
        id: "trip_public",
        ownerId: "alice_123",
        title: "Alice Public Trip",
        destination: "Osaka",
        startDate: "2026-08-01",
        endDate: "2026-08-05",
        visibility: "public",
        participants: ["alice_123"],
        itinerary: [],
        createdAt: 1000,
        updatedAt: 1000,
      });
    });

    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    // Private trip: owner and main_admin can read; unauthenticated, other users denied
    await assertSucceeds(aliceDb.collection("trips").doc("trip_private").get());
    await assertSucceeds(adminDb.collection("trips").doc("trip_private").get());
    await assertFails(unauthedDb.collection("trips").doc("trip_private").get());
    await assertFails(bobDb.collection("trips").doc("trip_private").get());
    await assertFails(charlieDb.collection("trips").doc("trip_private").get());

    // Shared trip (trip_1): owner, listed participant (bob), and main_admin can read; unauthed and non-participant denied
    await assertSucceeds(aliceDb.collection("trips").doc("trip_1").get());
    await assertSucceeds(bobDb.collection("trips").doc("trip_1").get());
    await assertSucceeds(adminDb.collection("trips").doc("trip_1").get());
    await assertFails(unauthedDb.collection("trips").doc("trip_1").get());
    await assertFails(charlieDb.collection("trips").doc("trip_1").get());

    // Public trip: readable by everyone including unauthenticated
    await assertSucceeds(unauthedDb.collection("trips").doc("trip_public").get());
    await assertSucceeds(charlieDb.collection("trips").doc("trip_public").get());
  });

  it("enforces trips create and delete authorization rules", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const validNewTrip = {
      id: "trip_new",
      ownerId: "bob_456",
      title: "Hokkaido Winter",
      destination: "Sapporo",
      startDate: "2026-12-01",
      endDate: "2026-12-05",
      visibility: "private",
      participants: ["bob_456"],
      itinerary: [],
      createdAt: 2000,
      updatedAt: 2000,
    };

    // Unauthenticated create denied
    await assertFails(unauthedDb.collection("trips").doc("trip_unauth").set(validNewTrip));

    // Spoofed ownerId denied
    await assertFails(
      charlieDb.collection("trips").doc("trip_spoof").set({
        ...validNewTrip,
        id: "trip_spoof",
        ownerId: "bob_456",
        participants: ["bob_456", "charlie_789"],
      })
    );

    // Owner missing from participants denied
    await assertFails(
      bobDb.collection("trips").doc("trip_no_owner_part").set({
        ...validNewTrip,
        id: "trip_no_owner_part",
        participants: ["charlie_789"],
      })
    );

    // Malformed participants (non-list) denied
    await assertFails(
      bobDb.collection("trips").doc("trip_bad_part_create").set({
        ...validNewTrip,
        id: "trip_bad_part_create",
        participants: "bob_456",
      })
    );

    // Missing required field (destination) denied
    const { destination: _omittedDest, ...missingDestTrip } = validNewTrip;
    await assertFails(
      bobDb.collection("trips").doc("trip_missing_dest").set({
        ...missingDestTrip,
        id: "trip_missing_dest",
      })
    );

    // Malformed field types (invalid date format, non-list itinerary, short title) denied
    await assertFails(
      bobDb.collection("trips").doc("trip_bad_date").set({
        ...validNewTrip,
        id: "trip_bad_date",
        startDate: "01-12-2026",
      })
    );
    await assertFails(
      bobDb.collection("trips").doc("trip_bad_itinerary").set({
        ...validNewTrip,
        id: "trip_bad_itinerary",
        itinerary: "not-a-list",
      })
    );
    await assertFails(
      bobDb.collection("trips").doc("trip_short_title").set({
        ...validNewTrip,
        id: "trip_short_title",
        title: "A",
      })
    );

    // Invalid visibility enum denied
    await assertFails(
      bobDb.collection("trips").doc("trip_bad_vis").set({
        ...validNewTrip,
        id: "trip_bad_vis",
        visibility: "unlisted",
      })
    );

    // Restricted field injection (agencyId) and arbitrary extra field denied
    await assertFails(
      bobDb.collection("trips").doc("trip_inject_agency").set({
        ...validNewTrip,
        id: "trip_inject_agency",
        agencyId: "agency_1",
      })
    );
    await assertFails(
      bobDb.collection("trips").doc("trip_extra_field").set({
        ...validNewTrip,
        id: "trip_extra_field",
        isAdminApproved: true,
      })
    );

    // Authorized create succeeds
    await assertSucceeds(bobDb.collection("trips").doc("trip_new").set(validNewTrip));

    // Delete: unauthenticated, non-participant, and non-owner participant denied
    await assertFails(unauthedDb.collection("trips").doc("trip_1").delete());
    await assertFails(charlieDb.collection("trips").doc("trip_1").delete());
    await assertFails(bobDb.collection("trips").doc("trip_1").delete());

    // Delete: owner and main_admin allowed
    await assertSucceeds(aliceDb.collection("trips").doc("trip_1").delete());
    await assertSucceeds(adminDb.collection("trips").doc("trip_new").delete());
  });
});
