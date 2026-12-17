# SafarGo Decision Log

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** SafarGo (Project-wide)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Recorded decisions.

| ID | Date | Decision | Reason | Impact | Status | Source |
|---|---|---|---|---|---|---|
| DEC-001 | Unknown | One central backend for all clients | Avoid duplicate logic; single source of truth | All modules use shared services | Accepted (per briefing) | Master briefing |
| DEC-002 | Unknown | Brand name is SafarGo | Current identity; legacy TravelGenie names exist | Document inconsistencies, do not change code | Accepted (per briefing) | Master briefing |
| DEC-003 | Unknown | Traveler website discontinued | Project decision | Not documented as active | Accepted (per briefing) | Master briefing |
| DEC-004 | Unknown | 50/25/25 AI split is a planning idea only | Not a verified distribution | No fixed requirement | Accepted (per briefing) | Master briefing |
| DEC-005 | Unknown | Documentation task is read-only to source | Protect project | Docs written to SafarGo_Documentation/ | Accepted (per briefing) | Master briefing |
| DEC-006 | Unknown | Admin treated as future unless proven | No evidence | Labelled PLANNED | Accepted (per briefing) | Master briefing |
| DEC-007 | Unknown | Backend authorizes roles, prices, payment status | Security principle | Client never trusted | Accepted (per briefing) | Master briefing |

## Open decisions
- OPEN-001: Payment gateway.
- OPEN-002: AI provider choices.
- OPEN-003: Repository access for audit.
