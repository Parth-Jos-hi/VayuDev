# VayuDev stages 0–7 testing and validation guide

This guide maps the implementation in `backend/` to checks and records the validation completed on 31 December 2026. It separates automated results from manual, policy and representative-data gates that remain open. Record sanitized evidence only; never include credentials or tokens.

## Final testing roadmap

Track progress against this fixed 17-check roadmap. Current completed checks: **13 / 17 (76%)**. T12–T15 remain blocked or pending for the reasons in the execution checklist.

| ID | Check |
|---|---|
| T0 | Environment setup and test collection |
| T1 | Stage 0 — Application foundation |
| T2 | Stage 1 — Database and migrations |
| T3 | Stage 2 — Authentication and authorization |
| T4 | Stage 3 — Venue ingestion |
| T5 | Stage 4 — Catalog and detail APIs |
| T6 | Stage 5 — Geospatial engine |
| T7 | Existing air-quality pipeline regression |
| T8 | Stage 6 — Scoring and recommendations |
| T9 | Stage 7 — Routing and exposure |
| T10 | Stage 7 — Agent system |
| T11 | Complete automated regression suite |
| T12 | Manual API testing |
| T13 | Database and spatial performance validation |
| T14 | External provider validation |
| T15 | Research-policy reconciliation |
| T16 | Final documentation and Stage 8 handoff |

## How to use this guide

Work one roadmap check at a time. T0 collection happens before any test execution. Then run targeted unit tests, integration tests against a dedicated disposable PostgreSQL/PostGIS database, API tests, and finally that stage's manual checks. Do not point the test environment at production or a database containing user data. `backend/tests/conftest.py` wraps DB tests in an outer transaction and rolls it back, but that fixture is not a substitute for a dedicated test database: schema creation, extensions, connection setup, or code outside the fixture can still have effects.

Run collection as T0 before any test execution to establish the current count. Do not use a historical count as the current count. Existing notes elsewhere mention old results; those describe earlier runs only and do not certify this checkout.

## Current test inventory

The suite is under `backend/tests/`. `unit/`, `integration/`, and `api/` are the actual directories. `tests/test_health.py` is a top-level API test. There is no current browser/E2E suite, separate security test directory, registered pytest marker taxonomy, or Stage 7 live-provider qualification suite.

**Unit modules:**

- Venue pipeline and scoring: `test_venue_transformer.py`, `test_venue_scoring.py`, `test_venue_schemas.py`, `test_venue_loader.py`, `test_venue_ingestion_service.py`, `test_venue_dataset.py`, `test_discover_venues.py`.
- Air-quality processing and policy: `test_air_quality_aggregation.py`, `test_air_quality_config.py`, `test_air_quality_normalizer.py`, `test_air_quality_repository.py`, `test_air_quality_schemas.py`, `test_air_quality_service.py`, `test_air_quality_validator.py`, `test_aqi.py`, `test_confidence.py`, `test_openaq.py`, `test_spatial_estimation.py`, `test_station_discovery.py`, `test_sync_air_quality_job.py`.
- Security, HTTP, and agent: `test_jwt.py`, `test_permissions.py`, `test_user_schemas.py`, `test_http_client.py`, `test_ingestion_logging.py`, `test_agent_registry.py`, `test_agent_service.py`.
- Geospatial, recommendations, and routing: `test_geospatial_schemas.py`, `test_recommendation_ranking.py`, `test_recommendation_service.py`, `test_route_exposure.py`, `test_route_ranking.py`, `test_routing_geometry.py`, `test_scoring_algorithms.py`, `test_valhalla_client.py`.

**Integration modules:** `test_air_quality_ingestion.py`, `test_air_quality_models.py`, `test_air_quality_repository_integration.py`, `test_geospatial.py`, `test_scoring.py`, `test_venue_ingestion.py`, `test_venue_pipeline.py`, `test_venues_db.py`.

