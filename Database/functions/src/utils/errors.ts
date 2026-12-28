import { HttpsError, FunctionsErrorCode } from "firebase-functions/v2/https";
import { logger } from "./logger";

export class AppError extends Error {
  public readonly code: FunctionsErrorCode;
  public readonly details?: unknown;

  constructor(code: FunctionsErrorCode, message: string, details?: unknown) {
    super(message);
    this.name = "AppError";
    this.code = code;
    this.details = details;
    Object.setPrototypeOf(this, AppError.prototype);
  }

  public toHttpsError(): HttpsError {
    return new HttpsError(this.code, this.message, this.details);
  }
}

export function handleFunctionError(err: unknown): never {
  if (err instanceof HttpsError) {
    throw err;
  }
  if (err instanceof AppError) {
    throw err.toHttpsError();
  }
  logger.error("Unhandled internal function error", {
    error: err instanceof Error ? err.message : String(err),
  });
  throw new HttpsError("internal", "An unexpected internal error occurred.");
}

