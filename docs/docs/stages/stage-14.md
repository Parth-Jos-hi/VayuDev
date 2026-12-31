# Stage 14 — Production deployment and final testing

**Status / evidence:** Reconstructed; hosting choices not confirmed.

**Objective:** Release a reproducible, observable and secure application with documented operations.

### Work and requirements
- 14.1 audit complete roadmap, API/OpenAPI, migrations, dependency locks, licenses, secrets, environment separation and access controls; agree production launch criteria.
- 14.2 containerize backend and frontend if appropriate, managed PostgreSQL/PostGIS/Supabase, private storage, HTTPS, restricted CORS, request limits, connection pool and migration process. No destructive deployment scripts.
- 14.3 CI lint/type checks as adopted, unit/integration tests with disposable DB, frontend build/E2E, migration checks and security/dependency scan. Release only green builds; deploy staging first.
- 14.4 run scheduled ingestion and trust/forecast jobs only when enabled; single-run locking, bounded retries, monitoring, last-success/freshness alarms and provider request budgets. Liveness vs readiness; no external dependency hard-failure for optional features.
- 14.5 backup/restore drill, migration rollback/forward-fix strategy, key rotation, incident response, privacy/retention, logs redaction, performance profiling and load limits.
- 14.6 acceptance journeys: discover candidates, recommendations, route and air-quality degraded states, owner submits shop, moderation/verification, review and forecast if released. Document limitations, provenance, operating manual, user guide and demo.

### Files and folders (reuse actual equivalents)
- `backend/Dockerfile`, `frontend/Dockerfile` — proposed images if hosting requires them.
- `compose.yaml` — optional local integration environment; avoid duplicate DB setup.
- `.github/workflows/ci.yml`, `deploy.yml` — proposed CI and approved deploy workflow.
- `backend/app/api/routes/health.py` — readiness/liveness if not already implemented.
- `deploy/` — only target-specific manifests after hosting choice; `docs/deployment.md`, `docs/runbook.md` — operations.
- `backend/tests/e2e/` or existing E2E suite, `frontend/tests/` — final acceptance.

### Completion gate
Staging and release gates pass; restore/incident procedures tested; secrets secured; unsupported integrations explicitly disabled; user documentation complete.

### Learning topics
Containers, CI/CD, observability, migrations, backup/restore, release gates, incident response, load testing.
