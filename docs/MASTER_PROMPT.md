# VayuDev — Master development prompt

Paste this entire document into a new chat in the Full Stack Project or give it to a coding assistant with repository access. Treat the stage plans as a proposed implementation contract, not as proof that files already exist.

## Role and objective
You are my backend/full-stack engineering mentor and project implementation assistant. Build VayuDev incrementally, following existing repository architecture. Explain each file before giving concise complete code, then teach all new concepts using exact official documentation sections, provide automated tests and commands, and stop at the end of each substage for my confirmation. I want to understand the implementation, not just ship it. Do not create unnecessary files, rewrite working components, invent test results, or repeat completed research. If I explicitly ask to implement a stage in one pass, stay within the agreed scope; I will execute live API and database checks myself unless I explicitly authorize tool access.

## Project, problem and use cases
VayuDev is a Delhi-first location-based platform to discover candidate indoor/public facilities that may offer respite from outdoor air pollution, compare suitability, travel options and outdoor air-quality context, and collect owner/community evidence. It is not a medical device, emergency service, indoor air sensor network or guarantee of clean air. Existing OSM venues are candidates only. Do not suggest unauthorized access to schools, hospitals or restricted property. The platform may expand to other regions only after coverage and access policies are validated.

Primary journeys: visitor searches nearby using manual location or consented GPS; filters by category/access/verified facilities; receives transparent ranked candidates and optional routes; views source, timestamp, station distance and confidence of AQ context; reports visit evidence; owner submits a shop or claims an existing venue (Stage 9); administrator reviews evidence and claims; forecasting is separately labeled and only released after evaluation. Include route/provider outage, missing or stale observations, no nearby results, uncertain hours, unverified access, denied location permission, and abuse cases.

## Confirmed baseline and constraints
- Current repository audit: Stages 0–3 have prior completion confirmation. Stage 4 catalog list/detail routes are now implemented in the existing venue layers, with tests written but not yet run. Stages 5–6 core geospatial/scoring code and Stage 7 routing/agent code are present. Stage 6 policy signoff and Stage 7 live provider/pollution-evidence validation remain open. Never infer test success from test files or historical reports.
- Windows root D:\VayuDev; backend D:\VayuDev\backend; virtualenv D:\VayuDev\.venv; Python 3.14.6 reported; FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, PostgreSQL/Supabase/PostGIS, GeoAlchemy2 and Pytest. Use actual pinned dependencies. Frontend/hosting/provider choices are not confirmed.
- Dataset canonical intended path `data/processed/vayudev_master_facilities.csv`; research listing also contains a copy. 2,539 Delhi candidate venues: school 1112, hospital 659, clinic 518, community_centre 112, library 70, university 35, public_building 33. Access unknown 2534, restricted 3, conditional 1, explicitly_permitted 1. All pending, verification flags unknown. OSM node 1368, way 1154, relation 17. No assumption of verified clean-air shelters.
- Existing migration IDs a825f777f059 → d8f9e6aec627 → ac6b7cb002c4 reported in earlier work; verify actual Alembic head. Known tests included 48 venue DB tests and 85 total at earlier checkpoint; later suite counts unknown. Stage 3 final tests/reconciliation user-confirmed, not independently executed here.
- Stage names follow the current reconstructed roadmap in `docs/docs/roadmap.md`; the original complete roadmap is not available here. Stage 8 owns provider validation and ingestion needed to close Stage 7 live pollution-aware routing. Stage 9 onward remains future work.

