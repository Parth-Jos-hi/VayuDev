# Stage 06 Air Quality Calculation and Venue Recommendations

## Work tracker

Stage 6 is **complete**. Overall project completion is estimated at **46%**, using the brief's 38% baseline and eight percentage points for Stage 6. The repository baseline was `0c1e932`. Stage 7 covers pollution-aware routing and initial agent tool calling.

| Substage | Weight | Status and completion criterion |
| --- | ---: | --- |
| 6.1 Architecture and research | 5% | Complete. Existing code, research, CPCB sources and implementation decisions reviewed. |
| 6.2 Configuration and schemas | 6% | Complete. Validated settings, environment defaults and typed scoring contracts. |
| 6.3 Temporal aggregation | 10% | Complete. Batched history, disjoint interval coverage and rolling averages. |
| 6.4 AQI | 12% | Complete. Finite CPCB sub-indices, composition rules and boundary states. |
| 6.5 Spatial estimation | 12% | Complete. Nearest-station estimates, co-location handling and a held-out IDW comparison. |
| 6.6 Confidence | 8% | Complete. Exposed confidence factors, coverage and disagreement limits. |
| 6.7 Eligibility and suitability | 12% | Complete. Access rules, normalized factors and unscored outcomes. |
| 6.8 Ranking and explanations | 9% | Complete. Stable ordering, separate candidate groups and rationale. |
| 6.9 Orchestration | 8% | Complete. Batched scoring with one reference time. |
| 6.10 API | 8% | Complete. Authenticated station AQI, venue score and recommendation endpoints. |
| 6.11 Testing and optimization | 7% | Complete. Algorithm, API and PostGIS tests, including a statement count check. |
| 6.12 Verification and documentation | 3% | Complete. Full regression, read-only Swagger checks and API and architecture documentation. |

## Existing work and reuse

| Milestone | Repository evidence and Stage 6 dependencies |
| --- | --- |
| Research | Local `research/` contains the experiments and result files summarized below. Git ignores this directory. |
| Stages 0–1 | Project setup is in `9f49ac4`, and the initial PostGIS venue migration is in `55ddd11`. Use the existing SQLAlchemy session, geography columns and Alembic chain. |
| Stage 2 | `4d6a19a` records the authentication milestone and 36 passing tests. The new read APIs will use `get_current_user`. |
| Stage 3 | Venue ingestion and reconciliation are present through `8551d4c`. Use the existing category, access and verification fields. |
| Stage 4 | `3a7085b` documents OpenAQ ingestion and read APIs. Measurements have timezone-aware period bounds, quality, aggregation type, normalized concentration and unit. Ingestion writes hourly history. The repositories index sensor and period lookup. |
| Stage 5 | `0c1e932` implements nearby venues, nearby fixed stations and per-venue air-quality context. Stage 5 documentation records 654 regression passes and authenticated Delhi/NCR checks. The nearest-venue page and latest-observation shortlist serve discovery and display. Stage 6 needs all candidates within the scoring radius and a batch of historical observations per request. See [Stage 5 geospatial discovery](stage-05-geospatial.md). |

`app/services/recommendation_service.py`, `app/api/recommendations.py`, `app/agents/recommendation_agent.py`, `app/services/discovery_service.py`, `app/api/router.py` and `docs/architecture.md` are empty at the baseline. `main.py` currently mounts the existing routers directly. Extend the existing service and API modules and register the recommendation router there. The existing models and migrations can support this stage. Agent integration belongs to Stage 7.

Station identity is unique by `(source, external_id)`. That key identifies a source record, and multiple records can still represent the same physical monitor. The measurement uniqueness rule is per sensor, interval and aggregation type, so overlapping rollups and duplicate sensor streams still need handling. Station and sensor `is_active` reflect freshness when ingestion updated the row. Use timestamps and quality at the request's reference time. Exclude mobile stations from venue estimation. Preserve source, station and sensor IDs in the evidence.

