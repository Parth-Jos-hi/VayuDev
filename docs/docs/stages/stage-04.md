# Stage 4 — Venue management and discovery API

**Status / evidence:** Reconstructed; next in current baseline.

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