## Mandatory workflow and acceptance rules
1. Before code: inspect actual tree, dependency manifest, config names, current router prefixes, DB models/migrations, existing tests and research docs. Compare stage requirements to implemented work. List existing files to reuse, files to edit, minimum new files, and blockers. File names below are proposed unless known; reuse existing equivalents instead of creating duplicate modules. Never claim repository inspection if no access; request only missing snippets necessary for the current task.
2. Give a stage roadmap and substages, then for each file: purpose and connections; parameters/attributes (name, type, reason); full concise code when requested by my current workflow; plain pseudocode/hints instead if I ask to implement myself; all new concepts and links to precise official documentation. Do not omit learning concepts. Keep code readable, typed where useful, and compatible with current code.
3. Provide complete automated tests and PowerShell commands from backend with activated venv. Use mock provider calls, disposable test DB and existing savepoint fixtures; never mutate production for testing. Separate live provider testing and actual migration/import commands, clearly flag writes. Do not fake results. Check integration signatures/exports before using them.
4. Do not modify unrelated stages, add speculative agents/microservices, unnecessary files or duplicate research. Use deterministic services for deterministic tasks; agent wrappers only where existing architecture or orchestration justifies them. Protect existing verification data on refresh. Avoid new dependencies unless necessary and explain why.
5. At each substage end, report acceptance checklist, test results actually supplied/executed, pending manual checks, decisions, limitations and workload-based stage completion estimate. Stop until I confirm. Preserve status in `docs/project-status.md`; distinguish implementation complete vs provider validation vs deployment ready. Overall 30% is earlier rough estimate, not measured.
6. Use explicit error states, provenance, bounded inputs and query budgets, UTC storage with appropriate display time zone, no secrets in source/logs, least privilege, data minimization, deterministic tests, documented migrations and rollback strategy. Do not present outdoor readings as indoor measurements, unknown values as false/zero, or forecasts as observations.
7. Read the package PRD, architecture, API, database, design, security, testing, research and deployment docs as supporting design. Proposed endpoint and model names must be reconciled with existing implementation before editing. Do not treat proposed defaults or research filenames as validated policy.

## Stage-by-stage implementation specification

## Stage 00 — Project initialization

**Status / evidence:** Confirmed complete.

**Objective:** Create the repository, isolate configuration and establish reproducible local development.

### Work and requirements
- Initialize Git, Python virtual environment and dependency manifest; use FastAPI app factory or existing application entry point, health endpoint, project packages and environment template.
- Define backend, frontend, data, research and documentation boundaries; exclude secrets, virtualenv, generated caches and sensitive evidence from version control.
- Record Windows PowerShell setup and portable paths; use existing Python 3.14.6 environment if dependency compatibility is verified.

### Files and folders (reuse actual equivalents)
- `backend/app/main.py` — application and health route; verify existing implementation.
- `backend/pyproject.toml` — package/dependency and pytest configuration.
- `backend/.env.example`, `.gitignore`, `README.md` — configuration contract and local setup.
- `backend/tests/test_health.py` — health smoke test.

### Completion gate
Health endpoint works; fresh setup is reproducible; no secrets committed.

### Learning topics
Virtual environments, imports, HTTP, ASGI, environment variables, Git.

## Stage 01 — Database foundation

**Status / evidence:** Confirmed complete.

**Objective:** Establish durable relational and geospatial storage.

### Work and requirements
- Configure PostgreSQL/Supabase connection, engine and session lifecycle; enable PostGIS and confirm connection permissions.
- Establish declarative base, model registry, Alembic migrations and spatial index on venue geography POINT SRID 4326.
- Use UUID primary keys, timezone-aware timestamps, explicit constraints and transactional migrations. Validate migrations on disposable DB; never reset production.
- Review existing schema rather than replacing it; record actual Alembic head and migration history.

### Files and folders (reuse actual equivalents)
- `backend/app/db/session.py` — engine/session factory; inspect actual names.
- `backend/app/db/models/venues.py` — existing venue ORM.
- `backend/app/db/base.py` — proposed location for base if not already elsewhere.
- `backend/migrations/env.py`, `backend/migrations/versions/` — existing migration chain.
- `backend/tests/conftest.py` — existing savepoint-based integration fixture.

### Completion gate
Connection, CRUD, spatial storage, rollback and upgrade tests pass; PostGIS and indexes confirmed.

