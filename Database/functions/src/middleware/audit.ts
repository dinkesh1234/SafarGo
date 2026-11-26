import { db } from "../config/firebase";
import { COLLECTIONS } from "../constants";
import { AuditLog } from "../types";
import { logger } from "../utils/logger";

export async function recordAuditLog(params: {
  action: string;
  actorUid: string;
  actorRole: string;
  targetCollection: string;
  targetId: string;
  metadata?: Record<string, unknown>;
  ipAddress?: string;
}): Promise<void> {
  try {
    const logRef = db.collection(COLLECTIONS.AUDIT_LOGS).doc();
    const logEntry: AuditLog = {
      id: logRef.id,
      action: params.action,
      actorUid: params.actorUid,
      actorRole: params.actorRole,
      targetCollection: params.targetCollection,
      targetId: params.targetId,
      metadata: params.metadata || {},
      ipAddress: params.ipAddress,
      timestamp: Date.now(),
    };

    await logRef.set(logEntry);
    logger.info(`Audit log recorded: [${params.action}] on ${params.targetCollection}/${params.targetId}`, {
      actorUid: params.actorUid,
      action: params.action,
    });
  } catch (error) {
    // In serverless architecture, audit failure should be logged critically
    logger.error("Failed to write audit log entry", {
      error: error instanceof Error ? error.message : String(error),
      action: params.action,
    });
  }
}

