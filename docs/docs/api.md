# API contract — proposed target, reconcile with existing OpenAPI

The actual router prefix and auth route names must be inspected. Examples use `/api/v1` for consistency only. Do not rename existing routes without compatibility plan. JSON over HTTPS; UUIDs as strings; timestamps ISO 8601 UTC; lat/lon named, meters and seconds for distances/durations; GeoJSON longitude-first. All examples illustrative, not live outputs.

## Endpoint inventory
| Stage | Method / path (relative to prefix) | Auth | Input / purpose |
|---|---|---|---|
| 0/14 | GET /health; GET /ready | Public limited detail | Liveness, essential dependencies only |
| 2 | GET /auth/profile; PATCH /auth/profile | User | Own profile; allowed display fields only |
| 4 | GET /venues | Public | q, category, access_type, verification_status, limit, offset |
| 4 | GET /venues/{venue_id} | Public | Venue detail; 404 if absent |
| 5 | GET /venues/nearby | Bearer-authenticated | latitude, longitude, radius_m, limit, offset, filters |
| 6 | GET /recommendations | Bearer-authenticated | coordinates, radius, station radius, limit, as_of |
| 7 | POST /routing/compare | Bearer-authenticated | origin, destination, alternatives, as_of, sample interval |
| 7 | POST /agent/chat | Bearer-authenticated | Natural-language message; requires optional configured LLM provider to run tools |
| 8 | GET /air-quality/current | Public | lat/lon or venue_id; source/freshness/distance |
| 8 | GET /air-quality/stations | Public | bounds or region, bounded list |
| 8 | GET /air-quality/stations/{station_id}/history | Public | pollutant, from, to, aggregation, pagination |
| 9 | POST /owners/claims | User | venue_id, evidence refs; own claim pending |
| 9 | POST /owners/submissions | User | new venue information and evidence refs |
| 9 | GET /owners/claims; GET /owners/submissions | User | own requests only |
| 9 | GET /owners/venues | Approved owner | scoped venue list |
| 9 | PATCH /owners/venues/{venue_id} | Approved owner of venue | allowed changes only |
| 9/10 | POST /evidence/uploads | User | scoped upload intent, short-lived URL or upload contract |
| 10 | GET /venues/{venue_id}/reviews | Public | moderated public reviews only |
| 10 | POST /venues/{venue_id}/reviews | User | rating, comment, visit evidence refs |
| 10 | PATCH /reviews/{review_id} | Review author | policy-allowed edit; re-review if needed |
| 10 | POST /venues/{venue_id}/verification-evidence | User | facility evidence, consent and scoped visit signal |
| 10/11 | POST /reports | User | target, reason; abuse throttle |
| 9–11 | GET /admin/cases | Admin/moderator | bounded queue by status/type |
| 9–11 | POST /admin/cases/{case_id}/decision | Authorized moderator/admin | decision, reason, expected version |
| 11 | GET /venues/{venue_id}/trust | Public | public confidence factors and policy version, no private signals |
| 12 | GET /forecasts | Public, if enabled | station/venue, pollutant, horizon |

## Implemented query bounds
The venue catalog uses the existing geospatial settings: default limit 20, maximum limit 100, and offset 0 through 10,000. It filters by case-insensitive name substring, category, access type, and verification status; result ordering is name ascending with null names last and UUID as a stable tie-breaker. The envelope contains `items`, `limit`, `offset`, `total`, and `has_more`.

Nearby venue and station bounds are defined by `backend/app/core/config.py` and validated by the corresponding Pydantic query models. Check those actual settings before relying on example values. Catalog list/detail reads are public as specified by the PRD. Nearby, station context, score, recommendations, routing and agent APIs require bearer authentication.

## Venue catalog response
`GET /api/v1/venues` returns the bounded envelope described above. Summary items contain venue ID, name, category, address, latitude/longitude, access classification, verification status, and public-access verification. `GET /api/v1/venues/{venue_id}` adds opening hours, fee, website, wheelchair information, indoor/AC/emergency verification, source, and source/verification timestamps. Both return unknown and pending values explicitly.

The response deliberately omits phone, email, operator, `verification_source`, and internal `verification_notes`; public disclosure policy for stored contact data has not been established. An OSM venue is a candidate, not a verified clean-air shelter. Nearby, scoring, and air-quality routes remain mounted.

## Illustrative contracts
Venue summary:
```json
{"id":"00000000-0000-4000-8000-000000000001","name":"Example library","category":"library","latitude":28.61,"longitude":77.20,"source":"osm","access_type":"unknown","verification_status":"pending","distance_m":420.5,"facilities":{"indoor_space":"unknown","air_conditioning":"unknown","public_access":"unknown"}}
```
List envelope: `items`, `limit`, `offset` or cursor; total optional if bounded and justified; stable sort with ID tie-break. Distance only where requested. No private contact/evidence fields without approved disclosure policy.

Recommendation input:
```json
{"latitude":28.61,"longitude":77.20,"radius_m":2000,"limit":5,"preferences":{"categories":["library"],"requires_verified_public_access":true},"travel_mode":"walking"}
```
Result item: venue summary, `eligibility`, `score` (document scale), `confidence` (separate), `reasons[]`, `missing_signals[]`, `policy_version`, route and air_quality contexts with statuses. Unknown evidence never presented as verified.

Route response: `status` one of available/no_route/unavailable/unsupported_mode (proposed), `provider`, `distance_m`, `duration_s`, `geometry` GeoJSON LineString, `retrieved_at`. When unavailable, route fields null and a separately named `straight_line_distance_m` may be present; no invented ETA. Alternatives returned only if provider supplied them.

Air quality response: `status` available/partial/stale/unavailable; `station_id`, `station_distance_m`, `source`, `observation_type` measured/modeled, `observed_at`, `retrieved_at`, `pollutants[]` (pollutant, value, unit, averaging_period, quality flags), `aqi` (value nullable, category nullable, methodology version, source type provider/calculated), `limitations[]`. Forecast is separate: issue time, valid time, horizon, model version, value/unit, interval or uncertainty status.

Owner submission input: name, proposed category, lat/lon, access/hours and facility claims, evidence references; no role, verified status, owner assignment or arbitrary internal fields. Response `submission_id`, `status`, timestamps and duplicate-review status. Admin decision includes reason and expected version; return conflict on concurrent change.

## Errors and HTTP semantics
| Code | Meaning |
|---|---|
| 200 | Successful read/update |
| 201 | Created claim/submission/review |
| 400/422 | Invalid input; follow existing FastAPI validation convention |
| 401 | Missing/invalid authentication |
| 403 | Authenticated but unauthorized |
| 404 | Resource absent or intentionally hidden per policy |
| 409 | Duplicate/conflicting state or stale decision version |
| 413/415 | Upload size/type rejected |
| 429 | Rate limited; Retry-After when meaningful |
| 502/503/504 | Provider-dependent route unavailable; optional enrichment may instead return successful base result with explicit degraded status |
| 500 | Internal error; safe message, request ID |

Use existing error envelope if present; otherwise propose `{"error":{"code":"...","message":"...","request_id":"..."}}`; do not leak stack traces, SQL or provider credentials. Check static `/venues/nearby` route precedence before dynamic UUID routes. Maintain OpenAPI examples and contract tests. Auth roles and allowed fields are in security.md.
