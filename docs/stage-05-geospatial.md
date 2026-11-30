# Stage 05 Geospatial Discovery and Air Quality Association

Stage 5 is complete. It adds nearby venue and fixed-station discovery, plus outdoor air-quality context for individual venues and venue search pages. The three bearer-authenticated endpoints read the Stage 3 venue records and Stage 4 observations through the existing PostgreSQL/PostGIS session. See the [API contracts and PowerShell examples](api.md#geospatial-discovery).

## Work already in the repository

| Stage | Baseline and reuse for Stage 5 |
| --- | --- |
| Research | The project brief records venue and air-quality feasibility studies and the decision to focus on Delhi and NCR. The venue dataset preserves unknown public access. |
| 0 | Initial project setup is in `9f49ac4`. The FastAPI application starts in `backend/app/main.py`. |
| 1 | The initial PostGIS venue migration is in `55ddd11`. Reuse `app/db/session.py`, the existing PostGIS extension and the Alembic chain under `backend/migrations`. |
| 2 | `4d6a19a` records the authentication and authorization milestone and 36 passing tests at that stage. Reuse `get_current_user` for the discovery endpoints, consistent with the existing air-quality reads. |
| 3 | Venue ingestion, verification and reconciliation are present through `8551d4c`. Stage 5 uses `app/db/models/venues.py` and the categories, access classifications and verification values from `app/schemas/venues.py`. |
| 4 | `3a7085b` records the reported results and documentation checklist in `stage_wise_resultss/stage_04.md`. Models in `app/db/models/air_quality.py` link stations to sensors and sensors to measurements. HTTP reads use `AirQualityReads` in `app/db/repositories/air_quality_reads.py`. Ingestion uses a different repository. `app/services/air_quality_reads.py` applies `air_quality_freshness_seconds` to valid completed observations. The six existing GET endpoints are mounted directly through `main.py` under `/api/v1/air-quality`. |

## Verified database baseline

The read-only audit reached PostgreSQL 17.12 with PostGIS 3.3.7 and Alembic revision `613f09a21d45`, which matches the repository head. Both location columns are `geography(Point,4326) NOT NULL`. All 2,539 venue points and all 82 station points were nonempty, in range and in SRID 4326. The station coordinates agreed with their stored latitude and longitude within 0.000001 degrees. Both location indexes were ready and valid.

`EXPLAIN (ANALYZE, BUFFERS)` on the implemented queries used `idx_venues_location` for the 20-row venue pages in New Delhi and Faridabad. The association query used `idx_air_quality_stations_location` for both pages. A Delhi station search filtered to PM2.5 used the station GiST index, and its observation query used `idx_air_quality_measurements_sensor_period`. The broad 25 km, 100-venue Delhi search used a sequential scan for its venue page. Its association query used a venue spatial index and took approximately 110 ms on the audit database server. These database timings exclude HTTP and network time. [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html)

The database contained 245 sensors and 21,427 valid measurements. At the audit snapshot, 28 stations had completed valid observations, zero had one within the configured one-hour freshness window, one station was flagged active, and zero sensors were flagged active. Stage 4 derives activity flags from freshness during ingestion. Stage 5 excludes mobile stations, exposes the stored activity flags, and computes observation freshness at read time so queries can retrieve usable historical observations.

## Implementation decisions

- `Settings` defines the radius defaults and limits, pagination bounds, and number of stations returned per venue. Query models validate finite WGS84 coordinates and reuse the existing venue and pollutant types. Venue results preserve both access classification and independent public access verification.
- The repositories construct bound points with `ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)` cast to geography. They use `ST_DWithin` for the radius filter and `ST_Distance` for ordering in metres, with a UUID tie-breaker before pagination. Casts to geometry apply to point extraction and empty-point checks. [PostGIS ST_MakePoint](https://postgis.net/docs/ST_MakePoint.html) · [PostGIS ST_DWithin](https://postgis.net/docs/ST_DWithin.html) · [PostGIS ST_Distance](https://postgis.net/docs/ST_Distance.html)
- Nearby station discovery applies a pollutant filter using sensor existence. The observation query selects the latest valid completed observation per station and pollutant, using measurement ID to break timestamp ties. The Stage 4 latest endpoint shares this selection and retains its response shape.
- The venue association query processes a page of venue IDs together. For each venue it keeps the closest fixed stations and one candidate with stored evidence per requested pollutant, preferring fresh evidence and then distance. The service fills each slot with the station that adds the most pollutant coverage, using fresh coverage and then distance to break ties. It sorts the selected stations by distance and reports the closest fixed station separately. Availability describes the returned selection, so the station cap, candidate shortlist and ingestion coverage can affect the result.
- Observation age uses `period_end` and a shared UTC read timestamp. The context exposes missing pollutants and distinguishes an unusable venue location, an empty station radius, absent observations, partial pollutant coverage, stale data and recent data. Association is computed on request from stored data without persisting station assignments.

## Backend entry points

| GET path under `/api/v1` | Purpose |
| --- | --- |
| `/venues/nearby` | Paginated venue discovery with distance ordering. An `include_air_quality` query flag attaches context to the venue page. |
| `/air-quality/stations/nearby` | Paginated fixed-station discovery with optional pollutant filtering and optional observations. Declare this route before `/stations/{station_id}`. |
| `/venues/{venue_id}/air-quality` | The same air-quality context for one venue, using its stored geography point. Return `404` for an unknown UUID and explicit availability for missing observations. |

Use the existing bearer-token dependency, a Pydantic query model per endpoint and FastAPI's normal validation responses. An empty search returns an empty page. Combined discovery reuses `/venues/nearby` and retains venues with no station association. [FastAPI query models](https://fastapi.tiangolo.com/tutorial/query-param-models/) · [FastAPI route order](https://fastapi.tiangolo.com/tutorial/path-params/#order-matters)

| Layer | Backend files |
| --- | --- |
| Configuration and contracts | `app/core/config.py`, `.env.example` and `app/schemas/geospatial.py` |
| Spatial data access | `app/db/repositories/spatial.py`, `app/db/repositories/venues.py` and `app/db/repositories/air_quality_reads.py` |
| Service workflows | `app/services/venue_service.py` and `app/services/air_quality_reads.py` |
| HTTP | `app/api/venues.py`, `app/api/air_quality.py` and `app/main.py` |
| Tests | `tests/unit/test_geospatial_schemas.py`, `tests/api/test_geospatial_api.py` and `tests/integration/test_geospatial.py` |

The implemented queries reuse the current ORM columns and indexes. Stage 6 can consume the venue, station, observation and coverage fields for AQI and suitability scoring. Stage 7 owns pollution-aware routing and Stage 11 owns recurring ingestion.

## Work tracker

All 12 substages are complete. Using the roadmap's workload estimates, overall project completion is approximately 38%. The weights below are percentages of Stage 5.

| Substage | Weight | Status and completion criterion |
| --- | ---: | --- |
| 5.1 Architecture review and plan | 4% | Complete. Existing components, data contracts and dependencies mapped. |
| 5.2 Spatial database audit | 7% | Complete. Live types, data, SRID, both indexes and representative query plans verified. |
| 5.3 Configuration and schemas | 7% | Complete. Validated settings bounds and typed query and response contracts. |
| 5.4 Spatial expressions | 5% | Complete. Bound WGS84 geography points and metre distances verified against PostGIS. |
| 5.5 Venue reads | 12% | Complete. Radius, venue filters, stable distance ordering and pagination. |
| 5.6 Station and observation reads | 11% | Complete. Radius, pollutant filtering, fixed stations and batched latest observations. |
| 5.7 Venue association | 14% | Complete. Bounded station selection and a fixed number of database queries per venue page. |
| 5.8 Availability and freshness | 8% | Complete. Availability and per-observation freshness verified across representative cases. |
| 5.9 Service workflows | 10% | Complete. Nearby venue and station reads, venue context and combined discovery. |
| 5.10 API routes | 9% | Complete. Three bearer-authenticated and documented endpoints. |
| 5.11 Tests and performance | 10% | Complete. Real PostGIS tests, query counts and representative execution plans. |
| 5.12 Final integration | 3% | Complete. All 654 tests passed, authenticated Delhi/NCR smoke tests passed, and API documentation is available. |

## Verification

From `D:\VayuDev\backend` in PowerShell, use the project virtual environment. The process-local `DEBUG` override avoids an inherited `DEBUG=release` value, which Pydantic rejects as a boolean.

```powershell
$env:DEBUG = 'false'
..\.venv\Scripts\python.exe -m alembic heads
..\.venv\Scripts\python.exe -m pytest tests/unit/test_geospatial_schemas.py tests/api/test_geospatial_api.py tests/integration/test_geospatial.py -q
..\.venv\Scripts\python.exe -m pytest -q
```

Authenticated FastAPI smoke requests used an ephemeral ES256 token and test JWKS data with the real JWT verification dependency and live, read-only PostGIS queries. New Delhi returned 20 venues within 5 km and Faridabad returned 20 within 20 km. The 40 venue contexts returned stored observations marked stale. Separate station searches returned stale, partial and missing-pollutant states in the live dataset, and the isolated fixture verified recent data. The combined query used three SQL statements for both 20- and 100-venue pages.

The full regression suite passed 654 tests in approximately 3 minutes and 15 seconds, including 41 Stage 5 tests.

To reproduce a venue index check in a PostgreSQL SQL client, use the following read-only query. Apply the same form to `air_quality_stations` and include `NOT is_mobile` for the station lookup.

```sql
WITH origin AS (
    SELECT ST_SetSRID(ST_MakePoint(77.2090, 28.6139), 4326)::geography AS point
)
SELECT v.id, ST_Distance(v.location, o.point) AS distance_m
FROM venues AS v CROSS JOIN origin AS o
WHERE ST_DWithin(v.location, o.point, 5000)
ORDER BY distance_m, v.id
LIMIT 20;
```

Prefix the query with `EXPLAIN (ANALYZE, BUFFERS)` to inspect the plan selected for the current dataset. The integration tests use isolated PostGIS tables and roll back their fixture records.