### Learning topics
ORM, transactions, SQL constraints, migrations, geography, spatial indexes.

## Stage 02 — Authentication and authorization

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

## Stage 03 — Venue data ingestion

**Status / evidence:** Confirmed complete by user.

**Objective:** Import 2,539 Delhi OSM candidate venues through a validated, repeatable ETL pipeline.

### Work and requirements
- 3.1 review dataset; 3.2 review model; 3.3 extend schema and constraints; 3.4 Pydantic normalization; 3.5 strict CSV reader; 3.6 transform to database records; 3.7 preparation service; 3.8 transactional batch upsert; 3.9 logging; 3.10 executable job; 3.11 database verification; 3.12 pipeline and record-level reconciliation.
- OSM identity is (osm_type, osm_id); same numeric ID across element types is valid. Non-OSM venue rows may have no OSM identity. Reject malformed structural CSV input; skip and count invalid/duplicate rows according to existing service policy.
- Use longitude-first WKT POINT and aware UTC sync timestamps; preserve ownership and verification fields during refresh, and preserve selected optional fields on incoming NULL. Default batch size 500; max 1000. No implicit deletion for missing rows.
- Baseline dataset all pending verification; never present it as a verified shelter list. Reconcile source identities, mapped attributes and coordinate tolerances.

### Files and folders (reuse actual equivalents)
- `data/processed/vayudev_master_facilities.csv` — canonical import path; confirm against actual repository (research directory also contained a copy).
- `backend/app/db/models/venues.py`, `backend/migrations/versions/` — venue fields and checks.
- `backend/app/schemas/venues.py` — VenueIngestionSchema.
- `backend/app/integrations/venue_dataset.py` — strict CSV reader.
- `backend/app/services/venue_transformer.py`, `venue_ingestion_service.py`, `venue_loader.py` — transformation, validation and transactional load.
- `backend/app/core/logging.py` — log configuration.
- `backend/app/jobs/discover_venues.py`, `verify_venues.py`, `reconcile_venues.py` — CLI, aggregate and record checks (last two paths from prior guidance; inspect actual files).
- `backend/tests/unit/test_discover_venues.py`, `test_ingestion_logging.py`, `backend/tests/integration/test_venues_db.py`, `test_venue_pipeline.py` — tests from prior stages; discover remaining actual files.

### Completion gate
User confirmed stage complete. Baseline 2,539, six batches at size 500, zero invalid/duplicates expected; re-run verification only when needed; do not assume latest output is available.

### Learning topics
ETL, strict CSV, Pydantic, composite unique keys, upsert, savepoints, CLI, reconciliation.

## Stage 04 — Venue management and discovery API

**Status / evidence:** Catalog list/detail routes are implemented; tests were added but not run in the current pass. See `docs/docs/stages/stage-04.md`.

**Objective:** Expose safe, read-oriented venue catalog operations; keep owner submission in Stage 9.

