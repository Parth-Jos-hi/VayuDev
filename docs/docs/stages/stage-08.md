# Stage 8 — Air quality agent and data pipeline

**Status:** Historical replay and one live Delhi scenario passed. Broader provider reliability remains open.

**Verification on 2027-01-01:** The archived replay and full backend suite were
run again successfully. The replay accepted 4,339 distinct historical
intervals, repeated upserts changed zero rows, and the backend suite passed
all 869 tests. The replay remains rollback-only and does not establish live
provider freshness or production route qualification.

## 8.0 Prerequisites and repository audit

No additional credential is required to begin the Stage 8 OpenAQ path. The local
environment has the existing `OPENAQ_API_KEY`, required database/Supabase
settings, an optional `LLM_API_KEY`, and a configured `CPCB_API_KEY`. Credential values were kept out of reports. The application consumes OpenAQ, but has no CPCB
client or CPCB setting; the CPCB variable is not currently used. No paid plan
or new account is required for the selected OpenAQ development path. The
optional LLM is not needed for ingestion, and no LLM requests are part of this
work. Database integration tests must continue to use the isolated test
project; no production writes or continuous jobs are authorized.

| Provider | Credential / current configuration | Stage 8 role and qualification |
|---|---|---|
| OpenAQ | `OPENAQ_API_KEY` exists and is consumed by `OpenAQClient`; existing free access. Official docs list 60 requests/minute and 2,000/hour. The configured client pace is lower at 40/minute. | Selected observational source for reuse of the existing station/sensor pipeline. A one-page request on 2027-01-01 authenticated, but returned no hourly records for the 24-hour query window on sensor 12235312. Current freshness/coverage is therefore not established. |
| CPCB / data.gov.in | `CPCB_API_KEY` exists locally, but is not consumed by application configuration. A personal key requires portal login. The sample key is capped at 10 records/response and the resource limit parameter is capped at 1,000; personal-key quota/rate limits and billing are not specified in the inspected contract. | Not selected for scoring or routing yet. Existing research leaves the `avg_value` unit, interval, timestamp timezone, quality rules, and refresh cadence unresolved. The API contract labels the resource as real-time AQI, but its per-pollutant min/max/average fields cannot be treated as concentration data without confirmation. No additional key is needed merely to continue the OpenAQ work. |
| Open-Meteo | No key is required for its free/open-access API; free use is non-commercial and capped at 600 requests/minute, 5,000/hour, 10,000/day and 300,000/month. Paid customer plans provide commercial licensing and a key. | Not selected as measured evidence. Its air-quality API provides modeled hourly pollutant data and forecasts; any future use must stay labeled as modeled and supplementary. |
| Supabase | Existing `DATABASE_URL`, URL, JWT issuer, and JWKS settings are present. No extra API key is required by the current JWT verification path. | Existing isolated test database and authentication infrastructure only. No production database write is part of this checkpoint. |
| Valhalla | No API key required by the current public-demo client. | Routing provider, not an air-quality data source. Public demo is fair-use, not production-qualified; maintainers ask deployed end-user apps to identify themselves with `X-Client-Id` and notify them. |
| OpenAI-compatible LLM | Existing `LLM_API_KEY`; no new credential is required. API usage can be billed and account limits vary. | Optional Stage 7 agent chat only. Not needed for Stage 8 ingestion; no LLM call was made. |

