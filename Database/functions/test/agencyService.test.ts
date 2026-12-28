import { describe, it, expect, vi, beforeEach } from "vitest";
import { COLLECTIONS, ROLES } from "../src/constants";

const mockAgencies = new Map<string, Record<string, unknown>>();
const mockMembers = new Map<string, Record<string, unknown>>();
const mockUsers = new Map<string, Record<string, unknown>>();
const mockSetCustomUserClaims = vi.fn();
const mockAuditLog = vi.fn();

vi.mock("../src/middleware/audit", () => ({
  recordAuditLog: (...args: unknown[]) => mockAuditLog(...args),
}));

vi.mock("../src/config/firebase", () => {
  let idCounter = 0;

  return {
    db: {
      collection: (collectionName: string) => ({
        where: (field: string, _op: string, value: unknown) => ({
          limit: () => ({
            get: async () => {
              if (collectionName === COLLECTIONS.AGENCIES && field === "code") {
                const matches = Array.from(mockAgencies.values()).filter((a) => a.code === value);
                return { empty: matches.length === 0, docs: matches };
              }
              return { empty: true, docs: [] };
            },
          }),
        }),
        doc: (docId?: string) => {
          const id = docId ?? `${collectionName}_mock_${++idCounter}`;
          return {
            id,
            set: async (data: Record<string, unknown>, opts?: { merge?: boolean }) => {
              if (collectionName === COLLECTIONS.AGENCIES) {
                mockAgencies.set(id, data);
              } else if (collectionName === COLLECTIONS.AGENCY_MEMBERS) {
                mockMembers.set(id, data);
              } else if (collectionName === COLLECTIONS.USERS) {
                const existing = opts?.merge ? mockUsers.get(id) || {} : {};
                mockUsers.set(id, { ...existing, ...data });
              }
            },
          };
        },
      }),
    },
    auth: {
      setCustomUserClaims: (...args: unknown[]) => mockSetCustomUserClaims(...args),
    },
  };
});

import { addAgencyMember, createAgency } from "../src/services/agencyService";

describe("Agency & Franchise Service Unit Tests", () => {
  beforeEach(() => {
    mockAgencies.clear();
    mockMembers.clear();
    mockUsers.clear();
    mockSetCustomUserClaims.mockReset();
    mockAuditLog.mockReset();
  });

  it("allows main_admin to create an agency and rejects duplicates or non-admins", async () => {
    await expect(
      createAgency({
        callerUid: "cust_1",
        callerRole: ROLES.CUSTOMER,
        name: "Unauthorized Co",
        code: "UNAUTH",
        address: "123 Street",
        contactEmail: "a@example.com",
        contactPhone: "+14155550100",
      })
    ).rejects.toMatchObject({ code: "permission-denied" });

    const created = await createAgency({
      callerUid: "admin_1",
      callerRole: ROLES.MAIN_ADMIN,
      name: "SafarGo Delhi",
      code: "DEL01",
      address: "Connaught Place, Delhi",
      contactEmail: "delhi@safargo.example",
      contactPhone: "+911122334455",
      commissionRate: 12,
    });

    expect(created.code).toBe("DEL01");
    expect(created.isActive).toBe(true);
    expect(mockAuditLog).toHaveBeenCalledTimes(1);

    await expect(
      createAgency({
        callerUid: "admin_1",
        callerRole: ROLES.MAIN_ADMIN,
        name: "Duplicate Delhi",
        code: "DEL01",
        address: "Connaught Place, Delhi",
        contactEmail: "dup@safargo.example",
        contactPhone: "+911122334456",
      })
    ).rejects.toMatchObject({ code: "already-exists" });
  });

  it("enforces franchise isolation on addAgencyMember", async () => {
    await expect(
      addAgencyMember({
        callerUid: "fa_mumbai",
        callerRole: ROLES.FRANCHISE_ADMIN,
        callerAgencyId: "agency_mumbai",
        agencyId: "agency_delhi",
        memberUid: "staff_1",
        email: "staff@example.com",
        role: "franchise_staff",
      })
    ).rejects.toMatchObject({ code: "permission-denied" });

    await expect(
      addAgencyMember({
        callerUid: "cust_1",
        callerRole: ROLES.CUSTOMER,
        agencyId: "agency_delhi",
        memberUid: "staff_1",
        email: "staff@example.com",
        role: "franchise_staff",
      })
    ).rejects.toMatchObject({ code: "permission-denied" });

    // Franchise admin must not be able to promote another user to franchise_admin
    await expect(
      addAgencyMember({
        callerUid: "fa_delhi",
        callerRole: ROLES.FRANCHISE_ADMIN,
        callerAgencyId: "agency_delhi",
        agencyId: "agency_delhi",
        memberUid: "staff_2",
        email: "peer@example.com",
        role: "franchise_admin",
      })
    ).rejects.toMatchObject({ code: "permission-denied" });

    const member = await addAgencyMember({
      callerUid: "fa_delhi",
      callerRole: ROLES.FRANCHISE_ADMIN,
      callerAgencyId: "agency_delhi",
      agencyId: "agency_delhi",
      memberUid: "staff_1",
      email: "staff@example.com",
      role: "franchise_staff",
    });

    expect(member.id).toBe("agency_delhi_staff_1");
    expect(mockMembers.get("agency_delhi_staff_1")).toBeDefined();
    expect(mockSetCustomUserClaims).toHaveBeenCalledWith("staff_1", {
      role: "franchise_staff",
      agencyId: "agency_delhi",
    });
    expect(mockUsers.get("staff_1")).toMatchObject({
      role: "franchise_staff",
      agencyId: "agency_delhi",
    });
    expect(mockAuditLog).toHaveBeenCalledTimes(1);
  });
});
