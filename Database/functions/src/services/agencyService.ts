import { auth, db } from "../config/firebase";
import { COLLECTIONS, ROLES } from "../constants";
import { Agency, AgencyMember } from "../types";
import { AppError } from "../utils/errors";
import { recordAuditLog } from "../middleware/audit";
import { logger } from "../utils/logger";

export async function createAgency(params: {
  callerUid: string;
  callerRole: string;
  name: string;
  code: string;
  address: string;
  contactEmail: string;
  contactPhone: string;
  commissionRate?: number;
}): Promise<Agency> {
  if (params.callerRole !== ROLES.MAIN_ADMIN) {
    throw new AppError("permission-denied", "Only Main Admins may register a new agency.");
  }

  // Ensure agency code is unique
  const existingCode = await db
    .collection(COLLECTIONS.AGENCIES)
    .where("code", "==", params.code)
    .limit(1)
    .get();

  if (!existingCode.empty) {
    throw new AppError("already-exists", `Agency with code ${params.code} already exists.`);
  }

  const agencyRef = db.collection(COLLECTIONS.AGENCIES).doc();
  const now = Date.now();

  const newAgency: Agency = {
    id: agencyRef.id,
    name: params.name,
    code: params.code,
    address: params.address,
    contactEmail: params.contactEmail,
    contactPhone: params.contactPhone,
    isActive: true,
    commissionRate: params.commissionRate !== undefined ? params.commissionRate : 10,
    createdById: params.callerUid,
    createdAt: now,
    updatedAt: now,
  };

  await agencyRef.set(newAgency);

  await recordAuditLog({
    action: "CREATE_AGENCY",
    actorUid: params.callerUid,
    actorRole: params.callerRole,
    targetCollection: COLLECTIONS.AGENCIES,
    targetId: newAgency.id,
    metadata: { name: params.name, code: params.code },
  });

  logger.info("Agency registered successfully", { agencyId: newAgency.id, code: newAgency.code });
  return newAgency;
}

export async function addAgencyMember(params: {
  callerUid: string;
  callerRole: string;
  callerAgencyId?: string;
  agencyId: string;
  memberUid: string;
  email: string;
  role: "franchise_admin" | "franchise_staff";
}): Promise<AgencyMember> {
  // Validate authorization: either Main Admin or Franchise Admin for this specific agency.
  // Only Main Admin may assign the franchise_admin role to prevent privilege escalation.
  if (params.callerRole === ROLES.MAIN_ADMIN) {
    // Authorized
  } else if (params.callerRole === ROLES.FRANCHISE_ADMIN && params.callerAgencyId === params.agencyId) {
    if (params.role === ROLES.FRANCHISE_ADMIN) {
      throw new AppError("permission-denied", "Only Main Admins may assign the franchise_admin role.");
    }
  } else {
    throw new AppError("permission-denied", "Not authorized to manage staff for this agency.");
  }

  const memberRef = db
    .collection(COLLECTIONS.AGENCY_MEMBERS)
    .doc(`${params.agencyId}_${params.memberUid}`);

  const now = Date.now();
  const member: AgencyMember = {
    id: memberRef.id,
    agencyId: params.agencyId,
    uid: params.memberUid,
    email: params.email,
    role: params.role,
    isActive: true,
    assignedBy: params.callerUid,
    createdAt: now,
  };

  await memberRef.set(member);

  // Sync Firebase Auth custom claims and user profile role/agencyId so rules & middleware align
  await auth.setCustomUserClaims(params.memberUid, {
    role: params.role,
    agencyId: params.agencyId,
  });
  await db.collection(COLLECTIONS.USERS).doc(params.memberUid).set(
    {
      role: params.role,
      agencyId: params.agencyId,
      updatedAt: now,
    },
    { merge: true }
  );

  await recordAuditLog({
    action: "ADD_AGENCY_MEMBER",
    actorUid: params.callerUid,
    actorRole: params.callerRole,
    targetCollection: COLLECTIONS.AGENCY_MEMBERS,
    targetId: member.id,
    metadata: { agencyId: params.agencyId, memberUid: params.memberUid, role: params.role },
  });

  logger.info("Agency member assigned", { agencyId: params.agencyId, memberUid: params.memberUid });
  return member;
}