Official references checked 2027-01-01: [OpenAQ API keys](https://docs.openaq.org/using-the-api/api-key), [OpenAQ rate limits](https://docs.openaq.org/using-the-api/rate-limits), [data.gov.in API help](https://data.gov.in/help), [CPCB resource catalog](https://data.gov.in/resource/real-time-air-quality-index-various-locations), [CPCB resource Swagger](https://api.data.gov.in/swagger/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69), [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api), [Open-Meteo pricing](https://open-meteo.com/en/pricing), [Supabase Postgres connections](https://supabase.com/docs/guides/database/connecting-to-postgres), [Valhalla public demo guidance](https://valhalla.github.io/valhalla/start/introduction/), and [OpenAI API keys](https://developers.openai.com/api/docs/guides/api-keys).

The local `.env` was not modified. Python dotenv reported one unparsable
non-assignment line (line 52); its contents were not inspected. The existing
OpenAQ setting loaded successfully. The line should be reviewed locally before
depending on any setting that may have been intended there.

### 8.1 Existing pipeline and research reconciliation

The existing OpenAQ path already implements station discovery, stable
provider-specific station/sensor IDs, pollutant/unit normalization, UTC
interval validation, quality screening, transactional upserts, unique
observation identity, sensor watermarks, overlap windows, retry budgets,
ingestion run records, freshness reporting, protected air-quality APIs,
scoring integration, and route exposure integration. These components are
being reused; no duplicate pipeline is planned.

Research artifacts reviewed include endpoint and provenance results, PM
temporal coverage, incremental/deduplicated ingestion, simulated retry and
failure recovery, schedule/request-budget simulations, spatial coverage D1,
AQI eligibility and breakpoint summaries, and CPCB API research. The prior
results are historical/simulated where noted; they do not establish current
freshness or production qualification. Existing AQI reports explicitly leave
official eligibility, severe-range numeric interpolation, rounding, and ozone
rolling-window rules unresolved. Existing venue scores and route exposure
remain insufficient when qualified observations are absent.

### 8.2 Provider qualification checkpoint

The single bounded live OpenAQ query returned HTTP-successful JSON but zero
hourly records for the requested 24-hour period. It did not write to the
database. This is a failed freshness/coverage check for that sensor, not proof
that OpenAQ has no usable Delhi data. The live follow-up below found qualified observations at a different sensor.
No CPCB personal-key request was made. Provider research does not establish
that CPCB `avg_value` is a concentration or a defined averaging interval, and
no new CPCB mapping will be inferred from it.

One location page returned 100 Delhi-bounds locations and 98 listed a PM2.5 sensor. Seven location-level update timestamps were recent. The earlier latest-row check did not join sensor IDs to sensor metadata, so its pollutant count is inconclusive. Direct hourly queries for the historical research sensor and 11 additional selected PM2.5 sensors returned zero rows in the requested 24-hour windows. The approved historical replay below uses recorded intervals from a different date.
## Stage 8 historical acceptance and Stage 9 handoff

**READY WITH DOCUMENTED DEPENDENCIES.** The approved historical workflow is operational. The live follow-up below closes the Stage 7 gate for the tested route pair and timestamp.

| Substage | Result |
|---|---|
| 8.0 | Existing credentials support the replay. Manual protected HTTP success flows require a disposable test-user token. |
| 8.1 | Reused the research archive, existing venue catalog and saved route geometries. |
| 8.2 | OpenAQ supplies measured historical intervals. Prior latest-page checks relied on parameter names on rows keyed by sensor ID and cannot establish PM2.5 absence. |
| 8.3 | OpenAQ selected. Open-Meteo is modeled. |
| 8.4 | CPCB ingestion deferred until the snapshot unit, averaging interval and timestamp meaning are established. |
| 8.5 | Joined 49 OpenAQ sensors to 25 fixed monitoring stations using archived IDs and coordinates. |
| 8.6 | Retained raw periods and units. Future intervals, explicit provider flags and malformed flag metadata are rejected. |
| 8.7 | Transactional replay accepted and inserted 4,339 distinct intervals, zero excluded within the selected window. Repeating the load changed zero rows. Existing schema reused. |
| 8.8 | Replay preserves original timestamps. Existing incremental sync retains per-sensor checkpoints. |
| 8.9 | Bounded jobs and scheduling instructions below. Partial discovery failures now mark the run partial. |
| 8.10 | AQI responses identify the provisional methodology. Existing weights await owner approval. |
| 8.11 | PostGIS found three fixed stations within 5 km using idx_air_quality_stations_location. EXPLAIN ANALYZE took 132.447 ms in the replay schema. |
| 8.12 | Fixed and exercised the get_station_aqi callback. The PM-only archive produced insufficient_data for overall AQI. |
| 8.13 | All 273 eligible nearby venues scored historically. The ten returned provisional candidates had low confidence. At current time all 273 were unscored. |
| 8.14 | Compared three saved walking alternatives with 100% estimated duration coverage. The live follow-up below also verified ranking for this route pair. |
| 8.15 | See testing.md for automated regression evidence. |
| 8.16 | Historical workflow reproducible using the commands below. |

### Route and recommendation evidence

The replay uses the UTC day ending 2026-11-14 00:00 UTC. The latest accepted interval ends at that instant. Inputs are research/pm_consistency_measurements.csv, delhi_filtered_stations.csv and vayudev_alternative_routes.html. The latter contains Valhalla pedestrian paths from General Library to Dr. Krishan Gola. Venue search is centered at the route origin. All routes had medium confidence and the same estimated 168.51 µg/m³ outdoor PM2.5. Route 1 won the concentration tie on travel time.

| Route | Distance | Time | Sample points | Exposure proxy (µg·s/m³) |
|---|---:|---:|---:|---:|
| 1 | 1.28 km | 15.78 min | 14 | 159,546 |
| 2 | 1.43 km | 17.53 min | 16 | 177,240 |
| 3 | 1.72 km | 20.87 min | 19 | 211,009 |

Sampling curves shortens the straight segments between samples. Exposure now allocates time using the sum of sampled lengths so the durations sum to the provider trip time. The proxy represents historical outdoor concentration times travel time.

### Reproduction and operations

From the root, use the isolated test database with its existing venue catalog. The replay creates a temporary working schema in a transaction, reports JSON and rolls back. No provider key is used by the replay.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m app.jobs.replay_air_quality
..\.venv\Scripts\python.exe -m pytest tests -q
```

For approved live refreshes, these existing commands synchronize stations and sensors, backfill an exclusive UTC date range, advance checkpoints and inspect freshness and run failures.

```powershell
..\.venv\Scripts\python.exe -m app.jobs.sync_air_quality --job-type discovery --request-budget 20
..\.venv\Scripts\python.exe -m app.jobs.sync_air_quality --job-type backfill --start 2026-11-13 --end 2026-11-14 --pollutants pm25 --station-limit 1 --request-budget 20
..\.venv\Scripts\python.exe -m app.jobs.sync_air_quality --job-type incremental --request-budget 20
..\.venv\Scripts\python.exe -m app.jobs.sync_air_quality --job-type report
```

For approved scheduling, run the incremental command from the backend working directory in Task Scheduler with “Do not start a new instance”. Select cadence from measured publication intervals and budget across all users of the same key. Disable the task to stop future runs. Ctrl+C interrupts a foreground job.

### Implemented temporal validation correction

`backend/app/ingestion/air_quality/validator.py` now rejects any observation
whose `period_end` is later than the timezone-normalized validation time, with
reason `future_observation`. Previously, age was clamped to zero and the record
could be accepted as fresh even though it was future-dated. The existing UTC
contract makes the check deterministic; historical backfills remain accepted
and are separately marked stale by freshness policy. Regression coverage was
added to `backend/tests/unit/test_air_quality_validator.py`.

### Remaining blockers and guardrails

- Find a PM2.5 sensor with a valid observation inside the existing one-hour freshness window and enough temporal coverage for the current recommendation policy. Do not broaden station radii or reduce freshness/coverage thresholds to manufacture eligibility.
- Confirm whether CPCB/data.gov.in can authoritatively document `avg_value` units, time interval, timestamp timezone, refresh cadence, quality control and personal-key limits. Until then, keep it out of normalized concentration history, venue scores and route exposure.
- Keep modeled Open-Meteo values distinct from measured OpenAQ/CPCB values. Do not convert model output to station observations.
- Reconcile the existing provisional Indian AQI outputs against official eligibility, pollutant coverage, rounding, decimal boundaries, ozone rolling windows and severe-range behavior. Preserve current policy until its unresolved rules are verified and versioned.
- Repeat the live route check across other times and station coverage before making broad availability claims.
- Authenticated manual API success flows still depend on a disposable Supabase user's short-lived `VAYUDEV_TEST_TOKEN`; this is not required for the automated regression suite or current read-only audit.

### Existing implementation to reuse

- Provider client: `backend/app/clients/openaq.py`; shared retries, request budgets and rate pacing: `backend/app/clients/base.py`.
- Configuration: `backend/app/core/config.py`; local variable names and placeholders: `backend/.env.example`.
- Discovery, normalization, validation and incremental windows: `backend/app/ingestion/air_quality/`.
- Transactional orchestration and command-line job: `backend/app/services/air_quality_service.py` and `backend/app/jobs/sync_air_quality.py`.
- Existing station, sensor, measurement and run models/repositories: `backend/app/db/models/air_quality.py` and `backend/app/db/repositories/air_quality.py`.
- Existing protected read APIs, scoring, route exposure and agent tools remain in their current modules. No new model, migration, provider client or scheduler is justified by this checkpoint.
- Existing relevant tests are in `backend/tests/unit/`, `backend/tests/integration/` and `backend/tests/api/`; they were reused for this checkpoint rather than duplicated.

### Learning resources

- [OpenAQ dates, datetimes and timezones](https://docs.openaq.org/using-the-api/dates-datetimes-and-timezones), [pagination](https://docs.openaq.org/using-the-api/pagination), and [rate limits](https://docs.openaq.org/using-the-api/rate-limits).
- [Pydantic models and validation](https://docs.pydantic.dev/latest/concepts/models/) and [validators](https://docs.pydantic.dev/latest/concepts/validators/).
- [SQLAlchemy transactions](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html), [PostgreSQL constraints](https://www.postgresql.org/docs/current/ddl-constraints.html), and [PostGIS spatial indexes](https://postgis.net/workshops/postgis-intro/indexing.html).
- [CPCB National AQI document](https://cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvQWJvdXRfQVFJLnBkZg%3D%3D) and [data.gov.in resource contract](https://api.data.gov.in/swagger/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69).
- [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) and [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/).

## Handoff files and validation boundaries

| Files relative to the project root | Change and verification |
|---|---|
| backend/app/jobs/replay_air_quality.py (new) | Reads the archived CSV and saved route map. AS_OF is an aware UTC datetime. The existing sync job accepts provider responses and has no archive reader. The replay uses the existing validators, repositories, recommendation service, agent registry and routing functions. |
| docs/stage-08-historical-results.json (new) | Reproducible run output including station plan, observation counts, candidate counts, returned confidence and route proxies. |
| backend/app/ingestion/air_quality/normalizer.py and validator.py | Screen OpenAQ flagInfo.hasFlags and compare period_end to the validation instant. |
| backend/app/jobs/sync_air_quality.py | Include per-station provider errors in the final discovery status. |
| backend/app/agents/tool_registry.py and backend/app/schemas/scoring.py | Forward historical as_of to the station AQI service and label the calculation provisional. |
| backend/app/services/routing/exposure.py | Normalize segment duration against sampled geometry length. |
| backend/tests/unit/test_air_quality_normalizer.py, test_air_quality_validator.py, test_agent_registry.py and test_route_exposure.py | Cover flagged records, future timestamps, tool delegation and total duration on curved routes. |
| docs/docs/stages/stage-08.md, docs/docs/project-status.md, docs/docs/research/scoring.md and docs/docs/testing.md | Provider evidence, replay operations, verified scoring rules and regression evidence. |

The archived scenario uses the original study data and one central Delhi origin. The candidate venues are provisional. Ten returned venue confidence scores were low. Coverage of the saved paths reflects station proximity and observation time. No personal exposure or indoor measurements were available. The station plan is a single development measurement. The database schema and migrations stay at the previously documented revision; the replay does not query or modify Alembic history. Run counters for a scheduled live feed cannot be inferred from replay row counts.

The historical and single-snapshot live acceptance scopes are complete. Sustained provider reliability, paid-plan suitability, authenticated manual success calls, continuous collection and formal scoring policy approval remain open. Whole-project percentage has no approved workload denominator. Stage 9 owner management can proceed independently.

## Live follow-up on 1 January 2027

At 15:01:22 UTC, OpenAQ station 8118 and sensor 23534 provided 23 valid
hourly PM2.5 intervals. The newest ended at 14:30 UTC. After clipping to
the scoring window, 22.48 hours (93.65%) were covered. A repeat read at
15:02 UTC found 21 one-hour steps and one two-hour gap between interval
ends. This measures reporting intervals within one window. Publication lag
and reliability across days and stations need a longer observation period.

The existing recommendation service scored 219 of 273 eligible venues as
provisional. Valhalla returned three pedestrian alternatives between
General Library and Dr. Krishan Gola. Each had 100% duration coverage,
medium model confidence and the same 180.63 µg/m³ outdoor PM2.5 estimate
using one station. The selected route won on travel time after the
concentration tie.

| Rank | Distance | Duration | Exposure proxy (µg·s/m³) |
|---|---:|---:|---:|
| 1 | 1,282 m | 946.637 s | 170,988 |
| 2 | 1,432 m | 1,051.569 s | 189,941 |
| 3 | 1,718 m | 1,252.327 s | 226,204 |

[Live qualification results](../../stage-08-live-results.json) include
the decoded geometries, segment coverage, station window and ranking.
Run the same check from the backend directory against the isolated test
database. This mode verifies location and sensor metadata, uses at most
five OpenAQ requests without retries, and calls Valhalla only when PM2.5
qualifies. The temporary schema rolls back on exit.

```powershell
..\.venv\Scripts\python.exe -m app.jobs.replay_air_quality --live-sensor 8118 23534
```

CPCB's [resource catalog](https://data.gov.in/resource/real-time-air-quality-index-various-locations)
describes hourly granularity. The [API contract](https://api.data.gov.in/swagger/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69)
still leaves the exact averaging window, units, timestamp timezone and
personal key limits open. AQI stays provisional pending official calculator
parity and policy sign-off. The official three-pollutant rule, PM requirement,
averaging periods and 16-hour minimum are already documented in the
[methodology](https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf).


### Second-day OpenAQ check on 2 January 2027

The bounded follow-up used seven read-only requests at 04:13 UTC. It
checked the six most recently updated fixed PM2.5 locations on the first
Delhi-bounds listing page. Sensor 23534 at location 8118 again qualified
with 23 valid intervals, 92.82% coverage and a latest period ending at
03:30 UTC. The other five were stale, with only 6 or 7 covered hours.
This confirms repeat availability for the tested monitor and shows uneven
availability across the sampled stations. It does not estimate long-term
publication reliability. The per-sensor results are in the
[Stage 8 status report](../../stage-08-status.txt).

[CPCB lists a manual AQI calculator](https://app.cpcbccr.com/ccr_docs).
Its workbook links returned HTML or refused the download during the check.
The repository keeps the provisional methodology until calculator parity
can be verified. The owner decision on scoring weights and the disposable
token for manual authenticated requests remain separate dependencies.
