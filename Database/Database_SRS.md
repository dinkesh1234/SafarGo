# Database SRS

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Database (Central Backend)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Software requirements for Database (Central Backend).

## 1. Introduction / 2. Purpose / 3. Scope
Central backend and shared data foundation: Firebase Authentication, Cloud Firestore, Cloud Functions (TypeScript/Node.js), security rules, indexes, validation and tests.

## 4. Definitions
- **Traveler:** end user of the Android app. **Central backend:** Firebase-based trusted logic. **AI Manager:** planned orchestrator. **Agency member:** staff or owner of an agency.

## 5. Overall description
Target architecture: Android app → central backend → Firestore / AI services / external providers; future Admin and Agency modules use the same backend.

## 6. User classes
- Travel App (client)
- Future Admin module
- Future Agency/Franchise module
- AI services (server side)

## 7. Operating environment
Firebase Authentication, Cloud Firestore, Firebase Cloud Functions, TypeScript, Node.js, Firestore security rules, Firestore indexes, automated tests, Firebase Emulator (versions NOT VERIFIED).

## 8. Functional requirements
| ID | Requirement | Status |
|---|---|---|
| DB-FR-001 | The system shall support: User management and profile. | NOT VERIFIED |
| DB-FR-002 | The system shall support: Authentication-related workflows. | NOT VERIFIED |
| DB-FR-003 | The system shall support: Role-based authorization. | NOT VERIFIED |
| DB-FR-004 | The system shall support: Trip management. | NOT VERIFIED |
| DB-FR-005 | The system shall support: Booking management (server-validated prices/status). | NOT VERIFIED |
| DB-FR-006 | The system shall support: Agency management. | NOT VERIFIED |
| DB-FR-007 | The system shall support: Group expenses. | NOT VERIFIED |
| DB-FR-008 | The system shall support: Safety records (SOS, check-ins, live location). | NOT VERIFIED |
| DB-FR-009 | The system shall support: Notifications. | NOT VERIFIED |
| DB-FR-010 | The system shall support: AI-related server operations. | NOT VERIFIED |
| DB-FR-011 | The system shall support: Audit logging. | NOT VERIFIED |
| DB-FR-012 | The system shall support: Idempotency. | NOT VERIFIED |
| DB-FR-013 | The system shall support: System configuration. | NOT VERIFIED |

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| DB-NFR-001 | All privileged operations shall be authorized on the backend. |
| DB-NFR-002 | Client-supplied roles, prices and payment status shall never be trusted. |
| DB-NFR-003 | Secrets shall never appear in client code or documentation. |
| DB-NFR-004 | Inputs shall be validated and errors handled with defined error responses. |
| DB-NFR-005 | Private user data and location data shall be accessible only to authorized parties. |
| DB-NFR-006 | Changes shall be covered by automated tests before release. |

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