The venue model separately tracks public access classification, verification status, confirmed public access and the optional `wheelchair` tag. Use these meanings directly. Public access and wheelchair accessibility describe different attributes.

## Findings carried into Stage 6

| Research | Result | Production implication |
| --- | --- | --- |
| Sub-index and Severe boundary checks | The finite interpolation experiment passed 26/26 cases. The boundary sweep tested 58 distinct cases and left the decimal and Severe numeric policies unresolved. The conservative Severe policy passed 20/20 research cases. | Verify published reference examples, document decimal behavior and return category-only evidence where the upper numeric endpoint is open. |
| PM readiness and recovery | Recovery improved the coverage check from 38 to 63 of 74 location-days. A later readiness check reported 36 of 74 as three-pollutant data-ready. | Track distinct pollutants and actual covered time independently. Store explicit reasons for incomplete AQI. |
| Ozone and interval coverage | The historical O₃ rolling maximum exceeded the fixed-window result on 72 of 74 sensor-days. Its 75% threshold was experimental. The synthetic F3 experiment demonstrated duplicate timestamps and gaps despite high overall coverage. | Evaluate every configured rolling window. Measure covered duration and retain gap and provenance information. |
| Spatial coverage, D1 and D2 | 2,428 of 2,539 venues had at least one candidate within 5 km. D2 found 2,010 with at least two candidates. These counts precede freshness and physical-station deduplication. | Use 5 km as the initial search radius and encode empty and single-station states. |
| Agreement and uncertainty, D3–D5 | Median pair mean absolute differences were 68.295 µg/m³ for PM₂.₅ and 104.451 µg/m³ for PM₁₀. D4 distance-versus-difference correlations were near zero in this sample. | Preserve disagreement and keep confidence separate from geographic proximity. |
| Stability and sensitivity, D6–D7 | At least one ranking reversal occurred in 73.68% of PM₂.₅ pairs and 85.06% of PM₁₀ pairs. Within 5 km, the median gap between nearest-station and unweighted multi-station estimates was 25.5 µg/m³ for PM₂.₅ and 45.887 µg/m³ for PM₁₀. | Start with a transparent nearest-station baseline. Evaluate IDW against it before using IDW to rank venues. |

Stage 5 manual testing reported a valid PM₂.₅ observation of 133 µg/m³ that was about 28 hours old. This observation is a regression case for stale evidence. It does not satisfy the window or pollutant requirements for AQI. Multiple venues can legitimately reference that same observation.

## Implementation decisions

### Temporal aggregation and station AQI

