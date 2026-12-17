# SafarGo — Database Architecture

> Version: 2.0 | Status: Implemented Serverless Baseline (Cloud Firestore & Firebase Functions v2)

## Purpose and Scope
This document defines the serverless database architecture of SafarGo. It serves the SafarGo Android application, the SafarGo AI/ML intelligence system, and future Admin/Agency modules through one unified backend. (The earlier traveler website has been discontinued.)

## Architectural Foundation
- **Identity & Authentication**: Firebase Authentication (federated social logins, email/password, phone SMS).
- **Primary Database**: Google Cloud Firestore (multi-region NoSQL document store with strict security rules).
- **Compute / Trusted Operations**: Firebase Cloud Functions (2nd Generation, Node.js 20+ runtime).
- **Access Control**: Restrictive, deny-by-default Firestore Security Rules with Role-Based Access Control (RBAC).
- **Validation**: Zod schema validation across all API callables and internal domain contracts.
- **Local Emulation**: Firebase Emulator Suite for offline testing and continuous integration.

## Trust Boundaries & Data Flow
1. **Direct Firestore Access with Deny-by-Default Rules**:
   - Clients read published destinations, packages, public trips, and their own authorized personal records.
   - Unauthorized reads or writes are rejected at the database engine level.
2. **Cloud Functions v2 for Privileged Workflows**:
   - Booking creation with idempotency and trusted server-side price evaluation.
   - Provider status callbacks and payment confirmations.
   - Main Admin bootstrapping, role assignments, and agency onboarding.
   - Emergency SOS triggers and time-bounded live-location broadcasts.
   - Group expense creation and mathematical split validation.

## Platform Compatibility
- **Android App**: Firebase Android SDK (`Travel app`, Kotlin + XML, MVVM).
- **AI/ML Intelligence System**: Planned integration with central Cloud Functions and Firestore (`AI/`).
- **Admin & Agency/Franchise Systems**: Planned future modules (`Admin/`).
- **Travel Website**: *DISCONTINUED* (removed from repository).
- Cross-platform parity is maintained through identical collection contracts and function signatures.