**API modules:** `test_agent_api.py`, `test_air_quality.py`, `test_auth.py`, `test_geospatial_api.py`, `test_routing_api.py`, `test_scoring_api.py`, `test_venue_catalog_api.py`; plus `tests/test_health.py`.

The new route exposure tests cover the weighted aggregation and no-evidence branches. They are not evidence that any test passed until executed.

## Setup and safe target checks

Open PowerShell. Activate the project's existing virtual environment if present; do not create or replace environment configuration as part of a test run without reviewing the repository setup instructions first.

```powershell
Set-Location D:\VayuDev
if (Test-Path .\.venv\Scripts\Activate.ps1) { .\.venv\Scripts\Activate.ps1 }
Set-Location .\backend
python --version
python -c "import sys; print(sys.executable)"
python -m pip check
python -m pytest --version
```

### T0 — collect before executing any tests

Privately verify that the configured test database is isolated and not production before importing the suite. Then, still from `backend/`, collect the complete current test suite before running any individual test:

```powershell
python -m pytest tests/ --collect-only -q
```

Save the collection summary as the baseline count. This command collects tests but does not execute their test bodies. Repeat collection only if test files change; use the T0 count when reporting T11. Do not share environment dumps or connection strings as evidence.

Review `backend/.env.example` and the configuration code for required **variable names**. Do not display `.env`, print secret values, paste tokens into chat, or include credentials in a test log. The app's required configuration includes the database URL and Supabase JWT issuer/JWKS settings. Optional provider settings include OpenAQ and an OpenAI-compatible LLM key. Some import-time settings may prevent commands from starting until local test settings are configured.

Before DB-backed checks, confirm privately that the configured database is a disposable test database, is not production, and has PostGIS available. Do not use `alembic upgrade`, ingestion/import scripts, cleanup commands, or any write SQL as a diagnostic. This guide's SQL section is read-only.

## Stage-by-stage plan

### Stage 0 — project and service baseline

**Intent:** confirm the Python environment and app can load, and health is reachable.

Targeted tests: `tests/test_health.py`.

```powershell
python -m pytest tests\test_health.py -v
python -c "from app.main import app; print(app.title); print(len(app.routes))"
```

For manual startup, in the backend directory run `python -m uvicorn app.main:app --reload`; then inspect `/api/v1/health`, `/docs`, `/redoc`, and `/openapi.json` on the local server. Stop the server with Ctrl+C. App import may require local environment values; never put those values in the command text or output.

### Stage 1 — database and migrations

**Intent:** confirm the configured test database identity, PostGIS availability, and Alembic's current revision/head relationship before database-backed tests. These two Alembic commands are status checks; they do not apply migrations. `alembic current` connects to the configured database, so run it only after privately verifying the target is the disposable test database. `alembic heads` reads repository migration files and does not require a database connection.

From the backend directory:

```powershell
python -m alembic current
python -m alembic heads
```

Then use the read-only identity and PostGIS SQL in the database section below. Record whether the current revision matches the expected head. Do not run `alembic upgrade`, downgrade, revision, or migration repair commands as part of this validation pass.

### Stage 2 — authentication and authorization

**Intent:** validate JWT requirements, current-user identity, role checks, profile ownership, and protected endpoint behavior without using real user credentials in automated tests.

Targeted tests: `tests/unit/test_jwt.py`, `tests/unit/test_permissions.py`, `tests/unit/test_user_schemas.py`, `tests/api/test_auth.py`.

```powershell
python -m pytest tests\unit\test_jwt.py tests\unit\test_permissions.py tests\unit\test_user_schemas.py tests\api\test_auth.py -v
```

Check accepted/rejected signature, issuer, audience, expiry, required claims, role, and missing bearer token cases as covered by the tests. Manual protected endpoint checks should use a disposable Supabase test user and a short-lived token generated locally. Keep the token in a local environment variable or secret store and never place it in shell history, screenshots, issue text, or this report.

### Stage 3 — venue source ingestion and persistence

**Intent:** establish CSV parsing/normalization, validation, source identity, spatial persistence, upsert behavior, and transaction failure handling.

