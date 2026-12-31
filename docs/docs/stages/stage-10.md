# Stage 10 — Community reviews and verification

**Status / evidence:** Reconstructed from research themes.

**Objective:** Collect useful visit-based evidence and community reviews without treating untrusted claims as facts.

### Work and requirements
- 10.1 define review/evidence/visit-verification schemas and policy; allow authenticated user reviews linked to venue, validate rating and text, separate facility-specific claims from overall rating.
- 10.2 evaluate GPS evidence using reported accuracy and server distance checks, timestamp/freshness and replay controls; GPS is a signal not proof of presence. Minimize retained precise coordinates; no continuous tracking.
- 10.3 implement photo evidence storage and moderation; restrict media, strip EXIF unless essential and explicitly consented; photos do not prove indoor PM concentration or current access alone.
- 10.4 review uniqueness/edit policy, throttling, abuse reports, conflict of interest and coordinated activity signals; do not publish raw location or evidence documents. Preserve appeals/review audit trail.
- 10.5 verification workflow with independent review, evidence expiry/reverification and unknown/pending/verified/rejected transitions. Source and confidence displayed. Community signals feed Stage 11 trust, never automatically grant unsafe shelter guarantees.
- 10.6 tests for GPS accuracy, location mismatch, replay, owner self-review policy, duplicate reviews, upload abuse, moderation and privacy.

### Files and folders (reuse actual equivalents)
- `backend/app/db/models/reviews.py`, `verification.py` — proposed review and verification evidence entities.
- `backend/app/schemas/reviews.py`, `verification.py` — validated inputs/results.
- `backend/app/services/review_service.py`, `visit_verification_service.py`, `verification_service.py` — workflows.
- `backend/app/services/evidence_service.py`, `backend/app/integrations/storage.py` — reuse Stage 9 storage policy.
- `backend/app/api/routes/reviews.py`, `verification.py` — review and evidence routes.
- `backend/tests/unit/test_visit_verification.py`, `test_review_security.py`, `backend/tests/api/test_reviews.py`, `backend/tests/integration/test_verification.py`.

### Completion gate
Evidence can be submitted and reviewed; spoofing risk documented; privacy and rate limits tested; verified status cannot be directly user-written.

### Learning topics
GPS accuracy, geofencing, replay protection, moderation, evidence lifecycle, data minimization.
