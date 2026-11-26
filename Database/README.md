# SafarGo Serverless Backend (Firebase & Cloud Firestore)

> **Shared Serverless Architecture for SafarGo Web, Android, and Future iOS Clients**

---

## 1. Architecture Overview

SafarGo uses a single, unified Firebase project to serve all client platforms:
- **Authentication**: Firebase Authentication (Email/Password, Google, Phone/SMS).
- **Application Database**: Cloud Firestore (NoSQL document store with strict security rules).
- **Trusted Business Operations**: Firebase Cloud Functions (2nd Generation, Node.js 20+ runtime).
- **Input Validation**: Zod runtime schema validation.
- **Access Control & RBAC**: Firestore Security Rules + Firebase Auth Custom Claims.
- **Local Development**: Firebase Emulator Suite (Auth, Firestore, Functions, UI).

```
                      +-----------------------------+
                      |       SafarGo Clients       |
                      |  (Web React / Android Kotlin|
                      |       / Future iOS)         |
                      +--------------+--------------+
                                     |
               +---------------------+---------------------+
               |                                           |
    [Firestore Direct SDK]                     [Cloud Functions v2]
(Strict Deny-by-Default Rules)             (Trusted Business Operations)
               |                                           |
               |                                           |
               v                                           v
    +--------------------------------------------------------------+
    |                        Cloud Firestore                       |
    | (users, trips, bookings, packages, safety_checkins, audit)   |
    +--------------------------------------------------------------+
```

---

## 2. Directory Layout

All backend configuration and source code are located in `Database/`:

```text
Database/
├── firebase.json                # Firebase configuration (rules, indexes, functions, emulators)
├── .firebaserc                  # Project environments (safargo-dev, safargo-staging, safargo-prod)
├── firestore.rules              # Restrictive Firestore Security Rules
├── firestore.indexes.json       # Firestore composite query indexes
├── package.json                 # Backend root orchestration scripts
├── README.md                    # Comprehensive backend manual
├── functions/
│   ├── package.json             # Cloud Functions dependencies & test scripts
│   ├── tsconfig.json            # Strict TypeScript configuration
│   ├── .env.example             # Safe environment variable placeholders
│   ├── src/
│   │   ├── index.ts             # Exported 2nd Gen Cloud Functions
│   │   ├── config/              # Firebase Admin SDK & environment validator
│   │   ├── constants/           # Roles, booking/payment statuses, collections
│   │   ├── types/               # TypeScript interfaces & domain models
│   │   ├── validators/          # Zod request & data schemas
│   │   ├── middleware/          # Auth context, App Check, Role checking, Audit logger
│   │   ├── services/            # Pure, testable business services:
│   │   │   ├── authService.ts     (Profile initialization, bootstrap, role assignment)
│   │   │   ├── tripService.ts     (Trip CRUD, collaborators, AI suggestion boundary)
│   │   │   ├── bookingService.ts  (Transactional booking, idempotency, trusted price)
│   │   │   ├── agencyService.ts   (Franchise management, cross-agency isolation)
│   │   │   ├── expenseService.ts  (Group expense split calculation & validation)
│   │   │   └── safetyService.ts   (SOS trigger, time-bounded live location)
│   │   └── utils/               # Sanitized logger & Centralized Error handling
│   └── test/                    # Vitest unit, validation, and security rules test suites
```

---

## 3. Data Model & Firestore Collections

| Collection | Ownership / Access Scope | Write Method | Key Fields & Security |
|---|---|---|---|
| `users` | Own user (`uid == auth.uid`) or Main Admin read. | Auth Trigger / Cloud Function / Restricted client update. | Client can only update `displayName`, `phoneNumber`, `preferences`, `emergencyContacts`. Role & agencyId modifications are rejected. |
| `agencies` | Authenticated users (active agencies); Main Admin. | Main Admin only via `createAgency`. | Franchise profile, commission rate, contact details, active flag. |
| `agency_members` | Assigned franchise admin & Main Admin. | Cloud Function `addAgencyMember`. | Franchise staff assignment and membership isolation. |
| `trips` | Owner (`ownerId`) and participants (`participants` array). | Client write (owner only) & `shareTrip` function. | Travel itinerary, dates, destination, visibility (`private`, `shared`, `public`). |
| `bookings` | Customer (`userId`) or assigned agency or Main Admin. | **Cloud Function only** (`createBooking`). Direct client writes denied. | Idempotency key, passenger list, server-computed price, bookingStatus (`pending`, `confirmed`, `cancelled`), paymentStatus (`unpaid`, `paid`). |
| `destinations` | Public read; Main Admin write. | Main Admin. | Base catalog prices, descriptions, images, tags. |
| `travel_packages`| Public read (published); Agency or Main Admin write. | Agency Admin (own agency) or Main Admin. | Price per person, inclusions, exclusions, max participants. |
| `group_expenses` | Confirmed trip participants. | **Cloud Function only** (`createGroupExpense`). | Total amount, payer, split breakdown (mathematically validated: sum of shares == total). |
| `safety_checkins`| User or Main Admin. | **Cloud Function only** (`triggerSafetySos`). | SOS alert status, timestamp, 24-hour expiration, notification dispatch. |
| `live_locations` | Explicit authorized recipients (`authorizedRecipientUids`). | **Cloud Function only** (`updateLiveLocation`, `revokeLiveLocation`). | Time-bounded expiration (`expiresAt`), revocation flag, latitude, longitude. Denied once expired or revoked. |
| `notifications` | Recipient (`recipientUid == auth.uid`). | Cloud Functions dispatch; client update only for `read: true`. | In-app alerts for bookings, trips, safety. |
| `audit_logs` | Main Admin read-only. | Server Admin SDK append-only. Direct client writes denied. | Security events, role assignments, agency creations, provider updates. |
| `idempotency_keys`| Server-only. | Server transaction only. Direct client access denied. | Atomic duplicate prevention for booking requests. |