- Capture one timezone-aware UTC `as_of` per request. Use that instant as the analytical window end and check freshness against it. Live Delhi hourly periods can end on the UTC half-hour. Evaluating the exact instant gives those completed periods credit as soon as they end. Batch overlapping positive-length hourly and raw periods up to one hour for the set of candidate stations. Accept completed, valid, finite, nonnegative values with compatible normalized units. An indexed lookback finds the latest valid end time before the window, including when an overlapping raw period started later. Coverage describes stored periods. The ingestion schema carries no separate upstream completeness measure for the samples inside an hourly rollup.
- Group by station, pollutant and sensor. Prefer usable hourly rollups and use eligible raw intervals to fill uncovered time. Intersect with `[start, end)`, count each second once and compute `sum(concentration × covered_seconds) / covered_seconds`. Collapse identical duplicates and exclude ambiguous same-priority overlaps. Retain their duration in `conflicting_seconds`. Prefer a fresh sensor with enough coverage. Fresh but incomplete feeds take precedence over stale ones. Within each group prefer coverage, then observation time, then UUID. [OpenAQ measurement periods](https://docs.openaq.org/resources/measurements) · [OpenAQ time conventions](https://docs.openaq.org/using-the-api/dates-datetimes)
- Use running 24-hour means for PM₂.₅, PM₁₀, NO₂, SO₂, NH₃ and Pb, with at least 16 hours of valid coverage. For CO and O₃, take the maximum eligible rolling eight-hour mean within the trailing 24 hours. Check hourly steps anchored to the latest usable feed boundary and also check the first and last possible window in the horizon. Require at least six covered hours in a candidate eight-hour window by default, and at least 16 covered hours in the trailing 24 hours. These checks are VayuDev's conservative eight-hour coverage policy. Report both the analytical horizon and the selected eight-hour window. [CPCB calculation note](https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf) · [CPCB technical report, section 3.5](https://studylib.net/doc/27999274/final-report-aqi-cpcb)
- Apply piecewise linear interpolation to the concentration average using published breakpoints, with CO in mg/m³ and the others in µg/m³. Match the CPCB worked anchors for PM₂.₅ (31 → 51, 45 → 75, 60 → 100). For VayuDev's decimal policy, link adjacent finite endpoints across printed gaps and round the computed index half-up once. Use table 3.11 of the full report for lower band edges that the summary repeats (Pb satisfactory starts at 0.6, CO poor at 10.1 and very poor at 17.1, and NH₃ very poor at 1201). Preserve the averaging value at full precision. [CPCB breakpoints and worked example](https://airquality.cpcb.gov.in/ccr_docs/About_AQI.pdf) · [CPCB technical report, table 3.11](https://studylib.net/doc/27999274/final-report-aqi-cpcb)
- Compute an overall numeric index only with at least three eligible pollutants, including PM₂.₅ or PM₁₀, and a determinable maximum. Return all exact dominant ties in fixed pollutant order. For values beyond a conventional last finite breakpoint, expose Severe with a null numeric index and list all Severe candidates if their order is unknown. If the minimum composition is missing, keep the overall status insufficient even when a pollutant supports Severe on its own. CPCB's technical report marks the upper ozone bands with a one-hour footnote. For initial eight-hour ozone, support the finite ranges through 208 µg/m³. Above that, expose the supported lower bound and an unresolved sub-index, withhold the overall number if the unresolved contribution could dominate, and prioritize validation against CPCB's calculator before extending upper ozone handling. Live CPCB display equivalence remains unverified. [CPCB summary](https://airquality.cpcb.gov.in/ccr_docs/About_AQI.pdf) · [CPCB technical report, table 3.11](https://studylib.net/doc/27999274/final-report-aqi-cpcb)

### Spatial evidence, confidence and ranking

- Use the existing PostGIS geography point, radius and distance expressions. Select all fixed station matches within the initial 5 km scoring radius before testing usable history. Group co-located records conservatively for independent counts using a 100 m tolerance. Report possible co-location and choose a representative for each pollutant by availability, exact co-location, coverage, recency, distance and UUID. Compare matching pollutants, units and analytical horizons, with an observation overlap of at least half the longer covered duration by default. Stale data can explain a gap in current coverage.
- The default method is a nearest eligible station estimate for each pollutant. The response includes contributing IDs, distances, overlap and observed range. Experimental IDW uses `sum(value / distance**p) / sum(1 / distance**p)`, an initial power of 2 and at least two independent stations. A co-located eligible source takes precedence over inverse-distance weights. The held-out experiment below informed the decision to keep nearest-station scoring as the default. [PostGIS radius](https://postgis.net/docs/ST_DWithin.html) · [Esri IDW method and validation](https://pro.arcgis.com/en/pro-app/3.6/help/analysis/geostatistical-analyst/how-inverse-distance-weighted-interpolation-works.htm)
- Confidence is an evidence heuristic on `[0, 1]`. Expose the distance, freshness, coverage, measurement quality, pollutant completeness, independent station count, method and agreement factors. Start with an equal mean of bounded factors. Apply linear falloff over configured radius and freshness limits, and discount measurement quality for time lost to conflicts. Map evidence to low below `0.5`, medium below `0.8`, and high otherwise. Cap single-source evidence at low, and downgrade for material station disagreement (initial PM₂.₅ spread of 50 µg/m³). Missing or stale PM₂.₅ estimate is insufficient for the initial ranking profile. Local outdoor monitor estimates describe outdoor conditions around venues. Confidence expresses evidence support.
- Exclude `restricted`, `rejected` and confirmed public access `no` before scoring. Put pending or unconfirmed venues in a separate candidate group. Conditional access stays provisional until its conditions can be evaluated. Unknown access classification stays visible and can enter the verified group only with explicit public access confirmation and a verified venue record. Keep wheelchair access separate from the public-access decision.
- Use the same eligible 24-hour PM₂.₅ sub-index basis across initial venue rankings. Return other pollutants and estimated AQI separately when available. The default suitability formula is `100 × (0.50 × environment + 0.25 × distance + 0.15 × access + 0.10 × verification)`. Use `1 − sub_index / 500` for the numeric environmental factor and `0` for category-only Severe PM₂.₅. Normalize distance with `max(0, 1 − distance_m / 5000)`. Conditional access receives `0.5`. For other eligible venues, confirmed public access receives `1`, explicitly permitted but unconfirmed access receives `0.75`, and unconfirmed unknown access receives `0`. Verification is `1` for verified and `0` for pending. A missing environmental factor leaves suitability unscored. Each component retains its configured weight.
- Compute ranking groups after eligibility and full-radius evaluation. Within each group sort by score descending, distance ascending and UUID ascending, then apply the output limit. The same selected evidence yields the same environmental factor. The response reports station disagreement, overlapping observation periods, and shared monitors. It also explains the contributions from distance and access. When evidence is insufficient, eligible candidates appear in their own unscored group.

### Configuration and file order

Keep CPCB methodology constants in the scoring modules. Configure the venue/station radius bounds, candidate output limit, freshness reuse, rolling-window quality policy, station co-location tolerance, IDW power, confidence thresholds, spread threshold, distance scale and the four suitability weights. Validate finite values, ordered confidence cutoffs, bounded intervals and nonnegative weights that sum to one. Reuse existing settings for shared geospatial limits and observation freshness. The 5 km scoring radius and distance scale serve distinct calculations.

| Step | File or files | Responsibility and reading |
| --- | --- | --- |
| 6.2 | `app/core/config.py`, then `.env.example`, then `app/schemas/scoring.py` | Settings, documented environment inputs, then typed outputs. Reuse `SchemaBase`, `Pollutant`, venue types, coordinate types and timezone-aware timestamps. Extend `app/schemas/air_quality.py` only for a shared type. [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) · [Pydantic model validators](https://docs.pydantic.dev/latest/concepts/validators/#model-validators) |
| 6.3 | `app/db/repositories/air_quality_reads.py`, `app/services/scoring/aggregation.py`, `app/services/air_quality_reads.py` | Read batch history with sensor identity, aggregate it in pure functions and expose station results at the service boundary. [SQLAlchemy SELECT](https://docs.sqlalchemy.org/en/20/tutorial/data_select.html) · [Python aware datetimes](https://docs.python.org/3/library/datetime.html#aware-and-naive-objects) |
| 6.4 | `app/services/scoring/aqi.py` | Breakpoint data, interpolation and availability. Keep the table here until a separate module improves readability. [CPCB breakpoints](https://airquality.cpcb.gov.in/ccr_docs/About_AQI.pdf) · [Python decimal rounding](https://docs.python.org/3/library/decimal.html#rounding-modes) |
| 6.5–6.6 | `app/db/repositories/air_quality_reads.py`, `app/services/scoring/spatial_estimation.py`, `app/services/scoring/confidence.py` | Batch venue-to-station distances, concentration estimation and confidence factors. [PostGIS ST_Distance](https://postgis.net/docs/ST_Distance.html) · [Esri IDW](https://pro.arcgis.com/en/pro-app/3.6/help/analysis/geostatistical-analyst/how-inverse-distance-weighted-interpolation-works.htm) |
| 6.7–6.9 | `app/services/scoring/suitability.py`, `app/services/scoring/ranking.py`, `app/db/repositories/venues.py`, `app/services/venue_service.py`, `app/services/recommendation_service.py` | Eligibility, weighted score and consistent explanations. Reuse the venue-radius query before its display pagination. Aggregate each unique station once per request. [Python sorting](https://docs.python.org/3/howto/sorting.html) · [PostGIS ST_DWithin](https://postgis.net/docs/ST_DWithin.html) |
| 6.10 | `app/api/air_quality.py`, `app/api/venues.py`, `app/api/recommendations.py`, `app/main.py` | Authenticated `GET /api/v1/air-quality/stations/{station_id}/aqi`, `GET /api/v1/venues/{venue_id}/score` and `GET /api/v1/recommendations`. Use a shared coordinate query for venue distance. Use `404` for unknown IDs and typed successful responses for unavailable evidence. [FastAPI query models](https://fastapi.tiangolo.com/tutorial/query-param-models/) · [FastAPI dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) |
| 6.11–6.12 | `backend/tests/`, `docs/api.md` and this tracker | Add focused unit, API and PostGIS integration tests. Check batching and rank before limiting. Verify Swagger on real data and document current behavior. [pytest parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html) · [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html) |

## Reading the implementation

`Settings` contains integer radii, a distance scale and a recommendation limit, finite thresholds for coverage, disagreement and confidence, and four nonnegative weights. Field validators handle types and per-field bounds. The model validator checks limits, confidence cutoff order and the weight sum. [Pydantic settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) · [Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/)

```text
Read all venues within the requested radius and assign eligibility.
Batch the fixed stations and observation intervals for eligible venues.
Resolve overlap and aggregate each station, pollutant and sensor.
Calculate sub-indices and select comparable estimates for each venue.
Evaluate environmental confidence and the weighted suitability components.
Sort the verified, provisional and unscored groups, then apply the limit.
```

## Held-out station comparison

The offline comparison used `research/pm_consistency_measurements.csv` and `research/delhi_filtered_stations.csv`. It used matching 24-hour periods ending at 00:00 UTC on 13 and 14 November 2026, a 5 km radius and an IDW power of two. For each target, the comparison excluded its co-located station group and retained cases with at least two comparable independent stations. Rank agreement counts strict pairwise agreements with held-out concentrations within each time window. Tied predictions receive no agreement credit.

| Pollutant | Held-out station windows | Nearest mean absolute error | IDW mean absolute error | Nearest rank agreements | IDW rank agreements |
| --- | ---: | ---: | ---: | ---: | ---: |
| PM₂.₅ | 24 | 63.06 µg/m³ | 58.53 µg/m³ | 67/133 | 80/133 |
| PM₁₀ | 24 | 113.05 µg/m³ | 95.02 µg/m³ | 43/133 | 52/133 |

The results cover two historical windows and shared monitoring networks. They measure agreement at stations. The evidence for ventilation, local dispersion and conditions inside venues comes from other sources.

## Verification log

The sequential verification pass confirmed 45 AQI tests, 12 temporal aggregation tests, 11 spatial estimation tests, 19 environmental confidence tests, and 25 venue scoring tests from terminal output. The developer also reported passing results for ranking, orchestration, integration, API contracts and the full Stage 6.11.10 regression suite. Pytest collected 823 tests on this revision. Stage 6.12 verified all three routes through Swagger and completed the live checklist below.

Use the project virtual environment from `backend/`. The process-local `DEBUG=false` override handles an inherited `DEBUG=release` value.

```powershell
$env:DEBUG = 'false'
..\.venv\Scripts\python.exe -m pytest tests/unit/test_aqi.py tests/unit/test_air_quality_aggregation.py tests/unit/test_spatial_estimation.py tests/unit/test_confidence.py tests/unit/test_venue_scoring.py tests/unit/test_recommendation_ranking.py tests/unit/test_recommendation_service.py tests/unit/test_scoring_algorithms.py tests/api/test_scoring_api.py tests/integration/test_scoring.py -q
..\.venv\Scripts\python.exe -m pytest -q
```

Run the full suite with `DATABASE_URL` set to a migrated, isolated PostgreSQL/PostGIS test database. Some earlier integration tests write to the configured database's application tables within rollback transactions.

The scoring integration test uses rollback-isolated tables. It verifies that nearest-station evidence, aliases, rejected or restricted venues, absent coordinates and stale observations reach the correct API outcomes. The query-count test expects four SQL SELECTs in a search with one eligible venue and one station. It expects five in a wider search with five eligible venues, at limits of one and six. The fixture also verifies that the response limit comes after suitability evaluation and ranking.

The Stage 6.11.10 review traced one batched historical read and one aggregation per station and pollutant. The request path scores candidates before applying the result limit and reads stored evidence without making OpenAQ calls. In a read-only replay at `2026-11-29T07:35:00Z`, the New Delhi 5 km search had 255 eligible venues and the Faridabad 20 km search had 429. Both used five SELECTs at limits of one and ten. Observed end-to-end times ranged from 1.25 to 2.10 seconds across the four runs, including the remote database connection. These measurements support retaining the existing query flow.

The Stage 6 test files passed **51 tests** on recheck. The full regression suite passed **705 tests in 219.80 seconds**. The recheck also sampled 7,008 finite AQI points for monotonicity and verified coverage, conflicts and weighted means in 120 randomized cases against an independent minute-by-minute calculation. Alembic reports the existing head at `613f09a21d45`.

Read-only `EXPLAIN (ANALYZE, BUFFERS)` on the live dataset used the venue geography index for the 255-candidate, 5 km New Delhi query and its venue-to-station match. Those statements took about 1.7 ms and 30.1 ms of database execution time. The single-station history query used the sensor station index and the measurement uniqueness index. After the historical lookup correction, PostgreSQL used a backward sensor-period index scan to find the latest valid start and a bounded index scan to find the latest valid end. That lookup took 0.467 ms for the sampled station. These timings exclude network and API processing. [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html)

All three endpoints returned HTTP 200 when executed through Swagger UI in a headless browser against the live database in read-only transactions. The local smoke test used an ephemeral ES256 token and the production JWT verification dependency with a test JWKS cache.

| Live check | Result |
| --- | --- |
| New Delhi, 5 km, current | 255 eligible venues. `insufficient_evidence`, with an empty ranking. |
| Faridabad, 20 km, current | 429 eligible venues. `insufficient_evidence`, with an empty ranking. |
| Nehru Nagar station, historical `2026-11-29T07:35:00Z` | PM₂.₅ was available, and the station returned `insufficient_data` for overall AQI. |
| Nehru Nagar, 5 km, same historical instant | 307 eligible venues. Two scored provisional candidates were returned with `limit=2`. |

The isolated PostGIS fixtures also exercised a populated verified ranking, numeric overall AQI, and deterministic ties. See the [authenticated request examples](api.md#air-quality-scoring-and-venue-recommendations).

## Stage 6.12 live API checklist

Verified on 18 December 2026 against the development database in read-only transactions. Scripted browser interactions executed all three scoring routes through Swagger UI. The detailed checklist used HTTP requests against the same app. Both used the bearer-token verification dependency with an ephemeral ES256 key and a local JWKS cache.

The endpoints are relative to `/api/v1`. Historical requests use `as_of=2026-11-29T07:35:00Z` unless specified. Current-data requests use `as_of=2026-12-18T02:45:18.697Z`. The historical Nehru Nagar search uses `latitude=28.56789`, `longitude=77.250515`, `radius_m=5000` and `station_radius_m=5000`. Venue score requests omit the venue search radius.

| Database record | UUID |
| --- | --- |
| Nehru Nagar, Delhi - DPCC station | `8f9f1cfa-2d88-4b3b-8609-115876acfd43` |
| Mandir Marg, Delhi - DPCC station | `bd5b3c61-0896-4305-88fb-2c172844705a` |
| School Library | `de6c4a05-9e65-46a1-9633-18ab14c250eb` |
| Jayprakash Infotech | `d1d9ecb0-2240-46a9-a2d3-7e58eddc2eee` |
| First provisional venue in the historical replay | `0d6245dc-74b1-42b5-84ea-e08a72b107d8` |

| # | GET endpoint | Request parameters | Expected HTTP | Response inspected | Result |
| ---: | --- | --- | ---: | --- | --- |
| 1 | `/air-quality/stations/{id}/aqi` | Nehru Nagar station, historical time | 200 | PM₂.₅ in `averages` is available with at least 16 hours covered. `aqi.status=insufficient_data` and `aqi.index=null`. | Pass |
| 2 | `/air-quality/stations/{id}/aqi` | Nehru Nagar station, `as_of=2026-11-29T20:00:00Z` | 200 | Stale PM₂.₅ retains `latest_observation_at`. Overall AQI index is null. | Pass |
| 3 | `/air-quality/stations/{id}/aqi` | Mandir Marg station, captured current time | 200 | PM₂.₅ status is missing and concentration and overall AQI index are null. | Pass |
| 4 | `/venues/{id}/score` | School Library, `latitude=28.5851988`, `longitude=77.1539977`, historical time | 200 | `eligibility.status=excluded`, reason `restricted_access`, and null score. | Pass |
| 5 | `/venues/{id}/score` | Jayprakash Infotech, `latitude=28.6094967`, `longitude=77.2116967`, historical time | 200 | `eligibility.status=provisional` with `verification_pending` and `access_classification_unknown`. | Pass |
| 6 | `/recommendations` | `latitude=28.6139`, `longitude=77.2090`, `radius_m=5000`, `limit=2`, captured current time | 200 | `status=insufficient_evidence`, empty ranked groups and `unscored_count=255`. | Pass |
| 7 | `/recommendations` | Historical Nehru Nagar search, `limit=1` | 200 | `status=provisional_only` with a maximum of one result per group. | Pass |
| 8 | `/recommendations` | Same search, `limit=3` | 200 | The provisional group expands and the first result matches the `limit=1` response. | Pass |
| 9 | `/recommendations` | Repeat the historical search with `limit=1` | 200 | Venue IDs, ranks and scores match the first run. | Pass |
| 10 | `/venues/{id}/score` | First provisional venue, Nehru Nagar coordinates, historical time, `station_radius_m=5000` | 200 | Score and environmental factor match the ranked result. Confidence factors and outdoor limitations are present. | Pass |
| 11 | `/recommendations` | `latitude=0`, `longitude=0`, `radius_m=100`, historical time | 200 | `status=no_eligible_venues`, zero eligible venues and all result groups empty. | Pass |
| 12 | `/recommendations` | Nehru Nagar coordinates, historical time, `limit=0` | 422 | Validation detail identifies `limit`. | Pass |
| 13 | `/venues/not-a-uuid/score` | Nehru Nagar coordinates, historical time | 422 | Validation detail identifies `venue_id`. | Pass |
| 14 | `/air-quality/stations/00000000-0000-0000-0000-000000000000/aqi` | Historical time | 404 | Error detail identifies the missing station. | Pass |
| 15 | `/recommendations` | Nehru Nagar coordinates, historical time, with no bearer token | 401 | Endpoint requires authentication. | Pass |

The development database had valid raw or hourly readings for at most two pollutants per fixed station, so the live station checks exercised incomplete AQI. A controlled PostgreSQL integration case verified numeric overall AQI from three eligible pollutants. The upper-range eight-hour ozone and open-ended Severe policies remain documented under [implementation decisions](#implementation-decisions).
