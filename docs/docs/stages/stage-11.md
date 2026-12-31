# Stage 11 — Trust and administration system

**Status / evidence:** Reconstructed from research themes.

**Objective:** Protect platform integrity with auditable, proportionate trust and moderation decisions.

### Work and requirements
- 11.1 recover community trust/coordination research; establish transparent trust factors, versioned policy, minimum evidence and uncertainty. Do not make synthetic results production-calibrated thresholds without validation.
- 11.2 detect repeated/coordinated reviews and evidence anomalies, time patterns and conflicts; flag for review, not automatic irreversible accusations. Limit privacy impact; no hidden sensitive attribute scoring.
- 11.3 aggregate verification and freshness signals for venue confidence; separate reputation from access/air quality. Recompute bounded batches, explain signals and policy version.
- 11.4 admin moderation queues, role boundaries, approve/reject/revoke with reasons, audit log, appeal/correction path and concurrency protection. No public raw evidence or reviewer PII.
- 11.5 expiry/reverification job, reporting workflow, metrics and admin API; integrate trust with recommendations conservatively. Test malicious/benign scenarios, false positives, role restrictions, audit and retries.

### Files and folders (reuse actual equivalents)
- `backend/app/db/models/moderation.py`, `trust.py` — proposed case/audit and score records; reuse existing audit table if available.
- `backend/app/schemas/moderation.py`, `trust.py` — decision and public trust contracts.
- `backend/app/services/trust_service.py`, `moderation_service.py`, `abuse_detection.py` — policy and review workflows.
- `backend/app/jobs/recompute_trust.py`, `expire_evidence.py` — optional separate jobs if actual scheduling needs justify them.
- `backend/app/api/routes/admin.py` — extend existing admin routes.
- `backend/tests/unit/test_trust.py`, `test_abuse_detection.py`, `backend/tests/api/test_admin.py`, `backend/tests/integration/test_moderation.py`.

### Completion gate
Auditability and human review; least privilege; reproducible trust policy; false-positive evaluation; evidence expiration and protected fields tested.

### Learning topics
Reputation systems, anomaly detection, calibration, moderation queues, auditability, idempotent jobs.
