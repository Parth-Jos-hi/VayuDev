# Stage 9 — Owner management

**Status / evidence:** Explicitly confirmed by user.

**Objective:** Let legitimate owners register shops/facilities or claim existing venues without bypassing verification.

### Work and requirements
- 9.1 define owner profile/role and claim/submission workflow; states pending, approved, rejected, revoked (proposed; align with existing status policy). Owner role alone does not grant control of arbitrary venues.
- 9.2 add claim requests for existing OSM venues and new venue submissions with coordinates, category, contact/access/facility information. Decide whether supported shop categories require model constraint migration (existing categories exclude shop); do not silently force shop into a wrong category.
- 9.3 duplicate candidates based on identity, nearby coordinates and normalized name; human review for uncertain matches. Do not require OSM identity for manually registered venues; preserve source attribution.
- 9.4 evidence uploads via private object storage, restricted types/size, signed access, metadata stripping and review; no public identity documents. Approval workflow with audit actor, reason, timestamps, transaction and concurrency safeguards.
- 9.5 authorized owner updates for allowed fields (hours, capacity/availability, AC, purifier and facility claims); claims are distinct from independently verified facts. Reverification after material changes; prohibit direct updates to verified status or owner assignment.
- 9.6 owner API for own venues, claim/submission status, update and evidence; admin review API protected by role and resource policy. Frontend owner dashboard in Stage 13.
- 9.7 tests for owner approval, duplicate conflicts, non-owner writes, tampering, upload limits, revocation, new shop category constraints and concurrent approval.

### Files and folders (reuse actual equivalents)
- `backend/app/db/models/ownership.py`, `venue_submissions.py` — proposed claims/submissions; extend existing ownership model if present.
- `backend/app/db/models/venues.py`, `backend/migrations/versions/` — additive category/facility changes only after review.
- `backend/app/schemas/owners.py`, `venue_submissions.py` — request/status DTOs.
- `backend/app/services/owner_service.py`, `venue_submission_service.py`, `evidence_service.py` — owner operations and evidence policy.
- `backend/app/integrations/storage.py` — private object storage adapter (shared with Stage 10).
- `backend/app/api/routes/owners.py`, `admin.py` — owner endpoints and review routes; reuse Stage 2 permissions.
- `backend/tests/api/test_owners.py`, `test_owner_authorization.py`, `backend/tests/integration/test_owner_workflow.py`.

### Completion gate
Owner can submit a shop or claim an OSM venue; approval required; unauthorized access blocked; verified cleaner-air status remains independent.

### Learning topics
Workflow state machines, object authorization, signed URLs, file security, concurrency, audit trails.
