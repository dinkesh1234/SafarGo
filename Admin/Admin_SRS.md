# Admin SRS

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Admin  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Software requirements for Admin.

## 1. Introduction / 2. Purpose / 3. Scope
Centralized administrative and operational management system for the platform. Treated as FUTURE / partially implemented unless evidence proves otherwise.

## 4. Definitions
- **Traveler:** end user of the Android app. **Central backend:** Firebase-based trusted logic. **AI Manager:** planned orchestrator. **Agency member:** staff or owner of an agency.

## 5. Overall description
Target architecture: Android app → central backend → Firestore / AI services / external providers; future Admin and Agency modules use the same backend.

## 6. User classes
- Main Administrator
- Agency / Franchise Owner
- Agency Staff / Sub-admin

## 7. Operating environment
Not verified. Intended to connect to the same central backend (versions NOT VERIFIED).

## 8. Functional requirements
| ID | Requirement | Status |
|---|---|---|
| AD-FR-001 | The system shall support: User management. | NOT VERIFIED |
| AD-FR-002 | The system shall support: Role and permission management. | NOT VERIFIED |
| AD-FR-003 | The system shall support: Agency and franchise management. | NOT VERIFIED |
| AD-FR-004 | The system shall support: Booking oversight. | NOT VERIFIED |
| AD-FR-005 | The system shall support: Platform monitoring. | NOT VERIFIED |
| AD-FR-006 | The system shall support: Reports and analytics. | NOT VERIFIED |
| AD-FR-007 | The system shall support: Support operations. | NOT VERIFIED |
| AD-FR-008 | The system shall support: Travel package and destination management. | NOT VERIFIED |
| AD-FR-009 | The system shall support: Configuration management. | NOT VERIFIED |
| AD-FR-010 | The system shall support: Audit log review. | NOT VERIFIED |

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| AD-NFR-001 | All privileged operations shall be authorized on the backend. |
| AD-NFR-002 | Client-supplied roles, prices and payment status shall never be trusted. |
| AD-NFR-003 | Secrets shall never appear in client code or documentation. |
| AD-NFR-004 | Inputs shall be validated and errors handled with defined error responses. |
| AD-NFR-005 | Private user data and location data shall be accessible only to authorized parties. |
| AD-NFR-006 | Changes shall be covered by automated tests before release. |

## 10. External interfaces
Firebase Auth, Firestore, Cloud Functions, maps/routing, AI providers, payment gateway, push/email/SMS, travel data providers — each NOT VERIFIED.

## 11. Data requirements
Collections and fields to be recorded from the repository; historical collection names listed in the Database docs.

## 12. Security requirements
Authentication ≠ authorization; least privilege; agency data restricted to agency members; SOS delivery never claimed without evidence.

## 13. Performance requirements
To be defined with the Project Lead (no measured data exists).

## 14. Error handling
User-readable errors on the client; structured error codes from the backend; graceful provider-failure fallback.

## 15. Constraints
Android-first; one central backend; no duplicate business logic across clients.

## 16. Assumptions
The briefing reflects project intent; the repository may differ.

## 17. Acceptance criteria
Each FR/NFR has at least one test case and a verified status.

## 18. Traceability
PRD feature → SRS ID → design component → test case (to be filled after repository audit).
