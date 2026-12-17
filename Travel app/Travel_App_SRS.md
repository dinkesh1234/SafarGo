# Travel App SRS

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Travel App  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Software requirements for Travel App.

## 1. Introduction / 2. Purpose / 3. Scope
Android-first traveler application (Kotlin, XML layouts, MVVM, AndroidX/Material, Firebase) and the main active product interface.

## 4. Definitions
- **Traveler:** end user of the Android app. **Central backend:** Firebase-based trusted logic. **AI Manager:** planned orchestrator. **Agency member:** staff or owner of an agency.

## 5. Overall description
Target architecture: Android app → central backend → Firestore / AI services / external providers; future Admin and Agency modules use the same backend.

## 6. User classes
- Traveler / Customer

## 7. Operating environment
Android, Kotlin, XML layouts, MVVM, AndroidX, Material components, Firebase Authentication, Firestore repositories, backend API calls (versions NOT VERIFIED).

## 8. Functional requirements
| ID | Requirement | Status |
|---|---|---|
| TA-FR-001 | The system shall support: Splash and onboarding. | NOT VERIFIED |
| TA-FR-002 | The system shall support: Registration and login. | NOT VERIFIED |
| TA-FR-003 | The system shall support: User profile. | NOT VERIFIED |
| TA-FR-004 | The system shall support: Home dashboard. | NOT VERIFIED |
| TA-FR-005 | The system shall support: Destination discovery. | NOT VERIFIED |
| TA-FR-006 | The system shall support: Trip planning. | NOT VERIFIED |
| TA-FR-007 | The system shall support: Itinerary management. | NOT VERIFIED |
| TA-FR-008 | The system shall support: Booking records. | NOT VERIFIED |
| TA-FR-009 | The system shall support: Group travel. | NOT VERIFIED |
| TA-FR-010 | The system shall support: Expense management. | NOT VERIFIED |
| TA-FR-011 | The system shall support: Maps and location. | NOT VERIFIED |
| TA-FR-012 | The system shall support: Notifications. | NOT VERIFIED |
| TA-FR-013 | The system shall support: Safety features (SOS, live location). | NOT VERIFIED |
| TA-FR-014 | The system shall support: AI travel assistant. | NOT VERIFIED |
| TA-FR-015 | The system shall support: Settings and preferences. | NOT VERIFIED |

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| TA-NFR-001 | All privileged operations shall be authorized on the backend. |
| TA-NFR-002 | Client-supplied roles, prices and payment status shall never be trusted. |
| TA-NFR-003 | Secrets shall never appear in client code or documentation. |
| TA-NFR-004 | Inputs shall be validated and errors handled with defined error responses. |
| TA-NFR-005 | Private user data and location data shall be accessible only to authorized parties. |
| TA-NFR-006 | Changes shall be covered by automated tests before release. |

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
