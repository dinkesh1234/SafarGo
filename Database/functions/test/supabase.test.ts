import { describe, it, expect, beforeEach, afterEach } from "vitest";
import {
  getSupabaseConfig,
  isSupabaseConfigured,
  getSupabaseAdminClient,
  getSupabasePublicClient,
  resetSupabaseClients,
} from "../src/config/supabase";
import { AppError } from "../src/utils/errors";

describe("Supabase Config & Client Initialization", () => {
  const originalEnv = { ...process.env };

  beforeEach(() => {
    resetSupabaseClients();
    delete process.env.SUPABASE_URL;
    delete process.env.SUPABASE_ANON_KEY;
    delete process.env.SUPABASE_SERVICE_ROLE_KEY;
  });

  afterEach(() => {
    process.env = { ...originalEnv };
    resetSupabaseClients();
  });

  it("reports unconfigured when environment variables are missing", () => {
    expect(isSupabaseConfigured()).toBe(false);
    expect(isSupabaseConfigured(true)).toBe(false);
    expect(getSupabaseConfig()).toEqual({
      url: "",
      anonKey: "",
      serviceRoleKey: "",
    });
  });

  it("throws AppError failed-precondition when admin or public client is requested without env vars", () => {
    expect(() => getSupabaseAdminClient()).toThrow(AppError);
    expect(() => getSupabaseAdminClient()).toThrow(/SUPABASE_URL/);
    expect(() => getSupabasePublicClient()).toThrow(AppError);
    expect(() => getSupabasePublicClient()).toThrow(/SUPABASE_ANON_KEY/);
  });

  it("initializes singleton admin and public clients when env vars are set", () => {
    process.env.SUPABASE_URL = "https://example.supabase.co";
    process.env.SUPABASE_ANON_KEY = "anon-test-key";
    process.env.SUPABASE_SERVICE_ROLE_KEY = "service-role-test-key";

    expect(isSupabaseConfigured()).toBe(true);
    expect(isSupabaseConfigured(true)).toBe(true);

    const admin1 = getSupabaseAdminClient();
    const admin2 = getSupabaseAdminClient();
    const pub1 = getSupabasePublicClient();
    const pub2 = getSupabasePublicClient();

    expect(admin1).toBe(admin2);
    expect(pub1).toBe(pub2);
    expect(admin1).not.toBe(pub1);
  });
});
