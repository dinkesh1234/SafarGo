import { db } from "../config/firebase";
import { COLLECTIONS, SOS_ALERT_STATUS } from "../constants";
import { SafetyCheckin, LiveLocationShare, UserProfile, NotificationItem } from "../types";
import { AppError } from "../utils/errors";
import { logger } from "../utils/logger";

export interface TriggerSafetySosResult {
  alertId: string;
  emergencyContactsOnFile: number;
  contactsNotified: 0;
  contactsDelivery: "not_configured";
}

export async function triggerSafetySos(params: {
  callerUid: string;
  tripId?: string;
  message?: string;
  latitude?: number;
  longitude?: number;
}): Promise<TriggerSafetySosResult> {
  const checkinRef = db.collection(COLLECTIONS.SAFETY_CHECKINS).doc();
  const now = Date.now();

  const checkin: SafetyCheckin = {
    id: checkinRef.id,
    userId: params.callerUid,
    tripId: params.tripId,
    status: SOS_ALERT_STATUS.ACTIVE,
    message: params.message || "EMERGENCY SOS: User triggered safety alert.",
    timestamp: now,
    expiresAt: now + 24 * 60 * 60 * 1000, // 24 hours retention
  };

  await checkinRef.set(checkin);

  // Fetch caller's emergency contacts count for honest reporting
  const userDoc = await db.collection(COLLECTIONS.USERS).doc(params.callerUid).get();
  let contactCount = 0;

  if (userDoc.exists) {
    const profile = userDoc.data() as UserProfile;
    const contacts = profile.emergencyContacts || [];
    contactCount = contacts.length;
  }

  // Create a single honest in-app notification for the caller
  const notifRef = db.collection(COLLECTIONS.NOTIFICATIONS).doc();
  const notification: NotificationItem = {
    id: notifRef.id,
    recipientUid: params.callerUid,
    title: "SOS Recorded",
    body: "SOS recorded. Your emergency contacts were NOT notified automatically. Please call local emergency services or contact them directly.",
    category: "safety",
    read: false,
    createdAt: now,
  };
  await notifRef.set(notification);

  // Mask precise coordinates in application logs
  logger.info("Emergency SOS triggered", {
    alertId: checkin.id,
    callerUid: params.callerUid,
    hasCoordinates: Boolean(params.latitude && params.longitude),
    emergencyContactsCount: contactCount,
  });

  return {
    alertId: checkin.id,
    emergencyContactsOnFile: contactCount,
    contactsNotified: 0,
    contactsDelivery: "not_configured",
  };
}

export async function updateLiveLocationShare(params: {
  callerUid: string;
  tripId?: string;
  latitude: number;
  longitude: number;
  accuracyMeters?: number;
  authorizedRecipientUids: string[];
  durationMinutes: number;
}): Promise<LiveLocationShare> {
  const locationRef = db.collection(COLLECTIONS.LIVE_LOCATIONS).doc(params.callerUid);
  const now = Date.now();
  const expiresAt = now + params.durationMinutes * 60 * 1000;

  // Ensure authorized recipients list includes at least the owner and recipients
  const recipients = Array.from(new Set([params.callerUid, ...params.authorizedRecipientUids]));

  const locationShare: LiveLocationShare = {
    id: locationRef.id,
    userId: params.callerUid,
    tripId: params.tripId,
    latitude: params.latitude,
    longitude: params.longitude,
    accuracyMeters: params.accuracyMeters,
    authorizedRecipientUids: recipients,
    expiresAt,
    isRevoked: false,
    updatedAt: now,
  };

  await locationRef.set(locationShare);
  logger.info("Live location shared with authorized recipients", {
    userId: params.callerUid,
    recipientsCount: recipients.length,
    expiresAt,
  });

  return locationShare;
}

export async function revokeLiveLocationShare(params: {
  callerUid: string;
  locationShareId: string;
}): Promise<void> {
  const locationRef = db.collection(COLLECTIONS.LIVE_LOCATIONS).doc(params.locationShareId);
  const doc = await locationRef.get();

  if (!doc.exists) {
    throw new AppError("not-found", "Active location share not found.");
  }

  const data = doc.data() as LiveLocationShare;
  if (data.userId !== params.callerUid) {
    throw new AppError("permission-denied", "Cannot revoke another user's location share.");
  }

  await locationRef.update({
    isRevoked: true,
    latitude: 0,
    longitude: 0,
    updatedAt: Date.now(),
  });

  logger.info("Live location share revoked", { locationShareId: params.locationShareId });
}