Unit targets: `test_venue_dataset.py`, `test_venue_transformer.py`, `test_venue_loader.py`, `test_venue_ingestion_service.py`, `test_discover_venues.py`, `test_ingestion_logging.py`.

Integration targets: `test_venue_ingestion.py`, `test_venue_pipeline.py`, `test_venues_db.py`.

```powershell
python -m pytest tests\unit\test_venue_dataset.py tests\unit\test_venue_transformer.py tests\unit\test_venue_loader.py tests\unit\test_venue_ingestion_service.py tests\unit\test_discover_venues.py tests\unit\test_ingestion_logging.py -v
python -m pytest tests\integration\test_venue_ingestion.py tests\integration\test_venue_pipeline.py tests\integration\test_venues_db.py -v
```

Inspect test coverage for malformed rows, missing coordinates, category/status normalization, source identity, duplicate handling, safe upsert, and rollback on failure. This is not authorization to run a production import or a live discovery/import script. If a manual import is eventually needed, run it only against a disposable database after reviewing its exact target and transaction behavior.

### Stage 4 — public venue catalog and detail

**Intent:** verify the public bounded catalog/detail contract, filters, pagination, UUID errors, and response-field privacy. Catalog and detail are public; nearby, score, and venue air-quality routes remain protected.

Targets: `tests/api/test_venue_catalog_api.py`, `tests/integration/test_venues_db.py`, and `tests/unit/test_venue_schemas.py`.

```powershell
python -m pytest tests\api\test_venue_catalog_api.py tests\unit\test_venue_schemas.py -v
python -m pytest tests\integration\test_venues_db.py -v
```

Manual public requests: `GET /api/v1/venues`; repeat with `q`, `category` (for example `community_centre`), `access_type`, `verification_status`, `limit`, and `offset`; request a real catalog UUID at `/api/v1/venues/{uuid}`; then check malformed UUID and well-formed unknown UUID. Check that page `items`, `total`, `has_more`, `limit`, and `offset` agree. Detail responses must not expose internal verification notes/source or private contact fields. A real UUID is data-dependent; get it from an authorized read-only test database query.

### Stage 5 — geospatial discovery, air-quality read APIs, and response shape

**Intent:** validate nearby ordering/radius/filter behavior and station/venue context reads. Confirm protected endpoints reject missing auth before checking their data responses.

Targets: `tests/unit/test_geospatial_schemas.py`, `tests/api/test_geospatial_api.py`, `tests/api/test_air_quality.py`, `tests/integration/test_geospatial.py`, `tests/integration/test_air_quality_models.py`, and `tests/integration/test_air_quality_repository_integration.py`.

```powershell
python -m pytest tests\unit\test_geospatial_schemas.py tests\api\test_geospatial_api.py tests\api\test_air_quality.py -v
python -m pytest tests\integration\test_geospatial.py tests\integration\test_air_quality_models.py tests\integration\test_air_quality_repository_integration.py -v
```

Manual protected endpoints include `GET /api/v1/venues/nearby`, `/api/v1/venues/{uuid}/air-quality`, and `/api/v1/air-quality/stations`, `/stations/nearby`, `/stations/{uuid}`, `/stations/{uuid}/aqi`, `/sensors`, `/latest`, `/measurements`, and `/status`. Verify units/timestamps, empty-result behavior, bounded pagination, stable ordering for ties, and no row outside the requested radius. This stage's read API checks do not imply that current air-quality observations are fresh or complete.

### T7 roadmap check — existing air-quality pipeline regression

This is a cross-stage regression checkpoint for the existing pipeline, separate from the Stage 5 read API checks and Stage 6 scoring checks. It covers provider parsing, normalization, validation, ingestion persistence, and job control using the current modules:

```powershell
python -m pytest tests\unit\test_openaq.py tests\unit\test_air_quality_normalizer.py tests\unit\test_air_quality_validator.py tests\unit\test_air_quality_config.py tests\unit\test_sync_air_quality_job.py -v
python -m pytest tests\integration\test_air_quality_ingestion.py tests\integration\test_air_quality_models.py tests\integration\test_air_quality_repository_integration.py -v
```

