# Stage 7 — Routing agent

**Status / evidence (2026-12-31):** Routing, exposure and agent unit/API regressions passed in the 864-test suite. One low-volume Valhalla route and one minimal LLM request succeeded; these are connectivity smokes, not reliability or production qualification. The test database has no air-quality observations, so live pollution-aware ranking remains unvalidated and is deferred until Stage 8 ingestion. The public Valhalla demo has fair-use expectations and is not a production availability commitment.

**Objective:** Provide route distance, travel duration and geometry for candidate venues using a verified provider.

### Work and requirements
- 7.1 Valhalla is the current pedestrian route provider in code and config. `https://valhalla1.openstreetmap.de` is a public demo endpoint with fair-use limits; it is not approved here as a production service.
- 7.2 define provider adapter, route contract and configuration; HTTP timeouts, bounded retries/backoff for transient errors, rate limits and response validation; never expose provider key.
- 7.3 request one route plus provider alternatives under existing request/sample budgets; validate encoded geometry, longitude/latitude order, distance in metres and duration in seconds.
- 7.4 enrich Stage 6 results, keep geodesic fallback separate with unavailable route ETA; no invented route geometry or travel times. Distinguish no route, timeout, quota and upstream errors.
- 7.5 test mocked provider, malformed responses, unsupported modes, coordinate bounds, no routes, 429/5xx, latency and fallbacks. Manual live validation is a separate gated task; do not require API key for unit suite.

### Files and folders (reuse actual equivalents)
- `backend/app/clients/valhalla.py` and `backend/app/clients/base.py` — existing provider adapter and shared timeout/retry/request-budget behavior.
- `backend/app/schemas/routing.py` — route request, result and status.
- `backend/app/services/routing/` — geometry, exposure, ranking and orchestration.
- `backend/app/api/routing.py`, `backend/app/agents/tool_registry.py`, `backend/app/services/agent_service.py`, and `backend/app/api/agent.py` — route API and tool execution.
- `backend/tests/unit/test_valhalla_client.py`, `test_routing_geometry.py`, `test_route_ranking.py`, `test_agent_registry.py`, `test_agent_service.py`, `test_http_client.py`, and `backend/tests/api/test_routing_api.py` and `test_agent_api.py`.

### Completion gate
Mocked provider and route/agent tests passed. Live Valhalla reliability and pollution-aware route ranking remain unvalidated. Route geometry, distance and duration may be returned without evidence; exposure stays unknown/insufficient when PM2.5 coverage is missing or stale. The Stage 7 live exposure gate is explicitly deferred: Stage 8 must validate provider semantics and build adequate fresh history before it can close. The current Valhalla client also needs an identifying `X-Client-Id` or another suitable endpoint before deployed end-user traffic uses the public demo.

### Learning topics
HTTP clients, provider adapters, GeoJSON, timeouts, retries, rate limits, caching, degradation.
