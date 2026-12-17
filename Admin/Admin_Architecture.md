# Admin Architecture

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** Admin  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Architecture of Admin: current (unverified) versus target.

## Overview and goals
Centralized administrative and operational management system for the platform. Treated as FUTURE / partially implemented unless evidence proves otherwise.

Goals: one central backend, one source of truth, shared identity, modular services, controlled AI interfaces, secure server-side logic.

## Design principles
- No independent backend per module.
- No duplicate business logic across clients.
- Authorized data access only.

## Technology stack
Not verified. Intended to connect to the same central backend

## Components
- Dashboard
- User/role screens
- Agency screens
- Booking oversight screens
- Reports
- Audit log viewer
- Configuration screens

## Target architecture (PLANNED)
```text
SAFARGO ANDROID APP
        |
        v
SAFARGO CENTRAL BACKEND (Auth | Business logic | Database services)
        |
 +------+--------+----------------+
 |               |                |
 Firestore   AI services/ML   External providers
 |               |                |
 +------+--------+----------------+
        v
 SHARED SAFARGO SERVICES
        |
  FUTURE ADMIN   FUTURE AGENCY/FRANCHISE
```

## Current architecture
**NOT VERIFIED.** Requires repository inspection.

## Differences current vs target
| Area | Current | Target |
|---|---|---|
| Android ↔ backend | NOT VERIFIED | Firebase + Cloud Functions |
| AI | NOT VERIFIED | Manager + ML + 2 providers |
| Admin | NOT VERIFIED (treated as future) | Uses central backend |
| Payments | NOT VERIFIED | Provider via backend |

## Data flow, authentication and security
Client authenticates via Firebase Auth; privileged actions go to backend functions that validate roles, prices and payment status; Firestore rules restrict direct access. Details pending verification.

## Scalability, limitations
Not assessed. Known limitation: this document has no source-code evidence.