These automated tests should use fake/provider fixtures and the disposable DB. A live OpenAQ request is a separate provider qualification item (T14), not a prerequisite for this mocked regression command.

### Stage 6 — scoring, eligibility, AQI, and recommendation policy

**Intent:** check explicit missing/stale/coverage states, station eligibility and independence, confidence, stable ranking/ties, explainability, and AQI readiness boundaries. Scores are research-derived outdoor evidence proxies; they are not health/safety claims or an indoor measurement.

Unit targets: `test_aqi.py`, `test_air_quality_aggregation.py`, `test_spatial_estimation.py`, `test_confidence.py`, `test_scoring_algorithms.py`, `test_venue_scoring.py`, `test_recommendation_ranking.py`, `test_recommendation_service.py`, `test_station_discovery.py`.

Integration/API targets: `tests/integration/test_scoring.py`, `tests/api/test_scoring_api.py`.

```powershell
python -m pytest tests\unit\test_aqi.py tests\unit\test_air_quality_aggregation.py tests\unit\test_spatial_estimation.py tests\unit\test_confidence.py tests\unit\test_scoring_algorithms.py tests\unit\test_venue_scoring.py tests\unit\test_recommendation_ranking.py tests\unit\test_recommendation_service.py tests\unit\test_station_discovery.py -v
python -m pytest tests\integration\test_scoring.py tests\api\test_scoring_api.py -v
```

Manual checks: protected `GET /api/v1/venues/{uuid}/score`, `GET /api/v1/recommendations`, and `GET /api/v1/air-quality/stations/{uuid}/aqi`. Include no eligible station, stale data, insufficient coverage, single/colocated stations, conflicting observations, and no eligible venues. Review `docs/docs/research/scoring.md` and its D1–D7 source notes before interpreting a score. Those exploratory datasets do not establish prospective accuracy, calibration, indoor conditions, or official CPCB AQI eligibility.

### Stage 7 — route alternatives, exposure evidence, and agent boundary

**Intent:** verify route input validation, provider response/error handling, geometry, distance/time allocation, exposure evidence/coverage, ranking, and agent tool boundaries. Live provider behavior remains separate from deterministic tests. Stage 7 cannot validate pollution-change prevention or live monitoring; those depend on Stage 8 ingestion and have not been demonstrated here.

Unit targets: `test_valhalla_client.py`, `test_routing_geometry.py`, `test_route_exposure.py`, `test_route_ranking.py`, `test_http_client.py`, `test_agent_registry.py`, `test_agent_service.py`.

API targets: `tests/api/test_routing_api.py`, `tests/api/test_agent_api.py`.

```powershell
python -m pytest tests\unit\test_valhalla_client.py tests\unit\test_routing_geometry.py tests\unit\test_route_exposure.py tests\unit\test_route_ranking.py tests\unit\test_http_client.py tests\unit\test_agent_registry.py tests\unit\test_agent_service.py -v
python -m pytest tests\api\test_routing_api.py tests\api\test_agent_api.py -v
```

Manual protected route request: `POST /api/v1/routing/compare` with distinct valid origin/destination coordinates and `alternatives` from 0 through 5. Then check same-point/invalid coordinates and an unavailable provider path. Response assertions: pedestrian mode, route geometry endpoints, nonnegative distance/duration, route IDs/classes, exposure coverage in `[0,1]`, covered plus missing duration consistent with total sampled duration, explicit limitations, and insufficient evidence when coverage is absent. Do not claim a route is lower pollution unless the response has adequate evidence and the ranking policy supports that label.

Manual agent request: protected `POST /api/v1/agent/chat` with `{"message":"..."}`. Verify no-token rejection, bounded safe response, unavailable optional LLM behavior, and that returned tool names are in the registered allowlist. Do not give the agent secrets or request destructive operations.

