import { createClient, SupabaseClient } from "@supabase/supabase-js";
import { AppError } from "../utils/errors";

export interface SupabaseConfig {
  url: string;
  anonKey: string;
  serviceRoleKey: string;
}

let cachedAdminClient: SupabaseClient | null = null;
let cachedPublicClient: SupabaseClient | null = null;

/**
 * Reads Supabase connection settings from environment variables.
 */
export function getSupabaseConfig(): SupabaseConfig {
  return {
    url: (process.env.SUPABASE_URL || "").trim(),
    anonKey: (process.env.SUPABASE_ANON_KEY || "").trim(),
    serviceRoleKey: (process.env.SUPABASE_SERVICE_ROLE_KEY || "").trim(),
  };
}

/**
 * Returns true when SUPABASE_URL and at least one API key are configured.
 */
export function isSupabaseConfigured(requireServiceRole = false): boolean {
  const { url, anonKey, serviceRoleKey } = getSupabaseConfig();
  if (!url) {
    return false;
  }
  return requireServiceRole ? Boolean(serviceRoleKey) : Boolean(serviceRoleKey || anonKey);
}

/**
 * Returns a singleton Supabase admin client using the service role key.
 * Throws AppError("failed-precondition") if required environment variables are missing.
 */
export function getSupabaseAdminClient(): SupabaseClient {
  if (cachedAdminClient) {
    return cachedAdminClient;
  }

  const { url, serviceRoleKey } = getSupabaseConfig();
  if (!url || !serviceRoleKey) {
    throw new AppError(
      "failed-precondition",
      "Supabase admin client is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
    );
  }

  cachedAdminClient = createClient(url, serviceRoleKey, {
    auth: {
      autoRefreshToken: false,
      persistSession: false,
    },
  });

  return cachedAdminClient;
}

/**
 * Returns a singleton Supabase public/anon client.
 * Throws AppError("failed-precondition") if required environment variables are missing.
 */
export function getSupabasePublicClient(): SupabaseClient {
  if (cachedPublicClient) {
    return cachedPublicClient;
  }

  const { url, anonKey } = getSupabaseConfig();
  if (!url || !anonKey) {
    throw new AppError(
      "failed-precondition",
      "Supabase public client is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY."
    );
  }

  cachedPublicClient = createClient(url, anonKey, {
    auth: {
      autoRefreshToken: false,
      persistSession: false,
    },
  });

  return cachedPublicClient;
}

/**
 * Resets cached Supabase client instances (primarily for unit tests).
 */
export function resetSupabaseClients(): void {
  cachedAdminClient = null;
  cachedPublicClient = null;
}

/**
 * Verifies connectivity to Supabase Auth/REST endpoints.
 */
export async function checkSupabaseConnection(): Promise<{ ok: boolean; error?: string }> {
  try {
    const client = getSupabaseAdminClient();
    const { error } = await client.auth.admin.listUsers({ page: 1, perPage: 1 });
    if (error) {
      return { ok: false, error: error.message };
    }
    return { ok: true };
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown Supabase connection error.";
    return { ok: false, error: message };
  }
}
