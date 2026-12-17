# SafarGo Project Memory

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** SafarGo (Project-wide)  
**Version:** 0.1 (briefing-derived draft)  
**Date:** 2026-12-17  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Project briefing only (SafarGo master documentation prompt). The repository was **not inspected** (GitHub could not be connected). Every statement about current implementation is **NOT VERIFIED**. Items taken from the vision are **PLANNED**. Historical names are discovery references, not proof.
> **Status labels:** IMPLEMENTED / PARTIALLY IMPLEMENTED / PLANNED / NOT IMPLEMENTED / NOT VERIFIED / BLOCKED.

## Document purpose
Context file for future AI assistants.

## Introduction
SafarGo: Android-first intelligent travel platform. Brand: SafarGo. Tagline: *Your journey. Your way.*

## Vision
PLAN → ORGANIZE → BOOK → TRAVEL → MONITOR → STAY SAFE → MANAGE. Intelligence loop: PLAN → MONITOR → DETECT CHANGE → EXPLAIN → REPLAN → KEEP TRAVELER SAFE.

## Expected folder structure
```text
SafarGo/ .vscode/ Admin/ AI/ Database/ docs/ image/ "Travel app"/
```
(Actual structure NOT VERIFIED.)

## Technologies
Android/Kotlin/XML/MVVM; Firebase Auth, Firestore, Cloud Functions (TypeScript/Node.js).

## Modules
Travel app = main interface. Database = central backend. AI = intelligence layer (50/25/25 is only an early idea, not a requirement). Admin = future unless proven.

## Rules
Preserve architecture; no unnecessary rewrites; validate inputs; test; keep docs updated; never expose secrets; no duplicate systems without approval. Authentication ≠ authorization; least privilege; never trust client prices/roles/payment status; never claim SOS delivery without evidence; AI must not invent prices, bookings or availability.

## Governance
Project Lead is final decision-maker. Major architecture change, deletion, migration, deployment or purchase needs approval.

## Current status
Repository audit **not done** (GitHub not connected). All implementation claims NOT VERIFIED.

## Historical references (unverified)
Functions: onUserCreated, updateProfile, bootstrapMainAdmin, setUserRole, requestAccountDeletion, createTrip, shareTrip, generateAiItinerarySuggestion, createBooking, confirmBookingProvider, createAgency, addAgencyMember, createGroupExpense, triggerSafetySos, updateLiveLocation, revokeLiveLocation.
Collections: users, agencies, agency_members, trips, bookings, destinations, travel_packages, group_expenses, safety_checkins, live_locations, notifications, audit_logs, idempotency_keys, system_config.

## Known bugs / pending / open questions
Known bugs: none recorded. Pending: full repository audit. Open: see Decision Log.

## Instructions for future AI assistants
1. Inspect the repository before asserting anything.
2. Evidence order: source/config > reproducible build/test output > current docs > historical reports > vision.
3. Never invent features, APIs, fields, models, tests or results.
4. Do not modify source, deploy, or expose secrets.
5. Update this file after every audit.