Current coverage gap: unit tests now directly exercise exposure duration weighting, the no-station/no-proxy case, and invalid geometry/distance. Provider live reliability, long-distance dateline/polar route exposure, multi-provider outage behavior, and user-facing route usability remain outside demonstrated automated coverage. Do not mark them passed based only on mocked tests. Live pollution-aware route ranking against changing real observations is explicitly deferred until Stage 8 ingestion exists and is validated; track it as **T16 handoff / Stage 8 deferred**, not as a Stage 7 pass.

## API manual request examples

Start the local server only after environment configuration is privately reviewed. Public examples need no token:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/venues?limit=5&offset=0'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/venues?category=community_centre&limit=5'
```

For protected calls, obtain a disposable test-user token locally, store it in `$env:VAYUDEV_TEST_TOKEN` without echoing it, and use:

```powershell
$headers = @{ Authorization = "Bearer $env:VAYUDEV_TEST_TOKEN" }
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/air-quality/stations?limit=5' -Headers $headers
$body = @{ origin = @{ latitude = 28.6139; longitude = 77.2090 }; destination = @{ latitude = 28.6200; longitude = 77.2150 }; alternatives = 1 } | ConvertTo-Json -Depth 5
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/routing/compare' -Method Post -Headers $headers -ContentType 'application/json' -Body $body
```

When a call fails, record method/path, sanitized status and response detail, request shape with coordinates generalized if needed, app log correlation/time, and environment/provider availability. Never record the Authorization header or full token.

## Read-only database validation

Run these from a read-only SQL client connected to the dedicated test database. First verify the connection target privately. Do not copy connection strings or secrets into the report. Queries below inspect metadata and data; they do not mutate it.

```sql
-- Database and PostGIS identity
SELECT current_database() AS database_name, current_user AS database_user;
SELECT extname, extversion
FROM pg_extension
WHERE extname = 'postgis';

-- Expected application tables and columns
SELECT table_name, column_name, data_type, udt_name, is_nullable
FROM information_schema.columns
WHERE table_schema = current_schema()
  AND table_name IN (
    'venues', 'air_quality_stations', 'air_quality_sensors',
    'air_quality_measurements', 'air_quality_ingestion_runs', 'users'
  )
ORDER BY table_name, ordinal_position;

-- Geography metadata and a small spatial sanity sample
SELECT f_table_name, f_geography_column, type, srid
FROM geography_columns
WHERE f_table_schema = current_schema()
ORDER BY f_table_name, f_geography_column;
SELECT id, ST_SRID(location::geometry) AS srid,
       GeometryType(location::geometry) AS geometry_type,
       ST_IsValid(location::geometry) AS is_valid
FROM venues
WHERE location IS NOT NULL
LIMIT 10;

-- Indexes and declared constraints
SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE schemaname = current_schema()
  AND tablename IN ('venues', 'air_quality_stations', 'air_quality_sensors', 'air_quality_measurements')
ORDER BY tablename, indexname;
SELECT conrelid::regclass AS table_name, conname, contype,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace = current_schema()::regnamespace
ORDER BY conrelid::regclass::text, conname;

-- Basic data shape only; no personal fields
SELECT count(*) AS venue_rows,
       count(*) FILTER (WHERE location IS NULL) AS missing_location_rows,
       count(*) FILTER (WHERE source = 'osm') AS osm_rows
FROM venues;
SELECT source, count(*) AS station_rows
FROM air_quality_stations
GROUP BY source
ORDER BY source;
```

Use the `ST_DWithin(geography, geography, distance_meters)` behavior documented by PostGIS when reviewing spatial filters. If the plan needs review, inspect a read-only SELECT with `EXPLAIN (ANALYZE, BUFFERS)` only on the disposable test database; `ANALYZE` in this form executes the SELECT and may take time. Check that a spatial GiST index is actually present and used for representative data, rather than assuming an index from schema declarations. Do not export row-level contact, user, or token data.

Representative plan queries matching the repository's venue and station spatial filter shape (coordinates are longitude, latitude in `ST_MakePoint`; the distance argument is meters for geography):

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT v.id,
       ST_Distance(v.location, q.point) AS distance_m
FROM venues AS v
CROSS JOIN (
    SELECT ST_SetSRID(ST_MakePoint(77.2090, 28.6139), 4326)::geography AS point
) AS q
WHERE ST_DWithin(v.location, q.point, 5000)
ORDER BY distance_m, v.id
LIMIT 20;

EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id,
       ST_Distance(s.location, q.point) AS distance_m
FROM air_quality_stations AS s
CROSS JOIN (
    SELECT ST_SetSRID(ST_MakePoint(77.2090, 28.6139), 4326)::geography AS point
) AS q
WHERE ST_DWithin(s.location, q.point, 10000)
ORDER BY distance_m, s.id
LIMIT 20;
```

