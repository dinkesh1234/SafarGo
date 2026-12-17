# AI SRS

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** AI (SafarGo Intelligence System)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Software requirements for AI (SafarGo Intelligence System).

## 1. Introduction / 2. Purpose / 3. Scope
Intelligence layer combining SafarGo-owned travel data, SafarGo ML models, two external AI providers and a SafarGo AI Manager/Orchestrator.

## 4. Definitions
- **Traveler:** end user of the Android app. **Central backend:** Firebase-based trusted logic. **AI Manager:** planned orchestrator. **Agency member:** staff or owner of an agency.

## 5. Overall description
Target architecture: Android app → central backend → Firestore / AI services / external providers; future Admin and Agency modules use the same backend.

## 6. User classes
- Travel App via backend
- Backend Cloud Functions
- Future Admin (monitoring)

## 7. Operating environment
Not verified. Planned: SafarGo data pipelines, ML models, two external AI APIs, orchestrator service (versions NOT VERIFIED).

## 8. Functional requirements
| ID | Requirement | Status |
|---|---|---|
| AI-FR-001 | The system shall support: SafarGo data intelligence (collection, validation, knowledge base). | NOT VERIFIED |
| AI-FR-002 | The system shall support: SafarGo machine learning (recommendations, budget estimation, pattern analysis). | NOT VERIFIED |
| AI-FR-003 | The system shall support: External AI provider 1 integration. | NOT VERIFIED |
| AI-FR-004 | The system shall support: External AI provider 2 integration. | NOT VERIFIED |
| AI-FR-005 | The system shall support: AI Manager: model/provider selection, fallback, response validation. | NOT VERIFIED |
| AI-FR-006 | The system shall support: Evaluation: accuracy, reliability, hallucination. | NOT VERIFIED |
| AI-FR-007 | The system shall support: Privacy and consent handling. | NOT VERIFIED |
| AI-FR-008 | The system shall support: Usage and cost monitoring. | NOT VERIFIED |

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| AI-NFR-001 | All privileged operations shall be authorized on the backend. |
| AI-NFR-002 | Client-supplied roles, prices and payment status shall never be trusted. |
| AI-NFR-003 | Secrets shall never appear in client code or documentation. |
| AI-NFR-004 | Inputs shall be validated and errors handled with defined error responses. |
| AI-NFR-005 | Private user data and location data shall be accessible only to authorized parties. |
| AI-NFR-006 | Changes shall be covered by automated tests before release. |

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
