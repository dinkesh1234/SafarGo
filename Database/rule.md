# SafarGo — Database Rules & Policies

> Version: 2.0 | Status: Implemented Serverless Security Policies

## Security Mandates
- **Deny-by-default access**: All documents are inaccessible unless explicitly allowed.
- **Client Privilege Isolation**: Role elevation, payment updates, and booking writes are rejected for clients.
- **Data Minimization & Redaction**: Passwords and raw payment credentials are never stored. Logging automatically redacts sensitive data and precise coordinates.
- **Time-Bounded Geolocation**: Live-location records expire automatically (max 24 hours) and can be immediately revoked.
- **Idempotent Operations**: Booking creations enforce uniqueness across retries to prevent duplicate orders.
- **Audit Trails**: All administrative role assignments, agency creations, and provider confirmations are logged to immutable `audit_logs`.
