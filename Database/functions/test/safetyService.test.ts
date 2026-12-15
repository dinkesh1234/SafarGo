import { describe, it, expect, vi, beforeEach } from "vitest";
import { COLLECTIONS, SOS_ALERT_STATUS } from "../src/constants";

const mockUsers = new Map<string, Record<string, unknown>>();
const mockCheckins: Array<{ id: string; data: Record<string, unknown> }> = [];
const mockNotifications: Array<{ id: string; data: Record<string, unknown> }> = [];

vi.mock("../src/config/firebase", () => {
  let docCounter = 0;

  return {
    db: {
      collection: (collectionName: string) => ({
        doc: (docId?: string) => {
          const resolvedId = docId ?? `${collectionName}_mock_${++docCounter}`;
          return {
            id: resolvedId,
            get: async () => {
              if (collectionName === COLLECTIONS.USERS) {
                const data = mockUsers.get(resolvedId);
                return { exists: data !== undefined, data: () => data };
              }
              return { exists: false, data: () => undefined };
            },
            set: async (data: Record<string, unknown>) => {
              if (collectionName === COLLECTIONS.SAFETY_CHECKINS) {
                mockCheckins.push({ id: resolvedId, data });
              } else if (collectionName === COLLECTIONS.NOTIFICATIONS) {
                mockNotifications.push({ id: resolvedId, data });
              }
            },
          };
        },
      }),
    },
  };
});

import { triggerSafetySos, updateLiveLocationShare } from "../src/services/safetyService";
import { logger } from "../src/utils/logger";

describe("Safety SOS Service Unit Tests", () => {
  beforeEach(() => {
    mockUsers.clear();
    mockCheckins.length = 0;
    mockNotifications.length = 0;
  });

  it("saves active SOS with 24h expiry, creates one honest warning notification, and never claims contacts were notified", async () => {
    mockUsers.set("user_1", {
      uid: "user_1",
      emergencyContacts: [
        { name: "Alice", phone: "+1234567890", relationship: "Sister" },
        { name: "Bob", phone: "+1987654321", relationship: "Friend" },
      ],
    });

    const result = await triggerSafetySos({
      callerUid: "user_1",
      tripId: "trip_1",
      message: "Need help",
    });

    // SOS saved with active status and 24h expiry
    expect(mockCheckins).toHaveLength(1);
    const savedSos = mockCheckins[0].data;
    expect(savedSos.status).toBe(SOS_ALERT_STATUS.ACTIVE);
    expect(savedSos.expiresAt).toBe((savedSos.timestamp as number) + 24 * 60 * 60 * 1000);

    // Honest return fields (never claims contacts were notified)
    expect(result).toEqual({
      alertId: mockCheckins[0].id,
      emergencyContactsOnFile: 2,
      contactsNotified: 0,
      contactsDelivery: "not_configured",
    });
    expect("emergencyContactsNotified" in result).toBe(false);

    // Exactly ONE notification for the caller with the honest warning
    expect(mockNotifications).toHaveLength(1);
    const notif = mockNotifications[0].data;
    expect(notif.recipientUid).toBe("user_1");
    expect(notif.body).toBe(
      "SOS recorded. Your emergency contacts were NOT notified automatically. Please call local emergency services or contact them directly."
    );
  });

  it("works when the user has zero emergency contacts", async () => {
    mockUsers.set("user_zero", {
      uid: "user_zero",
      emergencyContacts: [],
    });

    const result = await triggerSafetySos({
      callerUid: "user_zero",
    });

    expect(mockCheckins).toHaveLength(1);
    expect(mockCheckins[0].data.status).toBe(SOS_ALERT_STATUS.ACTIVE);
    expect(result).toEqual({
      alertId: mockCheckins[0].id,
      emergencyContactsOnFile: 0,
      contactsNotified: 0,
      contactsDelivery: "not_configured",
    });
    expect(mockNotifications).toHaveLength(1);
    expect(mockNotifications[0].data.body).toContain("Your emergency contacts were NOT notified automatically");
  });

  it("treats valid zero coordinates as present in SOS logs and rejects invalid coordinates", async () => {
    const infoSpy = vi.spyOn(logger, "info");

    await triggerSafetySos({
      callerUid: "user_zero",
      latitude: 0,
      longitude: 0,
    });

    expect(infoSpy).toHaveBeenCalledWith(
      "Emergency SOS triggered",
      expect.objectContaining({ hasCoordinates: true })
    );
    infoSpy.mockRestore();

    await expect(
      triggerSafetySos({
        callerUid: "user_zero",
        latitude: 95,
        longitude: 0,
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });

    await expect(
      triggerSafetySos({
        callerUid: "user_zero",
        latitude: 10,
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });
  });

  it("validates coordinates and durationMinutes in updateLiveLocationShare including zero coordinates", async () => {
    const share = await updateLiveLocationShare({
      callerUid: "user_1",
      latitude: 0,
      longitude: 0,
      authorizedRecipientUids: ["user_2"],
      durationMinutes: 15,
    });

    expect(share.latitude).toBe(0);
    expect(share.longitude).toBe(0);
    expect(share.authorizedRecipientUids).toEqual(["user_1", "user_2"]);

    await expect(
      updateLiveLocationShare({
        callerUid: "user_1",
        latitude: -91,
        longitude: 0,
        authorizedRecipientUids: [],
        durationMinutes: 15,
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });

    await expect(
      updateLiveLocationShare({
        callerUid: "user_1",
        latitude: 10,
        longitude: 20,
        authorizedRecipientUids: [],
        durationMinutes: 0,
      })
    ).rejects.toMatchObject({ code: "invalid-argument" });
  });
});
