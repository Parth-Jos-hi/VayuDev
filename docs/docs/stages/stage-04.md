# Stage 4 — Venue management and discovery API

**Status / evidence (2026-12-31):** Catalog and detail API, integration and schema regressions passed in the 864-test suite. Public smoke checks confirmed catalog/detail, filters, pagination, search, malformed UUID 422, unknown UUID 404, and omission of internal/private fields on a populated dedicated test database (2,539 venues).

**Objective:** Expose safe, read-oriented venue catalog operations; keep owner submission in Stage 9.

### Work and requirements
- 4.1 Reuse the existing venue router, repository and service. 4.2 Define separate catalog query, summary, detail and page-envelope schemas; ingestion schema remains separate.
- 4.3 `GET /api/v1/venues` supports escaped case-insensitive name substring search, category, access and verification filters, bounded pagination, count metadata, and stable name/UUID ordering.
- 4.4 `GET /api/v1/venues/{venue_id}` validates UUIDs and returns 404 for missing rows. Detail fields include coordinates, hours, fee, website, wheelchair/access verification, source and timestamps.
- 4.5 Catalog and detail reads are public as specified by the PRD. Existing nearby, score and air-quality routes retain bearer authentication. Internal verification notes and unapproved contact fields are omitted. Unknown and pending verification values remain explicit.
- 4.6 API contract and PostGIS repository tests passed. Existing nearby, score and air-quality routes remain in the router.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/venues.py` — catalog query, summary, detail and envelope schemas.
- `backend/app/db/repositories/venues.py` — filtered, count-bounded catalog query and detail projection.
- `backend/app/services/venue_service.py` — response construction and missing-row handling.
- `backend/app/api/venues.py` — authenticated routes; existing router registration in `backend/app/main.py` is reused.
- `backend/tests/api/test_venue_catalog_api.py` and `backend/tests/integration/test_venues_db.py` — contract and repository cases.

### Completion gate
List/detail contracts and bounds are implemented and regression-validated; missing, unknown and unverified states are explicit; no write endpoints were added. Authenticated manual coverage is tracked separately under T12.

### Learning topics
Pydantic response models, pagination, query parameters, SQL filters, dependency injection, API errors.