---

## 4. Roles & Permissions (RBAC)

1. **Customer (`role: 'customer'`)**:
   - Accesses only their personal user profile, private bookings, and trips where they are the owner or a listed participant.
   - Cannot read another user's personal profile or bookings.
   - Cannot modify system roles or mark payments as paid.

2. **Franchise / Sub-admin (`role: 'franchise_admin'`, `agencyId: '...'`)**:
   - Accesses only bookings, packages, and staff assigned to their specific `agencyId`.
   - Strictly prohibited from cross-agency queries or customer records outside their agency.
   - Cannot escalate their own permissions or create other agencies.

3. **Main Admin (`role: 'main_admin'`)**:
   - Platform-wide governance, agency onboarding, role assignments, and audit log inspection.
   - Initialized through a secure, owner-controlled one-time bootstrap workflow.

---

## 5. Security & Privacy Controls

- **Deny by Default**: Any operation without an explicit `allow` statement in `firestore.rules` is rejected.
- **Client Privilege Isolation**: Role elevation, payment updates, and booking creations directly submitted to Firestore are rejected by security rules.
- **Idempotency**: `createBooking` uses a unique client-supplied idempotency key inside a Firestore transaction. Network retries do not trigger duplicate charges or bookings.
- **Privacy-Preserving Logs**: The server logger automatically masks credentials, JWT bearer tokens, credit card numbers, passwords, and sensitive coordinates.
- **Time-Bounded Location Access**: Live location records contain an explicit `expiresAt` timestamp (max 24 hours). Security rules reject reads if `request.time.toMillis() >= resource.data.expiresAt` or if `isRevoked == true`.

---

## 6. Local Development & Testing

### Prerequisites
- Node.js: `v20.x` or higher (Current: `v24.20.0`).
- npm: `v10.x` or higher (Current: `11.19.0`).
- Java JRE/JDK 11+ (Required by the Google Cloud Firestore Emulator binary).

### Available Commands
Run these commands from `Database/` or specify `--prefix functions`:

```powershell
# Compile TypeScript functions with strict checking
npm --prefix functions run build

# Run TypeScript type check without emit
npm --prefix functions run lint

# Run automated Vitest test suite (Unit tests, validators, security rules)
npm --prefix functions run test
```

---

## 7. Client Integration Guide

### A. Web Application (`Travel website`)
1. Install Firebase Client SDK:
   ```bash
   npm install firebase
   ```
2. Create `src/lib/firebase.ts`:
   ```typescript
   import { initializeApp } from "firebase/app";
   import { getAuth } from "firebase/auth";
   import { getFirestore } from "firebase/firestore";
   import { getFunctions, httpsCallable } from "firebase/functions";

   const firebaseConfig = {
     apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
     authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
     projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
     storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
     messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
     appId: import.meta.env.VITE_FIREBASE_APP_ID,
   };

   export const app = initializeApp(firebaseConfig);
   export const auth = getAuth(app);
   export const db = getFirestore(app);
   export const functions = getFunctions(app);
   ```

### B. Android Application (`Travel app`)
1. In `Travel app/build.gradle.kts`:
   ```kotlin
   plugins {
       alias(libs.plugins.android.application) apply false
       id("com.google.gms.google-services") version "4.4.2" apply false
   }
   ```
2. In `Travel app/app/build.gradle.kts`:
   ```kotlin
   plugins {
       alias(libs.plugins.android.application)
       id("com.google.gms.google-services")
   }

   dependencies {
       implementation(platform("com.google.firebase:firebase-bom:33.7.0"))
       implementation("com.google.firebase:firebase-auth-ktx")
       implementation("com.google.firebase:firebase-firestore-ktx")
       implementation("com.google.firebase:firebase-functions-ktx")
   }
   ```
3. Place `google-services.json` inside `Travel app/app/`.

---

## 8. Firebase Production Setup Checklist for Project Owner

When you are ready to provision the live Firebase project, follow these exact steps:

1. **Create Firebase Project**:
   - Go to [Firebase Console](https://console.firebase.google.com/) and create a project named `safargo-prod` (and optionally `safargo-dev`).
2. **Register Applications**:
   - Add a **Web App** (copy credentials to `.env.local` for the website).
   - Add an **Android App** (package name: `com.example.travelgenie`, SHA-1 fingerprint for Google Sign-In; download `google-services.json` into `Travel app/app/`).
3. **Enable Authentication**:
   - In Firebase Console > Authentication > Sign-in method: Enable **Email/Password** and **Google**.
4. **Provision Cloud Firestore**:
   - In Firebase Console > Firestore Database > Create database.
   - Choose production mode and select your closest primary region (e.g., `asia-south1` or `us-central1`).
5. **Configure Firebase CLI**:
   ```powershell
   npm install -g firebase-tools
   firebase login
   cd Database
   firebase use --add
   ```
6. **Set Environment Secrets**:
   - Configure your secret for Main Admin bootstrap:
     ```powershell
     firebase functions:secrets:set ADMIN_BOOTSTRAP_SECRET
     ```
7. **Deploy Firestore Rules and Indexes**:
   ```powershell
   firebase deploy --only firestore:rules,firestore:indexes
   ```
8. **Deploy Cloud Functions**:
   ```powershell
   firebase deploy --only functions
   ```
9. **One-Time Main Admin Bootstrap**:
   - Sign up with the project owner account.
   - Execute the callable function `bootstrapMainAdmin({ secret: "<YOUR_SECRET>" })`.
   - The caller is promoted to `main_admin` and the bootstrap lock is permanently sealed.

