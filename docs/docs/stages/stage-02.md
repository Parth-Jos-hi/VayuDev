# Stage 2 — Authentication and authorization

**Status / evidence:** Confirmed complete.

**Objective:** Authenticate users and enforce role and resource-level permissions.

### Work and requirements
- Retain Supabase Auth integration; validate token signature, issuer, audience, expiration and subject against configured issuer/JWKS or existing supported signing method.
- Load trusted user identity and role from authorized sources; never accept user ID or role injection from profile updates.
- Implement own-profile read/update, role checks and ownership checks; owner approval remains Stage 9.
- Document authorization matrix and test missing, invalid, expired and unauthorized credentials; avoid exposing token or claim secrets in logs.

### Files and folders (reuse actual equivalents)
- `backend/app/core/security.py` — proposed home of JWT validation (reuse current implementation).
- `backend/app/core/permissions.py` — role and resource permission checks (verify path).
- `backend/app/api/routes/auth.py` — profile endpoints (verify existing router path).
- `backend/app/schemas/users.py`, `backend/app/db/models/users.py` — profile schema/model (verify paths).
- `backend/tests/api/test_auth.py`, `backend/tests/unit/test_jwt.py`, `test_permissions.py`, `test_user_schemas.py` — known tests.

### Completion gate
Profile and auth regression suite passes; ordinary users cannot self-promote or access other owners’ resources.

### Learning topics
JWT, issuer/audience, dependency injection, RBAC, object-level authorization.
