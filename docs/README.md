# VayuDev

Delhi-first clean-air venue discovery, evidence and air-quality context platform. VayuDev helps people compare candidate facilities and access conditions; it does not certify indoor air safety, guarantee access or replace medical/emergency services.

## Start here
- [MASTER_PROMPT.md](MASTER_PROMPT.md): standalone copy/paste development instructions for all stages 0–14.
- [Product requirements](docs/prd.md), [use cases](docs/use-cases.md), [architecture](docs/architecture.md), [repository layout](docs/repository-layout.md).
- [API contract](docs/api.md), [database design](docs/database.md), [UI design](docs/design.md), [security and privacy](docs/security.md).
- [Air quality](docs/research/air-quality.md), [routing](docs/research/routing.md), [scoring](docs/research/scoring.md), [verification and trust](docs/research/verification-trust.md), [forecasting](docs/research/forecasting.md), [research inventory](docs/research/inventory.md).
- [Testing](docs/testing.md), [deployment](docs/deployment.md), [runbook](docs/runbook.md), [requirements traceability](docs/requirements-traceability.md), [decision log](docs/decisions.md), [project status](docs/project-status.md), [roadmap](docs/roadmap.md), [configuration](docs/configuration.md).
- `docs/stages/`: individual self-contained stage work plans.

## Current checkpoint
Stages 0–3 completed by user confirmation, Stage 4 next. A separate earlier branch discussed Stage 7; routing reliability not resolved. This is a documentation package, not a repository snapshot or working application. Original complete roadmap and prior markdown files could not be retrieved in this chat. Paths and contracts for unimplemented work are proposed, not verified. Stage 0–14 is 15 numbered stages; ~30% overall is an earlier rough workload estimate.

## Existing development environment (verify before running)
Windows root `D:\VayuDev`, backend `D:\VayuDev\backend`, venv `D:\VayuDev\.venv`, reported Python 3.14.6. Backend FastAPI, SQLAlchemy, Alembic, Pydantic, PostgreSQL/Supabase, PostGIS, GeoAlchemy2, Pytest. Frontend and hosting not fixed by available evidence.

```powershell
cd D:\VayuDev
.\.venv\Scripts\Activate.ps1
cd backend
python --version
python -m pip check
python -m alembic current
python -m pytest tests/ -v
```
Before tests verify the DB target is disposable or isolated via the existing transaction fixture. Use actual dependency manifest for installation. The following baseline verification jobs are read-only in their proposed implementations; inspect actual files before running:
```powershell
python -m app.jobs.verify_venues
python -m app.jobs.reconcile_venues
```
`python -m app.jobs.discover_venues` writes to the configured database; do not repeat unnecessarily. Run the app using the existing entry point; `python -m uvicorn app.main:app --reload` is an example only if that object exists and Uvicorn is installed.

## Data and legal
OSM attribution and license compliance, provider-specific data usage terms, private evidence storage, secrets outside Git, no unverified shelter claims. Review actual license/terms before public release. No keys, code, raw datasets or model artifacts included in this ZIP.