Record actual rows, buffers, elapsed time, and whether the plan used the expected spatial index. Tiny fixtures can legitimately choose a sequential scan; for performance acceptance, use a representative non-production-sized test dataset and compare the plan with the index inventory above. Do not add/update indexes as part of this read-only check.

## Provider credentials and manual live checks

First classify each dependency as not configured, configured but not tested, mocked-only, or manually tested. A configured key does not prove availability or correctness.

| Provider / service | Current implementation and credential expectation | Safe validation |
|---|---|---|
| Supabase Auth | JWT verification uses configured issuer and public JWKS URL. Backend request validation does not require exposing a service-role key. | Use a disposable test user and short-lived JWT. Verify issuer, audience, role and expiry locally. [Supabase JWT docs](https://supabase.com/docs/guides/auth/jwts). |
| PostgreSQL / PostGIS | `DATABASE_URL` is required. Tests need a dedicated isolated DB and PostGIS. | Verify database identity and extension using the read-only SQL above. [Supabase database connections](https://supabase.com/docs/guides/database/connecting-to-postgres). |
| OpenAQ | Client expects `OPENAQ_API_KEY`; requests are mocked in ordinary tests. | Only perform a separately authorized, low-volume manual request. Keep key out of output. [OpenAQ quick start](https://docs.openaq.org/using-the-api/quick-start). |
| Valhalla | Routing client uses the configured Valhalla base URL; the documented public demo is keyless and subject to fair use. | Mock tests validate parsing/errors. A live smoke check is optional and must be low-volume; don't treat it as SLA evidence. [Valhalla docs](https://valhalla.github.io/valhalla/). |
| LLM provider | Optional OpenAI-compatible provider settings include `LLM_API_KEY`, base URL and model. | Keep tests mocked. If a live call is separately approved, use a minimal non-sensitive prompt and account for billing. [OpenAI API keys](https://developers.openai.com/api/docs/guides/api-keys). |
| data.gov.in / CPCB | Research notes identify an API key for the selected portal resource; a Stage 8 client/credential flow is not implemented in this Stage 0–7 backend. | Do not claim live ingestion. Confirm resource-specific official docs and key permissions when Stage 8 is implemented. [data.gov.in API key help](https://data.gov.in/help). |
| Open-Meteo | No complete current integration/key setting is present in this backend. | No Stage 0–7 runtime check. Check current terms before any future product use. [Open-Meteo about](https://open-meteo.com/en/about). |
| OpenStreetMap | Current venue import is static/local dataset work; no complete live OSM integration is present. | Review attribution/licensing for distributed data; do not run an unreviewed live bulk query. [OSM copyright and license](https://www.openstreetmap.org/copyright). |

Current docs do not establish that any provider secret is correctly provisioned in the developer's environment. Do not paste secret values into this checklist. Report only names/status, and redact account identifiers if they identify a person or organization.

Provider policy references reviewed 2026-12-31: OpenAQ documents 60 requests/minute and 2,000/hour for general free use, with key-scoped limits and rate headers; repeated over-limit use can lead to temporary or permanent restriction. See [OpenAQ rate limits](https://docs.openaq.org/using-the-api/rate-limits) and [OpenAQ terms](https://docs.openaq.org/about/terms). Valhalla describes its public FOSSGIS demo as fair-use/rate-limited and asks applications published to end users to notify maintainers and include an identifying `X-Client-Id`; see [Valhalla demo server guidance](https://github.com/valhalla/valhalla#demo-server). These are provider policy references, not measured quotas for this app.

**Smoke testing and qualification are separate.** A single optional Valhalla smoke request is a connectivity check only. T14 is the required provider qualification gate before accepting a provider-dependent release: record provider identity/base URL, terms and rate limits, sanitized request/response evidence, timeout/retry/error behavior, and whether the result meets the application contract. OpenAQ live qualification likewise requires its key and an explicitly authorized low-volume request. If external live access is unavailable, mark T14 **BLOCKED** with the reason; mocked automated tests do not satisfy this gate. T14 qualification does not validate live pollution-aware ranking: that remains deferred to Stage 8 ingestion and T16 handoff.

## Common failure diagnosis

- **App import/config error:** compare missing variable *names* against `backend/.env.example` and settings validation; check the active interpreter. Keep values private.
- **DB connection or PostGIS error:** verify target database privately, then run the read-only identity and extension queries. Confirm the local test database exists and the test role can create its fixture schemas. Do not switch to production to make a test pass.
- **Unexpected API 401/403:** check whether the endpoint is public or protected in the route table above, then inspect sanitized token claims locally. Do not share a token.
- **Unexpected 422:** compare JSON field names/types and query bounds with the Pydantic schema and OpenAPI document. FastAPI validation commonly returns 422; older research output showing 400 is historical.
- **Provider 502/timeout:** distinguish deterministic mocked tests from live provider behavior; record sanitized provider status, timeout and time. Avoid retries that could create load or charges.
- **Empty or stale AQ result:** distinguish absent rows from rejected, stale, incomplete, or ineligible evidence. No result is not a zero concentration.
- **Spatial result mismatch:** verify coordinate order (API coordinates use latitude/longitude; GeoJSON geometry uses longitude/latitude), SRID 4326, radius units, and fixture coverage. Check plan/index on test data.
- **Flaky integration result:** inspect fixture isolation and transaction state. Do not rerun ingestion or write SQL in an attempt to repair a shared DB.

## Execution checklist and result record

The fixed roadmap has exactly 17 completion checks. Use `PASS`, `FAIL`, `BLOCKED`, or `NOT RUN` only when the evidence supports that status. Preserve command output locally but redact connection details and tokens.

**Execution record, 2026-12-31:** T0 collected 864 tests. Unit tests passed 696/696, API and health tests passed 76/76, integration tests passed 92/92, and the full suite passed 864/864 in 245.48 seconds. The dedicated Supabase test project was confirmed distinct from the earlier project and initially empty. PostGIS 3.3.7 was enabled and migrations reached head `613f09a21d45`. The existing venue discovery/import job loaded 2,539 rows from `data/processed/vayudev_master_facilities.csv`; reconciliation found 2,539 expected/stored, zero rejected, missing, unexpected, or mismatched rows, and zero duplicate OSM identities. The source CSV was not modified.

A local API smoke pass returned health 200; public catalog 200 with 2,539 total rows; category, access, verification, and combined filters 200; malformed UUID 422; unknown UUID 404; detail 200 without internal/private fields; and search 200. Nearby, station/AQ, score, recommendations, routing, agent, current-user, and admin requests without a token returned 401. No valid disposable-user token was available, so authenticated manual success flows were not run.

Read-only query plans used the venue GiST index on representative data. The 5 km venue query returned 255 rows in 1.522 ms (225 shared buffers); category-filtered 5 km query returned 113 rows in 0.938 ms. A 1 km query returned 4 rows in 0.169 ms. A 500 m query returned no rows and took 142.547 ms on its cold run. Catalog, name-search, and nearby endpoint/repository timings were measured over the remote session pooler; latency includes network/database overhead and is not a production SLA. Top-20 spatial order matched an independent haversine check, with at most 5.646 m distance-method difference. GiST indexes exist for both venues and stations, but the station table is empty, so representative station performance remains unverified. Recommendation evaluation returned `insufficient_evidence` because no AQ observations/stations were ingested; all 255 candidates were unscored.

One low-volume live request each succeeded for OpenAQ (one page, 100 locations), Valhalla (one route), and the configured LLM provider (one minimal request). These prove connectivity only. Broader reliability, terms and operational qualification are not complete. Valhalla's public demo has fair-use expectations; its project documentation asks deployed end-user applications to identify themselves with `X-Client-Id` and notify maintainers. The current client does not add that header, so do not send production traffic to the demo endpoint.

| ID | Validation | Status | Date / exit code / actual evidence |
|---|---|---|---|
| T0 | Environment setup and full suite test collection | PASS | 2026-12-31; Python 3.14.6; pip check clean; pytest 9.2.0; 864 collected |
| T1 | Stage 0 application foundation | PASS | Health API smoke 200; health test included in passing API suite |
| T2 | Stage 1 database and migration status | PASS | Isolated test project; PostGIS 3.3.7; current/head `613f09a21d45` |
| T3 | Stage 2 authentication and authorization | PASS | JWT/permission/API regression passed; valid-user manual flow tracked separately in T12 |
| T4 | Stage 3 venue ingestion | PASS | Full suite passed; 2,539-row import reconciled with zero differences |
| T5 | Stage 4 catalog and detail APIs | PASS | Automated regressions and public smoke passed; filters, pagination, 422/404 and field omission checked |
| T6 | Stage 5 geospatial engine | PASS | Automated regressions passed; populated venue GiST plans and distance ordering checked |
| T7 | Air-quality provider parsing, normalization, validation and ingestion regression | PASS | OpenAQ, normalization, validator and ingestion unit/integration regressions passed |
| T8 | Stage 6 scoring and recommendations | PASS | Scoring/AQI/recommendation unit, integration and API regressions passed; empty AQ data correctly gave insufficient evidence |
| T9 | Stage 7 routing and exposure | PASS | Routing/exposure unit and API regressions passed; one Valhalla smoke route succeeded |
| T10 | Stage 7 agent system | PASS | Agent unit/API regressions passed; one minimal LLM provider request succeeded |
| T11 | Complete automated regression suite | PASS | `python -m pytest tests/ -q`: 864 passed in 245.48 seconds |
| T12 | Manual API testing | BLOCKED | Public and no-token checks done; authenticated success checks require a local disposable-user token |
| T13 | Database and spatial performance validation | BLOCKED | Venue plans and timings completed; station table has no rows, preventing representative AQ spatial validation |
| T14 | External provider qualification | BLOCKED | One smoke each succeeded; terms/rate/reliability qualification remains, and public Valhalla demo is not production-qualified |
| T15 | Research-policy reconciliation | BLOCKED | Research caveats recorded; scoring-weight approval/version record and official AQI eligibility remain unresolved |
| T16 | Final documentation and Stage 8 handoff, including deferred live pollution-aware route ranking | PASS | This record updated; live pollution-aware route ranking is explicitly deferred until Stage 8 ingestion |

Live pollution-aware route ranking against changing real observations is explicitly **deferred until Stage 8**. It is not a Stage 7 pass; validate it only after Stage 8 supplies qualified, fresh, spatially relevant data.

## Full suite and report commands

Run only after the targeted stage checks and only with the disposable DB configuration active:

```powershell
# Execute all repository tests
python -m pytest tests\ -v
```

The 31 December 2026 baseline recorded 864 collected and 864 passed, with no failures or skips. The Stage 8 checkpoint run after future-dated observation rejection collected 865 and passed all 865 in 272.30 seconds, with no failures or skips. On 1 January 2027, the replay was rerun and the complete backend suite collected 869 tests and passed all 869 in 265.57 seconds, with no failures or skips. For future runs, record counts from actual pytest output; do not substitute historical counts. `alembic current` and `alembic heads` are migration-status checks. Migration application is only appropriate for a verified disposable test database.
