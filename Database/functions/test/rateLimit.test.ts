import { describe, it, expect, vi, beforeEach } from "vitest";

const mockLimits = new Map<string, Record<string, unknown>>();

vi.mock("../src/config/firebase", () => ({
  db: {
    collection: (collectionName: string) => ({
      doc: (docId: string) => ({
        path: `${collectionName}/${docId}`,
      }),
    }),
    runTransaction: async (
      fn: (tx: {
        get: (ref: { path: string }) => Promise<{ exists: boolean; data: () => Record<string, unknown> | undefined }>;
        set: (ref: { path: string }, data: Record<string, unknown>, opts?: { merge?: boolean }) => void;
      }) => Promise<unknown>
    ) => {
      const tx = {
        get: async (ref: { path: string }) => {
          const data = mockLimits.get(ref.path);
          return { exists: data !== undefined, data: () => data };
        },
        set: (ref: { path: string }, data: Record<string, unknown>, opts?: { merge?: boolean }) => {
          const existing = opts?.merge ? mockLimits.get(ref.path) || {} : {};
          mockLimits.set(ref.path, { ...existing, ...data });
        },
      };
      return await fn(tx);
    },
  },
}));

import { assertRateLimit } from "../src/middleware/rateLimit";

describe("Transactional Rate Limiter Middleware", () => {
  beforeEach(() => {
    mockLimits.clear();
  });

  it("allows requests within window limit and blocks once exceeded", async () => {
    const opts = {
      action: "triggerSafetySos",
      identifier: "user_1",
      maxRequests: 2,
      windowMs: 60_000,
    };

    await expect(assertRateLimit(opts)).resolves.toBeUndefined();
    await expect(assertRateLimit(opts)).resolves.toBeUndefined();
    await expect(assertRateLimit(opts)).rejects.toMatchObject({
      code: "resource-exhausted",
    });
  });

  it("resets counter after window expires", async () => {
    mockLimits.set("rate_limits/createBooking_user_2", {
      action: "createBooking",
      identifier: "user_2",
      count: 10,
      windowStart: Date.now() - 120_000,
      expiresAt: Date.now() - 60_000,
    });

    await expect(
      assertRateLimit({
        action: "createBooking",
        identifier: "user_2",
        maxRequests: 2,
        windowMs: 60_000,
      })
    ).resolves.toBeUndefined();
  });
});
