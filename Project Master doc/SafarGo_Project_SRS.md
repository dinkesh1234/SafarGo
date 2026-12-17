# SafarGo Project SRS

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** SafarGo (Project-wide)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Software requirements for SafarGo (Project-wide).

## 1. Introduction / 2. Purpose / 3. Scope
Android-first intelligent travel platform: Android app + central backend + AI/ML + future Admin and Agency/Franchise ecosystem.

## 4. Definitions
- **Traveler:** end user of the Android app. **Central backend:** Firebase-based trusted logic. **AI Manager:** planned orchestrator. **Agency member:** staff or owner of an agency.

## 5. Overall description
Target architecture: Android app → central backend → Firestore / AI services / external providers; future Admin and Agency modules use the same backend.

## 6. User classes
- Traveler / Customer
- Main Administrator
- Agency / Franchise Owner
- Agency Staff / Sub-admin

## 7. Operating environment
Android (Kotlin, XML, MVVM), Firebase (Auth, Firestore, Cloud Functions, TypeScript/Node.js), AI/ML layer (planned) (versions NOT VERIFIED).

## 8. Functional requirements
| ID | Requirement | Status |
|---|---|---|
| SG-FR-001 | The system shall support: Travel planning. | NOT VERIFIED |
| SG-FR-002 | The system shall support: Destination discovery. | NOT VERIFIED |
| SG-FR-003 | The system shall support: Personalized itineraries. | NOT VERIFIED |
| SG-FR-004 | The system shall support: Trip management. | NOT VERIFIED |
| SG-FR-005 | The system shall support: Booking records. | NOT VERIFIED |
| SG-FR-006 | The system shall support: Group travel. | NOT VERIFIED |
| SG-FR-007 | The system shall support: Expense management. | NOT VERIFIED |
| SG-FR-008 | The system shall support: Location and travel monitoring. | NOT VERIFIED |
| SG-FR-009 | The system shall support: Safety and emergency assistance. | NOT VERIFIED |
| SG-FR-010 | The system shall support: AI travel assistant. | NOT VERIFIED |
| SG-FR-011 | The system shall support: Agency and franchise management. | NOT VERIFIED |
| SG-FR-012 | The system shall support: Centralized administration. | NOT VERIFIED |

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| SG-NFR-001 | All privileged operations shall be authorized on the backend. |
| SG-NFR-002 | Client-supplied roles, prices and payment status shall never be trusted. |
| SG-NFR-003 | Secrets shall never appear in client code or documentation. |
| SG-NFR-004 | Inputs shall be validated and errors handled with defined error responses. |
| SG-NFR-005 | Private user data and location data shall be accessible only to authorized parties. |
| SG-NFR-006 | Changes shall be covered by automated tests before release. |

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
