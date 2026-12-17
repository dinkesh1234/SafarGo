# Database PRD

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Database (Central Backend)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Product requirements for Database (Central Backend).

## 1. Product / module overview
Central backend and shared data foundation: Firebase Authentication, Cloud Firestore, Cloud Functions (TypeScript/Node.js), security rules, indexes, validation and tests.

## 2. Vision
PLAN → ORGANIZE → BOOK → TRAVEL → MONITOR → STAY SAFE → MANAGE, with the intelligence loop PLAN → MONITOR → DETECT CHANGE → EXPLAIN → REPLAN → KEEP TRAVELER SAFE.

## 3. Business objectives
- Provide an integrated travel experience instead of disconnected tools.
- Keep one central backend and one shared source of truth.
- Build SafarGo-owned travel intelligence over time.
- Enable agency/franchise and administrative management on the same backend.

## 4. Target users
- Travel App (client)
- Future Admin module
- Future Agency/Franchise module
- AI services (server side)

## 5. User problems
- Travel planning, bookings, expenses, safety and assistance are scattered across tools.
- Group trips and shared costs are hard to coordinate.
- Travelers need trustworthy, non-fabricated travel information.

## 6. Scope
Feature areas (PLANNED; implementation NOT VERIFIED):
- User management and profile
- Authentication-related workflows
- Role-based authorization
- Trip management
- Booking management (server-validated prices/status)
- Agency management
- Group expenses
- Safety records (SOS, check-ins, live location)
- Notifications
- AI-related server operations
- Audit logging
- Idempotency
- System configuration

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
| User management and profile | P1 | NOT VERIFIED |
| Authentication-related workflows | P1 | NOT VERIFIED |
| Role-based authorization | P1 | NOT VERIFIED |
| Trip management | P1 | NOT VERIFIED |
| Booking management (server-validated prices/status) | P2 | NOT VERIFIED |
| Agency management | P2 | NOT VERIFIED |
| Group expenses | P2 | NOT VERIFIED |
| Safety records (SOS, check-ins, live location) | P2 | NOT VERIFIED |
| Notifications | P2 | NOT VERIFIED |
| AI-related server operations | P3 | NOT VERIFIED |
| Audit logging | P3 | NOT VERIFIED |
| Idempotency | P3 | NOT VERIFIED |
| System configuration | P3 | NOT VERIFIED |

Priorities are *recommendations* pending Project Lead approval.

## 11. User stories
- As a travel app (client), I want user management and profile so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app (client), I want authentication-related workflows so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app (client), I want role-based authorization so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app (client), I want trip management so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app (client), I want booking management (server-validated prices/status) so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a travel app (client), I want agency management so that my journey is managed in one connected place. (Status: NOT VERIFIED)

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
