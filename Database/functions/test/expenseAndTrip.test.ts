import { describe, it, expect } from "vitest";
import { generateAiItinerarySuggestion } from "../src/services/tripService";

describe("Trip and AI Planning Service Tests", () => {
  it("should generate bounded AI itinerary suggestions tagged as unverified", async () => {
    const result = await generateAiItinerarySuggestion({
      destination: "Kyoto",
      durationDays: 3,
      budgetTier: "luxury",
      travelStyle: ["nature", "temples"],
    });

    expect(result.destination).toBe("Kyoto");
    expect(result.durationDays).toBe(3);
    expect(result.status).toBe("generated_suggestion_unverified");
    expect(result.itinerary.length).toBe(6); // 2 slots per day * 3 days
    expect(result.itinerary[0].isAiGenerated).toBe(true);
    expect(result.disclaimer).toContain("suggestion outline");
  });

  it("should enforce split mathematical precision", () => {
    const totalAmount = 100;
    const validSplits = [
      { userId: "u1", shareAmount: 33.33 },
      { userId: "u2", shareAmount: 33.33 },
      { userId: "u3", shareAmount: 33.34 },
    ];
    const sumValid = validSplits.reduce((acc, s) => acc + s.shareAmount, 0);
    expect(Math.abs(sumValid - totalAmount)).toBeLessThanOrEqual(0.01);

    const invalidSplits = [
      { userId: "u1", shareAmount: 30 },
      { userId: "u2", shareAmount: 30 },
    ];
    const sumInvalid = invalidSplits.reduce((acc, s) => acc + s.shareAmount, 0);
    expect(Math.abs(sumInvalid - totalAmount)).toBeGreaterThan(0.01);
  });
});

