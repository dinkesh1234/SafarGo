/**
 * Sanitized Privacy-Preserving Logger
 * Automatically masks tokens, secrets, credentials, card numbers, and PII.
 */

const REDACTED = "[REDACTED]";
const SENSITIVE_KEYS = new Set([
  "password",
  "token",
  "secret",
  "authorization",
  "apikey",
  "api_key",
  "cardnumber",
  "cvv",
  "iddocumentnumber",
  "credential",
  "bootstrap_secret",
]);

function sanitizeValue(key: string, value: unknown): unknown {
  if (value === null || value === undefined) return value;
  const lowerKey = key.toLowerCase();

  for (const sensitive of SENSITIVE_KEYS) {
    if (lowerKey.includes(sensitive)) {
      return REDACTED;
    }
  }

  if (typeof value === "string") {
    // Check for bearer tokens or JWTs
    if (/bearer\s+[A-Za-z0-9\-_=]+\.[A-Za-z0-9\-_=]+\.?[A-Za-z0-9\-_=]*/i.test(value)) {
      return REDACTED;
    }
    // Check for 13-19 digit card numbers
    if (/\b(?:\d[ -]*?){13,19}\b/.test(value)) {
      return "[CARD_REDACTED]";
    }
  }

  if (typeof value === "object" && !Array.isArray(value)) {
    return sanitizeObject(value as Record<string, unknown>);
  }

  if (Array.isArray(value)) {
    return value.map((item, idx) => sanitizeValue(String(idx), item));
  }

  return value;
}

export function sanitizeObject<T extends Record<string, unknown>>(obj: T): Record<string, unknown> {
  const sanitized: Record<string, unknown> = {};
  for (const [key, val] of Object.entries(obj)) {
    sanitized[key] = sanitizeValue(key, val);
  }
  return sanitized;
}

export const logger = {
  info: (message: string, context?: Record<string, unknown>): void => {
    const payload = context ? sanitizeObject(context) : undefined;
    console.log(JSON.stringify({ level: "INFO", message, ...payload, timestamp: Date.now() }));
  },
  warn: (message: string, context?: Record<string, unknown>): void => {
    const payload = context ? sanitizeObject(context) : undefined;
    console.warn(JSON.stringify({ level: "WARN", message, ...payload, timestamp: Date.now() }));
  },
  error: (message: string, context?: Record<string, unknown>): void => {
    const payload = context ? sanitizeObject(context) : undefined;
    console.error(JSON.stringify({ level: "ERROR", message, ...payload, timestamp: Date.now() }));
  },
};

