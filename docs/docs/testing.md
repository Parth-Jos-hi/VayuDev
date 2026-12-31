# Testing and quality gates

## Strategy
Unit tests for pure policy, schemas, provider parsers and job control; integration tests against PostgreSQL/PostGIS with disposable DB or verified outer transaction fixture; API tests for status/auth/schema; E2E for browser/user journeys; live provider verification separate and explicitly authorized. No production writes, no real paid calls in routine tests. Existing fixture reportedly uses `Session(bind=connection, join_transaction_mode="create_savepoint")` inside an outer transaction, rollback at teardown; verify no active SQLAlchemy session transaction before calling ingestion service.

## Matrix
| Stage | Core checks |
|---|---|
| 0–2 | Health, migrations, JWT invalid/expired/signature/role, profile injection, permissions |
| 3 | CSV structure, validation, transforms, OSM identity, spatial storage, protected fields, atomic rollback, upsert, CLI, reconciliation |
| 4–5 | Public catalog/detail and authenticated nearby contracts, nulls, filters, pagination, response-field exclusion, spatial bounds/order, known points, index plan |
| 6 | Weight/threshold policy, missing data, eligibility, stable ties, explanation |
| 7 | Valid/invalid GeoJSON, timeout, 429/5xx, retry budget, no route, unavailable status |
| 8 | Provider parser/pagination, units/timestamps, quality flags, stale, breakpoint edges and coverage, dedup, checkpoints, rollback |
| 9 | Submission/claim approval, category constraints, ownership, protected fields, concurrent decision, private evidence |
| 10–11 | GPS/replay, review abuse, photo permissions, evidence expiry, trust policy, audit and appeal |
| 12 | Chronological split/leakage, baseline, metrics, model lineage, missing and stale predictions |
| 13–14 | Accessibility, responsive, role flows, degradation, staging migrations, restore, load, final acceptance |

## Commands (Windows; use actual files)
```powershell
cd D:\VayuDev\backend
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/api/ -v
python -m pytest tests/ -v
python -m alembic current
```
Verify DB target first. For stage-specific commands select exact existing test files. In prior logs, 48 venue DB tests and 85 tests overall passed at an earlier point. Later completion user-confirmed; do not report a new test count until actual output. No tests executed by this documentation package.

## Current Stage 4–7 targeted commands

From the backend directory with the virtualenv active. Integration tests require
an isolated PostgreSQL/PostGIS test database configured for rollback fixtures.
The catalog and agent API tests added in the current pass have not yet been run.

```powershell
cd D:\VayuDev\backend
python -m pytest tests\api\test_venue_catalog_api.py tests\integration\test_venues_db.py -v
python -m pytest tests\unit\test_geospatial_schemas.py tests\integration\test_geospatial.py tests\api\test_geospatial_api.py -v
python -m pytest tests\unit\test_aqi.py tests\unit\test_air_quality_aggregation.py tests\unit\test_spatial_estimation.py tests\unit\test_confidence.py tests\unit\test_venue_scoring.py tests\unit\test_recommendation_ranking.py tests\unit\test_recommendation_service.py tests\integration\test_scoring.py tests\api\test_scoring_api.py -v
python -m pytest tests\unit\test_valhalla_client.py tests\unit\test_routing_geometry.py tests\unit\test_route_ranking.py tests\unit\test_agent_registry.py tests\unit\test_agent_service.py tests\unit\test_http_client.py tests\api\test_routing_api.py tests\api\test_agent_api.py -v
python -m pytest tests\ -v
```

## Manual acceptance
Check API docs with valid/invalid inputs, independent spatial sample, live provider response redacted, AQ source time/units, owner approval and cross-user denial, UI labels and outages, backup restore. Reconciliation baseline expected 2539 rows, 0 missing/unexpected and field mismatches, no invalid/duplicate source rows; intentional later dataset updates require a new baseline. Log actual counts and exit codes, not expected output as actual.

## Definition of done
Code reviewed, unit/integration/API tests relevant to change pass, regression suite pass, migrations reviewed, no new secrets, manual/provider checks recorded or marked pending, docs updated, limitations known, user confirms substage. Track separate implementation and release gates.
