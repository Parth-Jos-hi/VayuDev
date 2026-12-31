# Stage 7 — Routing agent

**Status / evidence:** Core Valhalla route comparison, PM2.5 exposure estimation, route ranking and authenticated agent tool execution are implemented in the repository. The configured public Valhalla demo is subject to fair-use limits; production reliability is not established. The Stage 7 remaining-work note reports that its earlier route checks had no usable fresh PM2.5 evidence and records 841 tests as a historical result. Neither live provider checks nor tests were rerun for this audit.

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
Mock-test files exist, but were not run in this audit. Live Valhalla reliability and live pollution-aware route ranking remain unvalidated. Route geometry, distance and duration may be returned without evidence; exposure stays unknown/insufficient when PM2.5 coverage is missing or stale. Stage 8 must validate CPCB/OpenAQ/Open-Meteo source semantics and build adequate history before the Stage 7 live exposure gate can close.

### Learning topics
HTTP clients, provider adapters, GeoJSON, timeouts, retries, rate limits, caching, degradation.
