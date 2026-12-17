# SafarGo — Database Tasks & Milestones

> Version: 2.0 | Status: Backend Foundation Complete; Awaiting Live Firebase Project

## Phase 1: Serverless Backend Foundation (Completed)
- [x] Configure Firebase CLI layout (`firebase.json`, `.firebaserc`) inside `Database/`.
- [x] Define Firestore Security Rules (`firestore.rules`) with RBAC and deny-by-default logic.
- [x] Configure composite indexes (`firestore.indexes.json`).
- [x] Implement strict TypeScript 2nd Gen Cloud Functions (`functions/src/`).
- [x] Implement Zod request schemas and domain types.
- [x] Implement centralized error handling and privacy-preserving logger.
- [x] Implement business services: `authService`, `tripService`, `bookingService`, `agencyService`, `expenseService`, `safetyService`.
- [x] Implement Vitest automated unit tests (31 passing tests covering validation, auth, logic, and rules).
- [x] Document backend architecture, API contracts, and owner checklist in `Database/README.md`.

## Phase 2: Live Firebase Provisioning (Owner Responsibility)
- [ ] Create Firebase project in Firebase Console.
- [ ] Enable Authentication providers (Email/Password, Google).
- [ ] Create Cloud Firestore database in target region.
- [ ] Configure `ADMIN_BOOTSTRAP_SECRET` secret in Firebase Functions.
- [ ] Deploy Firestore rules and indexes (`firebase deploy --only firestore:rules,firestore:indexes`).
- [ ] Deploy Cloud Functions (`firebase deploy --only functions`).
- [ ] Run one-time `bootstrapMainAdmin` workflow.

## Phase 3: Client Integration (Approved Future Phase)
- [~] Web Client integration (`Travel website` — **DISCONTINUED** and removed from repository).
- [ ] Android Client integration (`Travel app` Google Services plugin & Firebase KTX).
- [ ] Future iOS Client integration.
