# Stage 7 — Routing agent

**Status / evidence:** Prior branch discussed implementation; provider reliability remains unresolved.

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
