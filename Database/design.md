# SafarGo — Database Design & Schema Specification

> Version: 2.0 | Status: Implemented Serverless Data Model

## Collections Specification

### 1. `users`
- **Document ID**: `auth.uid`
- **Ownership**: Private to the user (`auth.uid == userId`); Main Admin has read-only oversight.
- **Fields**: `uid`, `email`, `displayName`, `phoneNumber`, `role`, `agencyId` (optional), `preferences`, `emergencyContacts`, `disabled`, `createdAt`, `updatedAt`.
- **Integrity**: Clients cannot directly alter `role`, `agencyId`, or `disabled`.

### 2. `agencies`
- **Document ID**: Auto-generated UUID.
- **Ownership**: Main Admin managed; readable by authenticated users (when active).
- **Fields**: `id`, `name`, `code`, `address`, `contactEmail`, `contactPhone`, `isActive`, `commissionRate`, `createdById`, `createdAt`, `updatedAt`.

### 3. `agency_members`
- **Document ID**: Composite `${agencyId}_${memberUid}`.
- **Ownership**: Assigned franchise admin and Main Admin.
- **Fields**: `id`, `agencyId`, `uid`, `email`, `role`, `isActive`, `assignedBy`, `createdAt`.

### 4. `trips`
- **Document ID**: Auto-generated UUID.
- **Ownership**: Owner (`ownerId`) and participants (`participants` array).
- **Fields**: `id`, `ownerId`, `title`, `description`, `destination`, `startDate`, `endDate`, `visibility`, `participants`, `itinerary`, `agencyId`, `createdAt`, `updatedAt`.

### 5. `bookings`
- **Document ID**: Auto-generated UUID.
- **Ownership**: User (`userId`), assigned agency, Main Admin.
- **Write Control**: Server-only via `createBooking` and `confirmBookingProvider`.
- **Fields**: `id`, `userId`, `idempotencyKey`, `type`, `targetId`, `title`, `totalAmount`, `currency`, `bookingStatus`, `paymentStatus`, `passengerDetails`, `providerReference`, `providerConfirmedAt`, `createdAt`, `updatedAt`.

### 6. `destinations` & `travel_packages`
- **Ownership**: Public catalog read; Main Admin / Agency write.
- **Fields**: Titles, locations, base prices, tags, inclusions/exclusions, duration.

### 7. `group_expenses`
- **Document ID**: Auto-generated UUID.
- **Ownership**: Trip participants.
- **Fields**: `id`, `tripId`, `paidByUserId`, `title`, `amount`, `currency`, `splitBetween`, `createdAt`.

### 8. `safety_checkins` & `live_locations`
- **Document ID**: Check-in UUID / `userId` for active live location.
- **Ownership**: User and designated emergency contacts or explicit authorized recipients.
- **Fields**: `latitude`, `longitude`, `authorizedRecipientUids`, `expiresAt`, `isRevoked`, `status`.

### 9. `audit_logs` & `idempotency_keys`
- **Write Scope**: Server-only (Admin SDK).
- **Audit Logs Fields**: `action`, `actorUid`, `actorRole`, `targetCollection`, `targetId`, `metadata`, `timestamp`.
