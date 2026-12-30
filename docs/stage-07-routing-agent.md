# Stage 7 - Pollution-Aware Routing and Initial Agentic AI

## Routing

`POST /api/v1/routing/compare` accepts `origin`, `destination`, optional `alternatives`,
`as_of`, and `sample_interval_m`.

The service requests pedestrian routes from Valhalla, parses encoded route geometry,
converts it to GeoJSON `LineString` coordinates, and samples the route. The default
sampling interval is 100 metres. Sampling may increase the interval to respect the
maximum sample count.

For every sampled segment, Stage 7 reuses Stage 6:

- fixed monitoring station matches,
- 24-hour PM2.5 aggregation,
- nearest-station or IDW estimation,
- station colocation handling,
- environmental confidence.

PM2.5 exposure is a proxy:

`sum(segment PM2.5 concentration x segment duration)`

The time-weighted average is exposure divided by the covered segment duration.
Missing evidence is never interpreted as zero pollution. Segment durations are
approximated from route distance and Valhalla's total route duration. These values
are outdoor concentration proxies, not inhaled dose or a health-safety result.

## Agent

`POST /api/v1/agent/chat` accepts a natural-language `message`. Both routing and agent
APIs require the existing bearer/JWKS authentication convention.

The agent uses an OpenAI-compatible chat completions API and can call:

- `discover_venues`
- `get_station_aqi`
- `get_venue_score`
- `recommend_venues`
- `compare_routes`

Tool arguments are validated by Pydantic models. Execution is capped by
`LLM_MAX_TOOL_CALLS` and backend exceptions are returned as structured failures.

## Configuration

Required routing configuration has defaults for the public Valhalla endpoint:

```text
VALHALLA_BASE_URL=https://valhalla1.openstreetmap.de
VALHALLA_HTTP_TIMEOUT_SECONDS=30
VALHALLA_MAX_RETRIES=2
VALHALLA_RETRY_BACKOFF_SECONDS=0.5
VALHALLA_MAX_REQUEST_BUDGET=20
ROUTING_SAMPLE_INTERVAL_M=100
ROUTING_MAX_SAMPLES_PER_ROUTE=500
ROUTING_STATION_RADIUS_M=5000
```

The routing endpoint can be tested only as far as provider availability permits.
Valhalla responses and geometry were previously researched, but this implementation
does not claim current external connectivity.

The LLM integration is optional until credentials are configured:

```text
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
LLM_HTTP_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=1
LLM_MAX_TOOL_CALLS=5
```

For OpenAI, create an API key from <https://platform.openai.com/api-keys>.
For another OpenAI-compatible provider, set `LLM_BASE_URL` and `LLM_MODEL` to that
provider's documented values and keep `LLM_API_KEY` in the local `.env` only.

Official provider references:

- Valhalla API: <https://valhalla.github.io/valhalla/api/turn-by-turn/api-reference/>
- OpenAI Chat Completions: <https://platform.openai.com/docs/api-reference/chat>

## Local testing

Run the focused routing and agent tests:

```powershell
cd D:\VayuDev\backend
..\.venv\Scripts\python.exe -m pytest tests\api\test_routing_api.py tests\unit\test_http_client.py tests\unit\test_routing_geometry.py tests\unit\test_route_ranking.py tests\unit\test_valhalla_client.py tests\unit\test_agent_registry.py tests\unit\test_agent_service.py
```

These tests do not call Valhalla or an LLM. They cover invalid routing coordinates,
provider failure-to-HTTP mapping, POST timeout/retry/error handling, malformed
Valhalla responses, missing environmental evidence, and the agent's response when
no LLM key is configured.

## Manual verification

1. Configure Supabase/JWKS authentication and start the backend.
2. Obtain a valid bearer token.
3. Call `POST /api/v1/routing/compare` from Swagger.
4. Use the real route request only after confirming Valhalla availability.
5. Configure `LLM_API_KEY` locally before testing `POST /api/v1/agent/chat`.
6. Verify route fields, evidence coverage, confidence, and limitations.
7. Optionally repeat the failure cases covered by the focused automated tests above
   against configured live providers.

Never commit real API keys or mark provider integrations as verified from mock tests.