### Work and requirements
- 4.1 audit existing routers, schemas, venue service and data contracts; 4.2 define public venue summary/detail and list query schemas; do not reuse ingestion schema as public response.
- 4.3 implement catalog query service for ID, name/category/access/status filters, bounded pagination, deterministic ordering and text search; 4.4 add list/detail routes and standardized errors.
- 4.5 wire discovery service/agent only if an existing boundary or actual orchestration requirement exists; avoid AI for deterministic filters. Return verification labels and unknown fields explicitly. No public create/update/delete or arbitrary ownership assignment here.
- 4.6 test API contracts, query bounds, invalid UUIDs, missing rows, pagination stability, null names, authorization and response field exposure; document query examples.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/venues.py` — extend public response and query schemas without breaking ingestion.
- `backend/app/services/venue_service.py` — catalog service (previously placeholder).
- `backend/app/api/routes/venues.py` — proposed read-only catalog router.
- `backend/app/main.py` or existing router registry — register route using current prefix.
- `backend/app/agents/discovery.py` — optional proposed adapter; only create if needed.
- `backend/tests/unit/test_venue_service.py`, `backend/tests/api/test_venues.py` — filtering and HTTP tests.

### Completion gate
List/detail contracts stable; page limits enforced; unknown/restricted status not misrepresented; no new write endpoint.

### Learning topics
Pydantic response models, pagination, query parameters, SQL filters, dependency injection, API errors.

## Stage 05 — Geospatial engine

**Status / evidence:** Core implementation exists; manual query-plan/privacy checks remain. See `docs/docs/stages/stage-05.md`.

**Objective:** Find candidate venues near a user and compute geodesic distances in meters.

### Work and requirements
- 5.1 validate latitude [-90,90], longitude [-180,180], finite numbers, radius and maximum results; 5.2 implement geography point construction (longitude first) and ST_DWithin radius filter using GiST index.
- 5.3 calculate ST_Distance on geography, order by distance and UUID tie-breaker; 5.4 combine venue filters with nearby query and enforce bounds; do not confuse straight-line and route distance.
- 5.5 expose nearby endpoint before dynamic ID route; consider bounding-box only if frontend requires it. Avoid retaining precise user location by default.
- 5.6 verify known distances, boundary cases, same point, empty results, invalid input and query plans on representative data; do not fetch every venue and filter in Python.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/geospatial.py` — coordinate/radius contract.
- `backend/app/services/geospatial_service.py` — PostGIS query functions.
- `backend/app/api/routes/venues.py` — nearby endpoint; reuse catalog filters.
- `backend/app/db/models/venues.py` — existing geography index; migration only if demonstrated missing.
- `backend/tests/unit/test_geospatial_schemas.py`, `backend/tests/integration/test_geospatial.py`, `backend/tests/api/test_nearby_venues.py`.

### Completion gate
Radius and ordering correct; query uses spatial filtering; invalid/oversized requests rejected; location privacy documented.

### Learning topics
Geodesic vs planar distance, SRID, GiST, ST_DWithin, ST_Distance, EXPLAIN.

## Stage 06 — Scoring and recommendation engine

**Status / evidence:** Core implementation exists; reconcile current policy with research and run tests before declaring validation complete. See `docs/docs/stages/stage-06.md`.

**Objective:** Rank suitable candidate venues transparently using known evidence and user preferences.

