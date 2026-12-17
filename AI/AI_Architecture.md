# AI Architecture

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** AI (SafarGo Intelligence System)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Architecture of AI (SafarGo Intelligence System): current (unverified) versus target.

## Overview and goals
Intelligence layer combining SafarGo-owned travel data, SafarGo ML models, two external AI providers and a SafarGo AI Manager/Orchestrator.

Goals: one central backend, one source of truth, shared identity, modular services, controlled AI interfaces, secure server-side logic.

## Design principles
- No independent backend per module.
- No duplicate business logic across clients.
- Authorized data access only.

## Technology stack
Not verified. Planned: SafarGo data pipelines, ML models, two external AI APIs, orchestrator service

## Components
- Data collection pipelines
- Data validation and cleaning
- Knowledge database
- ML models
- Provider adapters
- AI Manager / Orchestrator
- Evaluation harness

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
