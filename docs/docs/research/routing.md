# Routing research and Stage 7 gates

Earlier branch reported route part implemented but no reliable routing source. Existing research filenames include `batch_routing_results.csv`, `routing_error_test_results.csv`, `routing_performance_results.csv`, `test_route.geojson`; actual results are not available here. Recover `stage-07-routing-agent.md` and `stage-07-remaining-work.txt` before changing implemented files.

## Provider comparison rubric
- Delhi coverage and legal pedestrian access; walking, cycling or driving only if actually supported.
- Route vs matrix/batch API, alternative support, GeoJSON or encoded geometry, coordinate order, distance/duration units, no-route status.
- Live reliability on representative pairs, invalid and out-of-coverage inputs, same-point edge, rate limit and quota, timeout/error patterns, p50/p95 latency, terms/attribution, cost and secret handling.
- Select approved primary and optional fallback only if justified; record decision and limitations. No provider named as selected by this package.

## Implementation gate
Bounded top-K provider requests, timeout and retry budget, transient-only retries with backoff, no blind retries on permanent invalid input. Mock success/no route/malformed responses/429/5xx. Cache only where allowed, include travel mode and inputs; no cross-user private location leaks. Preserve straight-line distance separately if route unavailable. Stage 8 data pipeline can proceed without ETA/geometry; only route-specific pollution analysis is blocked. No fabricated routing results or claims of pollution-safe routes.
