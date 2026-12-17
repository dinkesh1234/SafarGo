# Admin PRD

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Admin  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Product requirements for Admin.

## 1. Product / module overview
Centralized administrative and operational management system for the platform. Treated as FUTURE / partially implemented unless evidence proves otherwise.

## 2. Vision
PLAN → ORGANIZE → BOOK → TRAVEL → MONITOR → STAY SAFE → MANAGE, with the intelligence loop PLAN → MONITOR → DETECT CHANGE → EXPLAIN → REPLAN → KEEP TRAVELER SAFE.

## 3. Business objectives
- Provide an integrated travel experience instead of disconnected tools.
- Keep one central backend and one shared source of truth.
- Build SafarGo-owned travel intelligence over time.
- Enable agency/franchise and administrative management on the same backend.

## 4. Target users
- Main Administrator
- Agency / Franchise Owner
- Agency Staff / Sub-admin

## 5. User problems
- Travel planning, bookings, expenses, safety and assistance are scattered across tools.
- Group trips and shared costs are hard to coordinate.
- Travelers need trustworthy, non-fabricated travel information.

## 6. Scope
Feature areas (PLANNED; implementation NOT VERIFIED):
- User management
- Role and permission management
- Agency and franchise management
- Booking oversight
- Platform monitoring
- Reports and analytics
- Support operations
- Travel package and destination management
- Configuration management
- Audit log review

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
| User management | P1 | NOT VERIFIED |
| Role and permission management | P1 | NOT VERIFIED |
| Agency and franchise management | P1 | NOT VERIFIED |
| Booking oversight | P1 | NOT VERIFIED |
| Platform monitoring | P2 | NOT VERIFIED |
| Reports and analytics | P2 | NOT VERIFIED |
| Support operations | P2 | NOT VERIFIED |
| Travel package and destination management | P2 | NOT VERIFIED |
| Configuration management | P2 | NOT VERIFIED |
| Audit log review | P3 | NOT VERIFIED |

Priorities are *recommendations* pending Project Lead approval.

## 11. User stories
- As a main administrator, I want user management so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a main administrator, I want role and permission management so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a main administrator, I want agency and franchise management so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a main administrator, I want booking oversight so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a main administrator, I want platform monitoring so that my journey is managed in one connected place. (Status: NOT VERIFIED)
- As a main administrator, I want reports and analytics so that my journey is managed in one connected place. (Status: NOT VERIFIED)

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
