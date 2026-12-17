# Travel App PRD

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Travel App  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Product requirements for Travel App.

## 1. Product / module overview
Android-first traveler application (Kotlin, XML layouts, MVVM, AndroidX/Material, Firebase) and the main active product interface.

## 2. Vision
PLAN → ORGANIZE → BOOK → TRAVEL → MONITOR → STAY SAFE → MANAGE, with the intelligence loop PLAN → MONITOR → DETECT CHANGE → EXPLAIN → REPLAN → KEEP TRAVELER SAFE.

## 3. Business objectives
- Provide an integrated travel experience instead of disconnected tools.
- Keep one central backend and one shared source of truth.
- Build SafarGo-owned travel intelligence over time.
- Enable agency/franchise and administrative management on the same backend.

## 4. Target users
- Traveler / Customer

## 5. User problems
- Travel planning, bookings, expenses, safety and assistance are scattered across tools.
- Group trips and shared costs are hard to coordinate.
- Travelers need trustworthy, non-fabricated travel information.

## 6. Scope
Feature areas (PLANNED; implementation NOT VERIFIED):
- Splash and onboarding
- Registration and login
- User profile
- Home dashboard
- Destination discovery
- Trip planning
- Itinerary management
- Booking records
- Group travel
- Expense management
- Maps and location
- Notifications
- Safety features (SOS, live location)
- AI travel assistant
- Settings and preferences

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
| Splash and onboarding | P1 | NOT VERIFIED |
| Registration and login | P1 | NOT VERIFIED |
| User profile | P1 | NOT VERIFIED |
| Home dashboard | P1 | NOT VERIFIED |
| Destination discovery | P2 | NOT VERIFIED |
| Trip planning | P2 | NOT VERIFIED |
| Itinerary management | P2 | NOT VERIFIED |
| Booking records | P2 | NOT VERIFIED |
| Group travel | P2 | NOT VERIFIED |
| Expense management | P3 | NOT VERIFIED |
| Maps and location | P3 | NOT VERIFIED |
| Notifications | P3 | NOT VERIFIED |
| Safety features (SOS, live location) | P3 | NOT VERIFIED |
| AI travel assistant | P3 | NOT VERIFIED |
| Settings and preferences | P3 | NOT VERIFIED |

Priorities are *recommendations* pending Project Lead approval.

## 11. User stories
- As a traveler / customer, I want splash and onboarding so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a traveler / customer, I want registration and login so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a traveler / customer, I want user profile so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a traveler / customer, I want home dashboard so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a traveler / customer, I want destination discovery so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a traveler / customer, I want trip planning so that my journey is managed in one connected place. (Status: NOT VERIFIED)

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
