# AI PRD

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** AI (SafarGo Intelligence System)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Product requirements for AI (SafarGo Intelligence System).

## 1. Product / module overview
Intelligence layer combining SafarGo-owned travel data, SafarGo ML models, two external AI providers and a SafarGo AI Manager/Orchestrator.

## 2. Vision
PLAN → ORGANIZE → BOOK → TRAVEL → MONITOR → STAY SAFE → MANAGE, with the intelligence loop PLAN → MONITOR → DETECT CHANGE → EXPLAIN → REPLAN → KEEP TRAVELER SAFE.

## 3. Business objectives
- Provide an integrated travel experience instead of disconnected tools.
- Keep one central backend and one shared source of truth.
- Build SafarGo-owned travel intelligence over time.
- Enable agency/franchise and administrative management on the same backend.

## 4. Target users
- Travel App via backend
- Backend Cloud Functions
- Future Admin (monitoring)

## 5. User problems
- Travel planning, bookings, expenses, safety and assistance are scattered across tools.
- Group trips and shared costs are hard to coordinate.
- Travelers need trustworthy, non-fabricated travel information.

## 6. Scope
Feature areas (PLANNED; implementation NOT VERIFIED):
- SafarGo data intelligence (collection, validation, knowledge base)
- SafarGo machine learning (recommendations, budget estimation, pattern analysis)
- External AI provider 1 integration
- External AI provider 2 integration
- AI Manager: model/provider selection, fallback, response validation
- Evaluation: accuracy, reliability, hallucination
- Privacy and consent handling
- Usage and cost monitoring

## 7. Out of scope
- The traveler website (discontinued; not an active product).
- Any feature not confirmed by the Project Lead.
- Payment processing claims until a verified provider integration exists.

## 8. Functional requirements
See the matching SRS for IDs. Summary: one requirement per feature area in section 6.

## 9. Non-functional requirements
- Security: backend-enforced authorization; no client-trusted roles, prices or payment status.
- Privacy: protect personal, location and AI-request data; consent for preference use.
- Reliability: handle errors and provider failures gracefully.
- Maintainability: modular code, tests, up-to-date documentation.

## 10. Features and priorities
| Feature | Priority (proposed) | Status |
|---|---|---|
| SafarGo data intelligence (collection, validation, knowledge base) | P1 | NOT VERIFIED |
| SafarGo machine learning (recommendations, budget estimation, pattern analysis) | P1 | NOT VERIFIED |
| External AI provider 1 integration | P1 | NOT VERIFIED |
| External AI provider 2 integration | P1 | NOT VERIFIED |
| AI Manager: model/provider selection, fallback, response validation | P2 | NOT VERIFIED |
| Evaluation: accuracy, reliability, hallucination | P2 | NOT VERIFIED |
| Privacy and consent handling | P2 | NOT VERIFIED |
| Usage and cost monitoring | P2 | NOT VERIFIED |

Priorities are *recommendations* pending Project Lead approval.

## 11. User stories
- As a travel app via backend, I want safargo data intelligence (collection, validation, knowledge base) so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app via backend, I want safargo machine learning (recommendations, budget estimation, pattern analysis) so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app via backend, I want external ai provider 1 integration so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app via backend, I want external ai provider 2 integration so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app via backend, I want ai manager: model/provider selection, fallback, response validation so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app via backend, I want evaluation: accuracy, reliability, hallucination so that my journey is managed in one connected place. (Status: NOT VERIFIED)

## 12. Acceptance criteria
- Each feature has a verified implementation, a passing test and a matching SRS requirement before being marked IMPLEMENTED.
- No capability is claimed without repository evidence.

## 13. Dependencies
- Central backend (Firebase), Firestore rules/indexes, external providers (maps, AI, payments, notifications) — integration status NOT VERIFIED.

## 14. Risks
- Documentation drifts from code (mitigation: re-audit against repository).
- Naming inconsistency (TravelGenie vs SafarGo).
- AI hallucination and provider cost/failure.
- Unauthorized data access if rules are weak.

## 15. Success metrics (proposed)
- Requirement-to-test traceability coverage.
- Task completion rate for core journeys.
- AI factual-error rate on evaluation set.
- Security-rule test pass rate.

## 16. Open questions
- What is actually implemented in the repository?
- Which external integrations are live?
- Payment gateway choice and status?
- Admin implementation stage?