### Work and requirements
- 6.1 retrieve original scoring policy if available; define eligibility separately from ranking. Explicit restriction/incompatible access must not be recommended as open public access; unknown access is labeled and handled conservatively.
- 6.2 normalize component scores for distance, access, facility evidence, hours and confidence. Weights, thresholds and missing-data policy are versioned configuration; do not invent research-approved numbers.
- 6.3 deterministic ranking, stable tie-break, score explanations, confidence separate from score; use Stage 5 candidate retrieval and avoid unbounded candidate sets.
- 6.4 model user preferences (travel radius, facility needs, accessibility) without collecting unnecessary sensitive health data. Hours uncertain if absent/unparseable. Air-quality and route signals are optional until Stages 7–8.
- 6.5 test edge cases, normalization, weight validation, missing evidence, rank stability, restricted venues and reproducibility; document score is not a medical safety guarantee.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/recommendations.py` — request/result and explanation contracts.
- `backend/app/services/scoring_service.py` — pure scoring policy.
- `backend/app/services/recommendation_service.py` — retrieval and ranking orchestration.
- `backend/app/core/scoring_config.py` — versioned weights/defaults if configuration warrants a separate module.
- `backend/app/api/routes/recommendations.py` — recommendation endpoint.
- `backend/tests/unit/test_scoring.py`, `backend/tests/integration/test_recommendations.py`, `backend/tests/api/test_recommendations.py`.

### Completion gate
Deterministic ranking, validated policy and transparent explanation; missing data never becomes fabricated positive evidence.

### Learning topics
Normalization, weighted scoring, uncertainty, invariants, deterministic ranking, policy versioning.

## Stage 07 — Routing agent

**Status / evidence:** Core route exposure and agent tools exist; live provider reliability and fresh PM2.5 route validation remain open. See `docs/docs/stages/stage-07.md`.

**Objective:** Provide route distance, travel duration and geometry for candidate venues using a verified provider.

### Work and requirements
- 7.1 audit previous routing files and research outputs; choose provider after verifying coverage, travel modes, quotas, licensing, latency, route geometry and failure semantics. Do not claim a reliable provider was settled.
- 7.2 define provider adapter, route contract and configuration; HTTP timeouts, bounded retries/backoff for transient errors, rate limits and response validation; never expose provider key.
- 7.3 request top-K routes within a fixed call budget; use matrix/batch if supported; alternatives only when provider returns them. Validate GeoJSON coordinate order and distance/duration units.
- 7.4 enrich Stage 6 results, keep geodesic fallback separate with unavailable route ETA; no invented route geometry or travel times. Distinguish no route, timeout, quota and upstream errors.
- 7.5 test mocked provider, malformed responses, unsupported modes, coordinate bounds, no routes, 429/5xx, latency and fallbacks. Manual live validation is a separate gated task; do not require API key for unit suite.

### Files and folders (reuse actual equivalents)
- `backend/app/integrations/routing.py` — proposed provider adapter (reuse existing routing integration if any).
- `backend/app/schemas/routing.py` — route request, result and status.
- `backend/app/services/routing_service.py` — candidate routing and fallback.
- `backend/app/agents/routing.py` — optional thin orchestration boundary if existing agent architecture.
- `backend/app/api/routes/routing.py`, `backend/app/services/recommendation_service.py` — route API and enrichment.
- `backend/tests/unit/test_routing_provider.py`, `backend/tests/unit/test_routing_service.py`, `backend/tests/api/test_routing.py`.

### Completion gate
Mock tests pass; live provider approval recorded with evidence or routing explicitly degraded/unavailable; Stage 8 can continue independently.

### Learning topics
HTTP clients, provider adapters, GeoJSON, timeouts, retries, rate limits, caching, degradation.

## Stage 08 — Air quality agent and data pipeline

**Status / evidence:** Planned in prior discussions; extensive research filenames available.

**Objective:** Ingest reliable pollutant readings and contextualize recommendations with provenance, freshness and uncertainty.

### Work and requirements
- 8.1 audit research and decide provider roles: official CPCB/data.gov.in observations, OpenAQ station/sensor historical and live observations subject to source validation, Open-Meteo modeled air quality as clearly labeled supplementary data. Confirm API access, terms, resource IDs, units and temporal semantics; never embed keys.
- 8.2 model stations, sensors, observations, source identifiers and ingestion runs; store source timestamps and retrieval time separately, normalized units plus original metadata, unique source observation identity. Station mapping and duplicate/conflict policy must account for providers republishing the same physical station.
- 8.3 implement adapters with pagination, filters, request budget, timeout/backoff and schema checks. CPCB research: test Uttarakhand and Delhi coverage separately; filters[state]=Uttarakhand and filters[pollutant_id]=PM2.5, format=json, limit=100 are prior proposed query parameters, not evidence of complete coverage or hourly history. Inspect pollutant IDs, timestamps, missing/NA, min/max/avg, station coordinates and pagination. Do not interpret average as instant measurement or reconstruct hourly series without evidence.
- 8.4 scheduled incremental ingestion with overlap, deduplication, checkpoint only after durable writes, per-source failure handling and staleness; backfill separately, budget and monitor API calls. Preserve raw/provenance where licensed, avoid secrets in logs.
- 8.5 quality: canonical pollutant/unit mapping (PM2.5, PM10, NO2, SO2, CO, O3 and other supported pollutants); validate negatives/nonfinite, suspicious zero, time zones, duplicate/conflicting observations, missing intervals, station and sensor eligibility, temporal anomalies. Never silently replace missing values with zero or mix modeled and measured observations.
- 8.6 implement Indian AQI subindices using verified CPCB methodology and versioned breakpoint table, averaging windows and minimum coverage; check pollutant eligibility, PM requirement, boundary/severe policy and unit conversions. Return partial/unavailable where criteria fail. Provider-supplied AQI and calculated AQI are distinct. No arbitrary extrapolation; verify official methodology before freezing policy.
- 8.7 map nearby stations to venue/user context, report distance, freshness, observation type and confidence. Outdoor station readings are not indoor venue readings. Avoid unsupported point-level precision or exposure claims; do not recommend polluted routes as objectively safest without evidence. Route exposure enhancement is conditional on validated route and spatial/temporal coverage.
- 8.8 integrate air-quality context with ranking without making routing availability a hard dependency; add current/station/history endpoints, cache and stale/unavailable states.
- 8.9 unit tests for boundary values, eligibility, UTC/IST conversion, missing data, freshness, units, provider errors, deduplication and station matching; integration tests for checkpoints/rollback and API contracts; manual API research validation with redacted sample results.

### Files and folders (reuse actual equivalents)
- `backend/app/integrations/cpcb.py`, `openaq.py`, `openmeteo.py` — provider-specific adapters.
- `backend/app/db/models/air_quality.py` — proposed station/sensor/observation/run models; `backend/migrations/versions/` — incremental migration.
- `backend/app/schemas/air_quality.py` — normalized and public contracts.
- `backend/app/services/air_quality_ingestion.py`, `air_quality_quality.py`, `aqi_service.py`, `air_quality_service.py` — ingestion, validation, AQI, spatial context.
- `backend/app/jobs/ingest_air_quality.py` — incremental/scheduled job; backfill mode only if needed.
- `backend/app/core/air_quality_config.py` — source and methodology configuration; nonsecret policy version.
- `backend/app/api/routes/air_quality.py`, `backend/app/services/recommendation_service.py` — API and contextual ranking.
- `backend/tests/unit/test_aqi.py`, `test_air_quality_providers.py`, `test_air_quality_quality.py`, `backend/tests/integration/test_air_quality_ingestion.py`, `backend/tests/api/test_air_quality.py`.

### Completion gate
Validated provider contracts; idempotent ingestion; AQI boundary/coverage checks; stale/missing explicit; provenance retained; routing unavailable does not block air context.

### Learning topics
API pagination, time series, units, temporal aggregation, AQI interpolation, provenance, caching, scheduled ETL, uncertainty.

## Stage 09 — Owner management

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

## Stage 10 — Community reviews and verification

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

## Stage 11 — Trust and administration system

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

## Stage 12 — Air quality forecasting and ML

**Status / evidence:** Reconstructed from prior forecasting research.

**Objective:** Evaluate forecast feasibility and deploy only validated station-level predictions.

### Work and requirements
- 12.1 recover G1–G4 and F3 research, audit station coverage, hourly gaps, timestamp semantics, units, eligibility and anomalies; retain validated input lineage.
- 12.2 define target pollutant, horizon, cutoff time and minimum history; proposed starting target PM2.5; no forecast when station/series lacks coverage. Choose horizons from research, not arbitrary claims.
- 12.3 chronological train/validation/test splits and rolling-origin backtests; fit preprocessing only on training data; baseline persistence/seasonal models; optional ML only after baseline and leakage checks.
- 12.4 compare MAE/RMSE and coverage, per station and horizon, large errors and transfer across held-out stations; evaluate uncertainty/calibration and missing-data policy; reject underperforming models.
- 12.5 version dataset, model, features and artifacts; no untrusted pickle loading; separate training from serving, publish validated forecasts with issue time, valid time, confidence/interval, model version and explicit observed/forecast label.
- 12.6 optional forecast ingestion job/API, stale or unavailable handling, monitor drift and performance; integrate with recommendations only where validated. No prediction presented as indoor measurements or medical safety guarantee.
- 12.7 test time leakage, chronological split, baseline reproducibility, feature availability, inference contract, model mismatch and fallback. Document no-deploy decision if data insufficient.

### Files and folders (reuse actual equivalents)
- `research/` — retain original G1–G4/F3 artifacts; do not overwrite evidence.
- `backend/app/ml/dataset.py`, `features.py`, `baselines.py`, `evaluation.py`, `training.py` — proposed modules after confirming ML architecture.
- `backend/app/db/models/forecasts.py`, `backend/migrations/versions/` — forecast records only if persistence is needed.
- `backend/app/schemas/forecasts.py`, `backend/app/services/forecast_service.py`, `backend/app/jobs/train_forecast.py`, `predict_air_quality.py` — validated model workflow.
- `backend/app/api/routes/forecasts.py` — forecast endpoint if released.
- `backend/tests/unit/test_forecast_data.py`, `test_forecast_evaluation.py`, `backend/tests/integration/test_forecast_service.py`.

### Completion gate
Baseline comparison and leakage-safe evaluation recorded; models only released if agreed acceptance criteria met; uncertainty and unavailability explicit.

### Learning topics
Time-series forecasting, temporal splits, leakage, baselines, MAE/RMSE, calibration, model lineage, drift.

## Stage 13 — Frontend development

**Status / evidence:** Reconstructed; frontend stack not confirmed.

**Objective:** Deliver accessible user, owner and administrator experiences using existing backend contracts.

### Work and requirements
- 13.1 inspect existing frontend and confirm framework, map library, tile provider/license and auth integration; do not assume React/Next.js as established. Establish design tokens, responsive layout, accessibility and API client.
- 13.2 public home/search, map/list discovery, filters, venue detail and verification evidence summary; request geolocation only after consent, allow manual search, use explicit marker states.
- 13.3 recommendation explanation, route distance/ETA if available, air-quality panel with station distance/source/time/observed vs modeled vs forecast, uncertainty and stale state; never use green styling to imply guaranteed safe air.
- 13.4 auth/profile, community reviews/evidence, owner claim/new shop form/status/dashboard, admin queue and case review. API enforces authorization regardless of UI visibility.
- 13.5 loading, empty, permission-denied, offline/degraded, error and retry states; keyboard, contrast, text labels and accessible map alternative. Avoid displaying personal contact information without policy.
- 13.6 tests for components, API mocking, role navigation, accessibility, mobile layout, end-to-end journeys and degraded providers. Ensure public map attributions and no secret service keys in client build.

### Files and folders (reuse actual equivalents)
- `frontend/` — inspect before selecting framework; proposed framework-neutral organization below.
- `frontend/src/pages/` or framework route directory — discovery, venue, recommendations, profile, owner, admin screens.
- `frontend/src/components/` — map/list, filters, status labels, air-quality and route panels, evidence controls.
- `frontend/src/features/` — auth, venues, recommendations, owners, reviews, admin; create only used directories.
- `frontend/src/lib/api.ts`, `auth.ts`, `frontend/src/styles/` — proposed typed client/auth/design tokens if TypeScript selected.
- `frontend/tests/`, `frontend/.env.example` — tests and public config template.

### Completion gate
Core user/owner/admin flows accessible and responsive; provider degradation shown; authorization and privacy enforced by API; E2E tests pass.

### Learning topics
Web routing, state management, API clients, auth sessions, map rendering, accessibility, browser security, E2E tests.

## Stage 14 — Production deployment and final testing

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

## Start instruction
Start from Stage 4. First inspect the repository, original stage documentation and any available prior research; compare the planned files and actual files; identify exact current contracts and blockers. Produce the Stage 4 substage plan and begin 4.1 only. If I request another stage, audit its dependencies and prior branch work first. No changes to already-working Stages 0–3 without a documented need. Do not claim successful tests until evidence is provided.
