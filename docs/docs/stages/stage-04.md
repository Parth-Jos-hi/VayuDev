# Stage 4 — Venue management and discovery API

**Status / evidence:** Catalog list/detail endpoints are implemented in the existing API layers. API and integration tests have been added but were not executed in this update. Live database behavior remains to be confirmed by the user's test run.

**Objective:** Expose safe, read-oriented venue catalog operations; keep owner submission in Stage 9.

### Work and requirements
- 4.1 Reuse the existing venue router, repository and service. 4.2 Define separate catalog query, summary, detail and page-envelope schemas; ingestion schema remains separate.
- 4.3 `GET /api/v1/venues` supports escaped case-insensitive name substring search, category, access and verification filters, bounded pagination, count metadata, and stable name/UUID ordering.
- 4.4 `GET /api/v1/venues/{venue_id}` validates UUIDs and returns 404 for missing rows. Detail fields include coordinates, hours, fee, website, wheelchair/access verification, source and timestamps.
- 4.5 Catalog and detail reads are public as specified by the PRD. Existing nearby, score and air-quality routes retain bearer authentication. Internal verification notes and unapproved contact fields are omitted. Unknown and pending verification values remain explicit.
- 4.6 API contract tests and PostGIS repository integration tests have been added. They are not yet executed. Existing nearby, score and air-quality routes remain in the router.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/venues.py` — catalog query, summary, detail and envelope schemas.
- `backend/app/db/repositories/venues.py` — filtered, count-bounded catalog query and detail projection.
- `backend/app/services/venue_service.py` — response construction and missing-row handling.
- `backend/app/api/venues.py` — authenticated routes; existing router registration in `backend/app/main.py` is reused.
- `backend/tests/api/test_venue_catalog_api.py` and `backend/tests/integration/test_venues_db.py` — contract and repository cases.

### Completion gate
List/detail contracts and bounds are implemented; missing, unknown and unverified states are explicit; no write endpoints were added. Completion remains pending execution of the new API and PostGIS tests.

### Learning topics
Pydantic response models, pagination, query parameters, SQL filters, dependency injection, API errors.
