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

  it("enforces agency isolation for travel_packages create, update, and delete", async () => {
    await testEnv!.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();

      await adminDb.collection("travel_packages").doc("pkg_agency_a").set({
        id: "pkg_agency_a",
        agencyId: "agency_a",
        title: "Agency A Package",
        pricePerPerson: 250,
        isPublished: true,
      });

      await adminDb.collection("travel_packages").doc("pkg_agency_b").set({
        id: "pkg_agency_b",
        agencyId: "agency_b",
        title: "Agency B Package",
        pricePerPerson: 300,
        isPublished: true,
      });

      await adminDb.collection("travel_packages").doc("pkg_global").set({
        id: "pkg_global",
        title: "Global Package",
        pricePerPerson: 400,
        isPublished: true,
      });
    });

    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const customerDb = testEnv!.authenticatedContext("cust_1", { role: "customer" }).firestore();
    const agencyADb = testEnv!.authenticatedContext("fa_a", {
      role: "franchise_admin",
      agencyId: "agency_a",
    }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    // Unauthenticated and customer writes denied
    await assertFails(
      unauthedDb.collection("travel_packages").doc("pkg_unauth").set({
        agencyId: "agency_a",
        title: "Unauth",
        pricePerPerson: 100,
      })
    );
    await assertFails(
      customerDb.collection("travel_packages").doc("pkg_cust").set({
        agencyId: "agency_a",
        title: "Customer",
        pricePerPerson: 100,
      })
    );
    await assertFails(customerDb.collection("travel_packages").doc("pkg_agency_a").delete());

    // Franchise admin create: own agency allowed; other agency or missing agencyId denied
    await assertSucceeds(
      agencyADb.collection("travel_packages").doc("pkg_a_new").set({
        id: "pkg_a_new",
        agencyId: "agency_a",
        title: "Agency A New",
        pricePerPerson: 275,
        isPublished: false,
      })
    );
    await assertFails(
      agencyADb.collection("travel_packages").doc("pkg_b_spoof").set({
        id: "pkg_b_spoof",
        agencyId: "agency_b",
        title: "Spoofed Agency B",
        pricePerPerson: 100,
      })
    );
    await assertFails(
      agencyADb.collection("travel_packages").doc("pkg_no_agency").set({
        id: "pkg_no_agency",
        title: "No Agency",
        pricePerPerson: 100,
      })
    );

    // Franchise admin update: own agency allowed if agencyId unchanged
    await assertSucceeds(
      agencyADb.collection("travel_packages").doc("pkg_agency_a").update({
        pricePerPerson: 260,
      })
    );
    // Franchise admin cannot change agencyId on own package
    await assertFails(
      agencyADb.collection("travel_packages").doc("pkg_agency_a").update({
        agencyId: "agency_b",
      })
    );
    // Franchise admin cannot update another agency's package or global package (even setting agencyId to own)
    await assertFails(
      agencyADb.collection("travel_packages").doc("pkg_agency_b").update({
        agencyId: "agency_a",
        pricePerPerson: 1,
      })
    );
    await assertFails(
      agencyADb.collection("travel_packages").doc("pkg_global").update({
        agencyId: "agency_a",
        pricePerPerson: 1,
      })
    );

    // Franchise admin delete: own agency allowed; other agency and global denied
    await assertFails(agencyADb.collection("travel_packages").doc("pkg_agency_b").delete());
    await assertFails(agencyADb.collection("travel_packages").doc("pkg_global").delete());
    await assertSucceeds(agencyADb.collection("travel_packages").doc("pkg_a_new").delete());

    // Main admin can create, update, and delete across any agency or global package
    await assertSucceeds(
      adminDb.collection("travel_packages").doc("pkg_admin_created").set({
        id: "pkg_admin_created",
        agencyId: "agency_b",
        title: "Admin Created",
        pricePerPerson: 500,
        isPublished: true,
      })
    );
    await assertSucceeds(
      adminDb.collection("travel_packages").doc("pkg_agency_b").update({
        pricePerPerson: 310,
      })
    );
    await assertSucceeds(adminDb.collection("travel_packages").doc("pkg_admin_created").delete());
  });

  it("restricts unpublished destinations to main_admin while allowing public reads of published destinations", async () => {
    await testEnv!.withSecurityRulesDisabled(async (context) => {
      const adminDb = context.firestore();

      await adminDb.collection("destinations").doc("dest_published").set({
        id: "dest_published",
        name: "Kyoto",
        country: "Japan",
        basePrice: 120,
        isPublished: true,
      });

      await adminDb.collection("destinations").doc("dest_draft").set({
        id: "dest_draft",
        name: "Secret Draft",
        country: "Japan",
        basePrice: 999,
        isPublished: false,
      });
    });

    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const customerDb = testEnv!.authenticatedContext("cust_1", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    // Published destination readable by unauthenticated, customer, and admin
    await assertSucceeds(unauthedDb.collection("destinations").doc("dest_published").get());
    await assertSucceeds(customerDb.collection("destinations").doc("dest_published").get());
    await assertSucceeds(
      unauthedDb.collection("destinations").where("isPublished", "==", true).get()
    );

    // Unpublished destination and unbounded collection query denied for non-admins
    await assertFails(unauthedDb.collection("destinations").doc("dest_draft").get());
    await assertFails(customerDb.collection("destinations").doc("dest_draft").get());
    await assertFails(unauthedDb.collection("destinations").get());

    // Main admin can read unpublished destinations and full collection
    await assertSucceeds(adminDb.collection("destinations").doc("dest_draft").get());
    await assertSucceeds(adminDb.collection("destinations").get());

    // Non-admin writes remain denied
    await assertFails(
      customerDb.collection("destinations").doc("dest_published").update({ basePrice: 1 })
    );
  });

  it("enforces explicit allowlist, types, and limits on user profile self-updates", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();

    // Allowed profile update succeeds
    await assertSucceeds(
      aliceDb.collection("users").doc("alice_123").update({
        displayName: "Alice Traveler",
        phoneNumber: "+14155552671",
        preferences: {
          currency: "USD",
          language: "en",
          theme: "dark",
          notificationsEnabled: true,
        },
        emergencyContacts: [
          { name: "Bob", relationship: "Brother", phoneNumber: "+14155552672" },
        ],
        updatedAt: 2000,
      })
    );

    // Protected fields rejected
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ role: "main_admin" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ agencyId: "agency_a" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ disabled: true }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ createdAt: 9999 }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ uid: "spoof_uid" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ email: "new@example.com" }));

    // Arbitrary extra field rejected
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ isVip: true }));

    // Invalid field types rejected
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ displayName: "A" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ phoneNumber: "invalid" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ preferences: "dark" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ updatedAt: "2000" }));
    await assertFails(aliceDb.collection("users").doc("alice_123").update({ emergencyContacts: "none" }));

    // More than 5 emergency contacts rejected
    await assertFails(
      aliceDb.collection("users").doc("alice_123").update({
        emergencyContacts: [
          { name: "C1", relationship: "Friend", phoneNumber: "+14155550001" },
          { name: "C2", relationship: "Friend", phoneNumber: "+14155550002" },
          { name: "C3", relationship: "Friend", phoneNumber: "+14155550003" },
          { name: "C4", relationship: "Friend", phoneNumber: "+14155550004" },
          { name: "C5", relationship: "Friend", phoneNumber: "+14155550005" },
          { name: "C6", relationship: "Friend", phoneNumber: "+14155550006" },
        ],
      })
    );

    // Unauthorized user and unauthenticated updates rejected
    await assertFails(
      bobDb.collection("users").doc("alice_123").update({ displayName: "Hacked" })
    );
    await assertFails(
      unauthedDb.collection("users").doc("alice_123").update({ displayName: "Unauth" })
    );
  });

  it("enforces strict self-registration validation on /users/{userId} create", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const newUserDb = testEnv!
      .authenticatedContext("new_user_1", { email: "newuser@example.com" })
      .firestore();
    const noEmailClaimDb = testEnv!
      .authenticatedContext("new_user_2")
      .firestore();
    const otherUserDb = testEnv!
      .authenticatedContext("other_user_1", { email: "other@example.com" })
      .firestore();

    const validProfile = {
      uid: "new_user_1",
      email: "newuser@example.com",
      displayName: "New Traveler",
      role: "customer",
      disabled: false,
      preferences: {
        currency: "USD",
        language: "en",
      },
      emergencyContacts: [],
      createdAt: 1000,
      updatedAt: 1000,
    };

    // Rejected unauthenticated create
    await assertFails(
      unauthedDb.collection("users").doc("unauth_user").set({
        ...validProfile,
        uid: "unauth_user",
      })
    );

    // Rejected cross-user create (doc ID != auth.uid)
    await assertFails(
      otherUserDb.collection("users").doc("new_user_3").set({
        ...validProfile,
        uid: "new_user_3",
        email: "other@example.com",
      })
    );

    // Rejected privilege escalation: role: 'main_admin'
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        role: "main_admin",
      })
    );

    // Rejected agencyId injection
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        agencyId: "agency_a",
      })
    );

    // Rejected disabled: true
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        disabled: true,
      })
    );

    // Rejected mismatched email when token email is present
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        email: "spoofed@example.com",
      })
    );

    // Rejected non-empty emergencyContacts, invalid phoneNumber, and arbitrary extra field
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        emergencyContacts: [
          { name: "Bob", relationship: "Friend", phoneNumber: "+14155552672" },
        ],
      })
    );
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        phoneNumber: "not-a-phone",
      })
    );
    await assertFails(
      newUserDb.collection("users").doc("new_user_1").set({
        ...validProfile,
        isAdmin: true,
      })
    );

    // Allowed valid customer self-create (without optional phoneNumber)
    await assertSucceeds(
      newUserDb.collection("users").doc("new_user_1").set(validProfile)
    );

    // Allowed valid customer self-create with valid optional phoneNumber and no token email claim
    await assertSucceeds(
      noEmailClaimDb.collection("users").doc("new_user_2").set({
        ...validProfile,
        uid: "new_user_2",
        email: "noemailclaim@example.com",
        phoneNumber: "+14155552671",
      })
    );

    // Delete remains denied
    await assertFails(newUserDb.collection("users").doc("new_user_1").delete());
  });

  it("enforces owner isolation and validation on /users/{userId}/favorites/{itemId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const aliceFavRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("favorites")
      .doc("dest_goa");

    const validFavorite = {
      id: "dest_goa",
      itemType: "destination",
      title: "Goa Beaches",
      state: "Goa",
      category: "Coastal",
      createdAt: 1700000000000,
    };

    // Owner can create and read favorite
    await assertSucceeds(aliceFavRef.set(validFavorite));
    await assertSucceeds(aliceFavRef.get());

    // Owner can update favorite with valid schema
    await assertSucceeds(
      aliceFavRef.update({
        title: "Goa Beaches & Heritage",
      })
    );

    // Main admin can read favorite
    await assertSucceeds(
      adminDb.collection("users").doc("alice_123").collection("favorites").doc("dest_goa").get()
    );

    // Cross-user and unauthenticated read/write/delete denied
    const bobRefToAlice = bobDb
      .collection("users")
      .doc("alice_123")
      .collection("favorites")
      .doc("dest_goa");
    await assertFails(bobRefToAlice.get());
    await assertFails(bobRefToAlice.set(validFavorite));
    await assertFails(bobRefToAlice.delete());
    await assertFails(
      unauthedDb.collection("users").doc("alice_123").collection("favorites").doc("dest_goa").get()
    );

    // Invalid itemType denied on create and update
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("favorites")
        .doc("bad_type")
        .set({
          ...validFavorite,
          id: "bad_type",
          itemType: "hotel",
        })
    );
    await assertFails(
      aliceFavRef.update({
        itemType: "hotel",
      })
    );

    // Extra field and mismatched id denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("favorites")
        .doc("extra_field")
        .set({
          ...validFavorite,
          id: "extra_field",
          unexpected: true,
        })
    );
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("favorites")
        .doc("doc_a")
        .set({
          ...validFavorite,
          id: "doc_b",
        })
    );

    // Owner can delete favorite
    await assertSucceeds(aliceFavRef.delete());
  });

  it("enforces owner isolation, demo constraints, and immutability on /users/{userId}/package_requests/{requestId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const aliceReqRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("package_requests")
      .doc("req_1");

    const validRequest = {
      id: "req_1",
      userId: "alice_123",
      packageId: "pkg_kerala_5d",
      packageTitle: "Kerala Backwaters 5D/4N",
      preferredDate: "2026-11-15",
      travelersCount: 2,
      estimatedPriceInr: 25000,
      notes: "Vegetarian meals preferred",
      status: "requested_demo",
      isDemoEstimate: true,
      createdAt: 1700000000000,
    };

    // Owner can create request with status 'requested_demo' and isDemoEstimate true
    await assertSucceeds(aliceReqRef.set(validRequest));
    await assertSucceeds(aliceReqRef.get());

    // Main admin can read request
    await assertSucceeds(
      adminDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_1")
        .get()
    );

    // Reject status: 'confirmed'
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_confirmed")
        .set({
          ...validRequest,
          id: "req_confirmed",
          status: "confirmed",
        })
    );

    // Reject isDemoEstimate: false
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_real")
        .set({
          ...validRequest,
          id: "req_real",
          isDemoEstimate: false,
        })
    );

    // Reject out-of-range travelersCount and non-int travelersCount
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_too_many")
        .set({
          ...validRequest,
          id: "req_too_many",
          travelersCount: 21,
        })
    );
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_float")
        .set({
          ...validRequest,
          id: "req_float",
          travelersCount: 2.5,
        })
    );

    // Cross-user and unauthenticated reads/creates denied
    const bobRefToAlice = bobDb
      .collection("users")
      .doc("alice_123")
      .collection("package_requests")
      .doc("req_1");
    await assertFails(bobRefToAlice.get());
    await assertFails(
      bobDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_bob")
        .set({
          ...validRequest,
          id: "req_bob",
          userId: "bob_456",
        })
    );
    await assertFails(
      unauthedDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_1")
        .get()
    );

    // Client update and delete denied (immutable request log)
    await assertFails(aliceReqRef.update({ notes: "Changed" }));
    await assertFails(aliceReqRef.delete());
    await assertFails(
      adminDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_1")
        .update({ status: "confirmed" })
    );
    await assertFails(
      adminDb
        .collection("users")
        .doc("alice_123")
        .collection("package_requests")
        .doc("req_1")
        .delete()
    );
  });

  it("enforces owner isolation and validation on /users/{userId}/budgets/{tripId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const aliceBudgetRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("budgets")
      .doc("trip_1");

    const validBudget = {
      tripId: "trip_1",
      currency: "INR",
      overallMinor: 5000000,
      allocations: {
        transport: 1500000,
        lodging: 2000000,
        food: 1000000,
        activities: 500000,
      },
      updatedAt: 1700000000000,
    };

    // Owner CRUD succeeds
    await assertSucceeds(aliceBudgetRef.set(validBudget));
    await assertSucceeds(aliceBudgetRef.get());
    await assertSucceeds(
      aliceBudgetRef.update({
        overallMinor: 6000000,
        updatedAt: 1700000005000,
      })
    );

    // Main admin can read, cannot write or delete
    const adminBudgetRef = adminDb
      .collection("users")
      .doc("alice_123")
      .collection("budgets")
      .doc("trip_1");
    await assertSucceeds(adminBudgetRef.get());
    await assertFails(adminBudgetRef.update({ overallMinor: 1 }));
    await assertFails(adminBudgetRef.delete());

    // Cross-user and unauthenticated read/write/delete denied
    const bobBudgetRef = bobDb
      .collection("users")
      .doc("alice_123")
      .collection("budgets")
      .doc("trip_1");
    await assertFails(bobBudgetRef.get());
    await assertFails(bobBudgetRef.set(validBudget));
    await assertFails(bobBudgetRef.update({ overallMinor: 1 }));
    await assertFails(bobBudgetRef.delete());
    await assertFails(
      unauthedDb.collection("users").doc("alice_123").collection("budgets").doc("trip_1").get()
    );

    // Negative overallMinor denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("budgets")
        .doc("trip_neg")
        .set({
          ...validBudget,
          tripId: "trip_neg",
          overallMinor: -1,
        })
    );
    await assertFails(aliceBudgetRef.update({ overallMinor: -100 }));

    // Invalid currency denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("budgets")
        .doc("trip_bad_curr")
        .set({
          ...validBudget,
          tripId: "trip_bad_curr",
          currency: "inr",
        })
    );
    await assertFails(aliceBudgetRef.update({ currency: "US" }));

    // Extra fields denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("budgets")
        .doc("trip_extra")
        .set({
          ...validBudget,
          tripId: "trip_extra",
          unexpected: true,
        })
    );
    await assertFails(aliceBudgetRef.update({ unexpected: true }));

    // Mismatched tripId denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("budgets")
        .doc("trip_a")
        .set({
          ...validBudget,
          tripId: "trip_b",
        })
    );

    // Owner delete succeeds
    await assertSucceeds(aliceBudgetRef.delete());
  });

  it("enforces owner isolation and validation on /users/{userId}/expenses/{expenseId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const aliceExpenseRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("expenses")
      .doc("exp_1");

    const validExpense = {
      id: "exp_1",
      tripId: "trip_1",
      title: "Airport Taxi",
      category: "Transport",
      amountMinor: 125000,
      currency: "INR",
      expenseDate: "2026-11-15",
      paidBy: "Alice",
      paymentMethod: "UPI",
      isShared: true,
      splitType: "EQUAL",
      idempotencyKey: "idem_exp_1",
      notes: "Shared cab from terminal 2",
      createdAt: 1700000000000,
      updatedAt: 1700000000000,
    };

    // Owner CRUD succeeds
    await assertSucceeds(aliceExpenseRef.set(validExpense));
    await assertSucceeds(aliceExpenseRef.get());
    await assertSucceeds(
      aliceExpenseRef.update({
        title: "Airport Taxi (Updated)",
        amountMinor: 130000,
        updatedAt: 1700000005000,
      })
    );

    // Main admin can read, cannot write or delete
    const adminExpenseRef = adminDb
      .collection("users")
      .doc("alice_123")
      .collection("expenses")
      .doc("exp_1");
    await assertSucceeds(adminExpenseRef.get());
    await assertFails(adminExpenseRef.update({ amountMinor: 1 }));
    await assertFails(adminExpenseRef.delete());

    // Cross-user and unauthenticated read/write/delete denied
    const bobExpenseRef = bobDb
      .collection("users")
      .doc("alice_123")
      .collection("expenses")
      .doc("exp_1");
    await assertFails(bobExpenseRef.get());
    await assertFails(bobExpenseRef.set(validExpense));
    await assertFails(bobExpenseRef.update({ amountMinor: 1 }));
    await assertFails(bobExpenseRef.delete());
    await assertFails(
      unauthedDb.collection("users").doc("alice_123").collection("expenses").doc("exp_1").get()
    );

    // Zero or negative amountMinor denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("expenses")
        .doc("exp_zero")
        .set({
          ...validExpense,
          id: "exp_zero",
          amountMinor: 0,
        })
    );
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("expenses")
        .doc("exp_neg")
        .set({
          ...validExpense,
          id: "exp_neg",
          amountMinor: -500,
        })
    );
    await assertFails(aliceExpenseRef.update({ amountMinor: 0 }));

    // Invalid currency denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("expenses")
        .doc("exp_bad_curr")
        .set({
          ...validExpense,
          id: "exp_bad_curr",
          currency: "usd",
        })
    );
    await assertFails(aliceExpenseRef.update({ currency: "IN" }));

    // Extra fields denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("expenses")
        .doc("exp_extra")
        .set({
          ...validExpense,
          id: "exp_extra",
          extraField: "disallowed",
        })
    );
    await assertFails(aliceExpenseRef.update({ extraField: "disallowed" }));

    // Mismatched id denied
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("expenses")
        .doc("exp_a")
        .set({
          ...validExpense,
          id: "exp_b",
        })
    );

    // Owner delete succeeds
    await assertSucceeds(aliceExpenseRef.delete());
  });

  it("enforces owner isolation, demo constraints, totals, and cancellation transitions on /users/{userId}/booking_requests/{requestId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const hotelRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("booking_requests")
      .doc("br_hotel_1");

    const validHotelBooking = {
      id: "br_hotel_1",
      userId: "alice_123",
      bookingType: "hotel",
      tripId: "trip_1",
      title: "Grand Heritage Resort",
      providerName: "SafarGo Partner Stays",
      referenceCode: "SG-HTL-1001",
      destination: "Jaipur",
      startDate: "2026-11-15",
      endDate: "2026-11-18",
      guestsOrPassengers: 2,
      roomCount: 1,
      selectionLabel: "Deluxe King Room",
      currency: "INR",
      subtotalMinor: 1200000,
      taxesMinor: 216000,
      feesMinor: 24000,
      totalMinor: 1440000,
      status: "requested_demo",
      paymentStatus: "unpaid",
      refundStatus: "not_applicable",
      isDemoEstimate: true,
      idempotencyKey: "idem_br_hotel_1",
      notes: "Late check-in requested",
      createdAt: 1700000000000,
      updatedAt: 1700000000000,
    };

    const transportRef = aliceDb
      .collection("users")
      .doc("alice_123")
      .collection("booking_requests")
      .doc("br_flight_1");

    const validTransportBooking = {
      id: "br_flight_1",
      userId: "alice_123",
      bookingType: "flight",
      title: "Mumbai to Jaipur Express",
      referenceCode: "SG-FLT-2002",
      source: "BOM",
      destination: "JAI",
      startDate: "2026-11-15",
      guestsOrPassengers: 2,
      currency: "INR",
      subtotalMinor: 850000,
      taxesMinor: 102000,
      feesMinor: 18000,
      totalMinor: 970000,
      status: "requested_demo",
      paymentStatus: "unpaid",
      refundStatus: "not_applicable",
      isDemoEstimate: true,
      idempotencyKey: "idem_br_flight_1",
      createdAt: 1700000001000,
      updatedAt: 1700000001000,
    };

    // Owner can create valid hotel & transport demo booking requests and read them
    await assertSucceeds(hotelRef.set(validHotelBooking));
    await assertSucceeds(transportRef.set(validTransportBooking));
    await assertSucceeds(hotelRef.get());
    await assertSucceeds(transportRef.get());

    // Main admin can read, cannot write or delete
    const adminHotelRef = adminDb
      .collection("users")
      .doc("alice_123")
      .collection("booking_requests")
      .doc("br_hotel_1");
    await assertSucceeds(adminHotelRef.get());
    await assertFails(adminHotelRef.update({ status: "cancellation_requested", updatedAt: 1700000005000 }));
    await assertFails(adminHotelRef.delete());

    // Cross-user and unauthenticated read/write denied
    const bobHotelRef = bobDb
      .collection("users")
      .doc("alice_123")
      .collection("booking_requests")
      .doc("br_hotel_1");
    await assertFails(bobHotelRef.get());
    await assertFails(bobHotelRef.update({ status: "cancellation_requested", updatedAt: 1700000005000 }));
    await assertFails(bobHotelRef.delete());
    await assertFails(
      bobDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_bob_spoof")
        .set({
          ...validHotelBooking,
          id: "br_bob_spoof",
          userId: "bob_456",
        })
    );
    await assertFails(
      unauthedDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_hotel_1")
        .get()
    );
    await assertFails(
      unauthedDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_unauth")
        .set({
          ...validHotelBooking,
          id: "br_unauth",
        })
    );

    // Reject client-assigned status: 'confirmed'
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_confirmed")
        .set({
          ...validHotelBooking,
          id: "br_confirmed",
          status: "confirmed",
        })
    );

    // Reject client-assigned paymentStatus: 'paid'
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_paid")
        .set({
          ...validHotelBooking,
          id: "br_paid",
          paymentStatus: "paid",
        })
    );

    // Reject mismatched totalMinor
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_bad_total")
        .set({
          ...validHotelBooking,
          id: "br_bad_total",
          totalMinor: 100,
        })
    );

    // Reject negative monetary values
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_neg_sub")
        .set({
          ...validHotelBooking,
          id: "br_neg_sub",
          subtotalMinor: -100,
          totalMinor: 239900,
        })
    );

    // Reject invalid bookingType
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_bad_type")
        .set({
          ...validHotelBooking,
          id: "br_bad_type",
          bookingType: "yacht",
        })
    );

    // Reject invalid currency
    await assertFails(
      aliceDb
        .collection("users")
        .doc("alice_123")
        .collection("booking_requests")
        .doc("br_bad_curr")
        .set({
          ...validHotelBooking,
          id: "br_bad_curr",
          currency: "inr",
        })
    );

    // Reject owner update fabricating refundStatus or modifying paymentStatus/totalMinor
    await assertFails(
      hotelRef.update({
        status: "cancellation_requested",
        refundStatus: "refunded",
        updatedAt: 1700000005000,
      })
    );
    await assertFails(
      hotelRef.update({
        status: "cancellation_requested",
        paymentStatus: "paid",
        updatedAt: 1700000005000,
      })
    );

    // Owner can transition requested_demo -> cancellation_requested
    await assertSucceeds(
      hotelRef.update({
        status: "cancellation_requested",
        refundStatus: "not_applicable",
        updatedAt: 1700000005000,
      })
    );

    // Subsequent update after cancellation_requested is rejected
    await assertFails(
      hotelRef.update({
        status: "cancellation_requested",
        updatedAt: 1700000006000,
      })
    );

    // Owner delete denied (preserve audit/history trail)
    await assertFails(hotelRef.delete());
    await assertFails(transportRef.delete());
  });

  it("enforces membership isolation and role boundaries on /travel_groups/{groupId}", async () => {
    const unauthedDb = testEnv!.unauthenticatedContext().firestore();
    const aliceDb = testEnv!.authenticatedContext("alice_123", { role: "customer" }).firestore();
    const bobDb = testEnv!.authenticatedContext("bob_456", { role: "customer" }).firestore();
    const charlieDb = testEnv!.authenticatedContext("charlie_789", { role: "customer" }).firestore();
    const adminDb = testEnv!.authenticatedContext("admin_1", { role: "main_admin" }).firestore();

    const validGroup = {
      id: "grp_kyoto",
      name: "Kyoto Squad",
      destination: "Kyoto, Japan",
      description: "Spring group getaway",
      organizerUid: "alice_123",
      memberUids: ["alice_123", "bob_456"],
      inviteCode: "KYOTO26",
      sharedActivities: ["Fushimi Inari hike"],
      announcements: ["Meet at Tokyo Station"],
      updatedAt: 1700000000000,
    };

    // Unauthenticated create denied
    await assertFails(unauthedDb.collection("travel_groups").doc("grp_kyoto").set(validGroup));

    // Spoofed organizer create denied
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_spoof").set({
        ...validGroup,
        id: "grp_spoof",
      })
    );

    // Organizer create succeeds
    await assertSucceeds(aliceDb.collection("travel_groups").doc("grp_kyoto").set(validGroup));

    // Organizer, member, and main_admin can read; non-member and unauthenticated cannot
    await assertSucceeds(aliceDb.collection("travel_groups").doc("grp_kyoto").get());
    await assertSucceeds(bobDb.collection("travel_groups").doc("grp_kyoto").get());
    await assertSucceeds(adminDb.collection("travel_groups").doc("grp_kyoto").get());
    await assertFails(charlieDb.collection("travel_groups").doc("grp_kyoto").get());
    await assertFails(unauthedDb.collection("travel_groups").doc("grp_kyoto").get());

    // Member can update sharedActivities and announcements
    await assertSucceeds(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        sharedActivities: ["Fushimi Inari hike", "Arashiyama bamboo grove"],
        announcements: ["Meet at Tokyo Station", "Bring rain jackets"],
        updatedAt: 1700000001000,
      })
    );

    // Member CANNOT escalate organizerUid, remove organizer, modify memberUids, or edit metadata
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        organizerUid: "bob_456",
        updatedAt: 1700000002000,
      })
    );
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        memberUids: ["bob_456"],
        updatedAt: 1700000002000,
      })
    );
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        memberUids: ["alice_123", "bob_456", "charlie_789"],
        updatedAt: 1700000002000,
      })
    );
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        name: "Renamed by Member",
        updatedAt: 1700000002000,
      })
    );
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        destination: "Osaka",
        updatedAt: 1700000002000,
      })
    );
    await assertFails(
      bobDb.collection("travel_groups").doc("grp_kyoto").update({
        inviteCode: "NEWCODE",
        updatedAt: 1700000002000,
      })
    );

    // Non-member and unauthenticated writes denied
    await assertFails(
      charlieDb.collection("travel_groups").doc("grp_kyoto").update({
        announcements: ["Intruder"],
        updatedAt: 1700000003000,
      })
    );
    await assertFails(
      unauthedDb.collection("travel_groups").doc("grp_kyoto").update({
        announcements: ["Unauth"],
        updatedAt: 1700000003000,
      })
    );
    await assertFails(charlieDb.collection("travel_groups").doc("grp_kyoto").delete());
    await assertFails(unauthedDb.collection("travel_groups").doc("grp_kyoto").delete());

    // Organizer can update allowed metadata and memberUids, cannot remove self or change organizerUid
    await assertFails(
      aliceDb.collection("travel_groups").doc("grp_kyoto").update({
        memberUids: ["bob_456"],
        updatedAt: 1700000004000,
      })
    );
    await assertFails(
      aliceDb.collection("travel_groups").doc("grp_kyoto").update({
        organizerUid: "bob_456",
        updatedAt: 1700000004000,
      })
    );
    await assertSucceeds(
      aliceDb.collection("travel_groups").doc("grp_kyoto").update({
        name: "Kyoto & Nara Squad",
        memberUids: ["alice_123", "bob_456", "charlie_789"],
        updatedAt: 1700000005000,
      })
    );

    // Member cannot delete; organizer can delete
    await assertFails(bobDb.collection("travel_groups").doc("grp_kyoto").delete());
    await assertSucceeds(aliceDb.collection("travel_groups").doc("grp_kyoto").delete());
  });
});
