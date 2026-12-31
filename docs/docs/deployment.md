# Deployment plan

Hosting and CI provider are proposed, not confirmed. Start with modular app, managed PostgreSQL/PostGIS and private storage; no production deployment performed here.

## Environments
Local developer, test/disposable, staging, production. Separate credentials and DB/storage. Pin dependencies and runtime versions from validated builds. Configure HTTPS, allowed origins, proxy limits, connection pools, health checks and provider budgets. Public frontend only receives public settings. Scheduled jobs must have one active runner per scope, bounded timeout and locking.

## CI/CD sequence
1. Checkout and dependency install from actual lock/manifest; lint/type checks if adopted; scan secrets/dependencies.
2. Unit tests (no live provider keys), integration/API tests against disposable PostgreSQL with PostGIS, migration check.
3. Frontend build/component/E2E as selected; package artifact/image with commit identifier.
4. Staging deploy; backup or snapshot; review migration, apply once, smoke/readiness and degraded feature checks.
5. Human approval for production; deploy compatible application and migrations; verify metrics/health and monitor.
6. Roll back app if schema compatible; forward fix or restore via approved recovery procedure for irreversible changes. Never blindly downgrade or drop tables.

## Operational requirements
Liveness means process healthy; readiness means essential services usable; optional routing/AQ outages should not take entire catalog offline. Metrics: request rate/error/latency, DB pool/query time, job last success and lag, provider quota/errors, stale observations, evidence queue age, forecast validity. Structured logs with request/run IDs and safe error categories, no exact user GPS, keys, tokens or raw evidence. Alert thresholds tuned from staging measurements; no false SLA promises.

## Release checklist
Environment and secret isolation, CORS/HTTPS, least privilege, storage private, data/source attribution, privacy and terms review, migrations, backup/restore drill, test suite, accessibility, manual live checks, no unverified shelter wording. Conditional features explicitly disabled or degraded if gate fails. Record deploy commit, migration head, policy versions and rollback owner. See runbook.md.
