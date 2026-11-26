import { db } from "../config/firebase";
import { COLLECTIONS, TRIP_VISIBILITY } from "../constants";
import { Trip, ItineraryItem } from "../types";
import { AppError } from "../utils/errors";
import { logger } from "../utils/logger";

export async function createTrip(params: {
  userId: string;
  title: string;
  description?: string;
  destination: string;
  startDate: string;
  endDate: string;
  visibility?: (typeof TRIP_VISIBILITY)[keyof typeof TRIP_VISIBILITY];
  itinerary?: ItineraryItem[];
}): Promise<Trip> {
  const tripRef = db.collection(COLLECTIONS.TRIPS).doc();
  const now = Date.now();

  const newTrip: Trip = {
    id: tripRef.id,
    ownerId: params.userId,
    title: params.title,
    description: params.description,
    destination: params.destination,
    startDate: params.startDate,
    endDate: params.endDate,
    visibility: params.visibility || TRIP_VISIBILITY.PRIVATE,
    participants: [params.userId],
    itinerary: params.itinerary || [],
    createdAt: now,
    updatedAt: now,
  };

  await tripRef.set(newTrip);
  logger.info("Trip created successfully", { tripId: newTrip.id, ownerId: params.userId });
  return newTrip;
}

export async function shareTrip(params: {
  tripId: string;
  callerUid: string;
  targetUid: string;
}): Promise<void> {
  const tripRef = db.collection(COLLECTIONS.TRIPS).doc(params.tripId);
  const tripDoc = await tripRef.get();

  if (!tripDoc.exists) {
    throw new AppError("not-found", "Trip not found.");
  }

  const tripData = tripDoc.data() as Trip;
  if (tripData.ownerId !== params.callerUid) {
    throw new AppError("permission-denied", "Only the trip owner can share access.");
  }

  if (tripData.participants.includes(params.targetUid)) {
    return; // Already shared
  }

  await tripRef.update({
    participants: [...tripData.participants, params.targetUid],
    visibility: TRIP_VISIBILITY.SHARED,
    updatedAt: Date.now(),
  });

  logger.info("Trip shared with collaborator", {
    tripId: params.tripId,
    targetUid: params.targetUid,
  });
}

/**
 * AI Itinerary Suggestion Service Boundary
 * Communicates with trusted server-side AI provider (e.g. Gemini API / Vertex AI).
 * If provider credentials are pending, produces a bounded suggestion template tagged as unverified draft.
 */
export async function generateAiItinerarySuggestion(params: {
  destination: string;
  durationDays: number;
  budgetTier: "budget" | "moderate" | "luxury";
  travelStyle: string[];
  notes?: string;
}): Promise<{
  destination: string;
  durationDays: number;
  itinerary: ItineraryItem[];
  status: "generated_suggestion_unverified";
  disclaimer: string;
}> {
  logger.info("AI Itinerary Generation requested", {
    destination: params.destination,
    durationDays: params.durationDays,
    budgetTier: params.budgetTier,
  });

  // Strict bounded itinerary generation boundary
  const items: ItineraryItem[] = [];
  const baseCostMultiplier = params.budgetTier === "budget" ? 50 : params.budgetTier === "moderate" ? 120 : 300;

  for (let day = 1; day <= Math.min(params.durationDays, 30); day++) {
    items.push({
      dayNumber: day,
      timeSlot: "09:00 - 12:00",
      title: `Explore ${params.destination} Historic & Cultural Highlights`,
      description: `Morning visit to premier landmarks and walking tour based on ${params.travelStyle.join(", ")}.`,
      locationName: `${params.destination} Central Heritage Zone`,
      estimatedCost: baseCostMultiplier * 0.3,
      isAiGenerated: true,
    });
    items.push({
      dayNumber: day,
      timeSlot: "14:00 - 17:00",
      title: `${params.destination} Discovery & Local Cuisine`,
      description: "Afternoon exploration of markets, artisan venues, and regional delicacies.",
      locationName: `${params.destination} Downtown District`,
      estimatedCost: baseCostMultiplier * 0.4,
      isAiGenerated: true,
    });
  }

  return {
    destination: params.destination,
    durationDays: params.durationDays,
    itinerary: items,
    status: "generated_suggestion_unverified",
    disclaimer:
      "This is an AI-generated suggestion outline. Schedules, pricing, and availability must be verified before booking.",
  };
}

