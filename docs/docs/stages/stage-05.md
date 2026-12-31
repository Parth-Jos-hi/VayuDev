# Stage 5 — Geospatial engine

**Status / evidence (2026-12-31):** Geospatial unit/integration/API regressions passed. With the 2,539-row venue dataset, representative `EXPLAIN (ANALYZE, BUFFERS)` queries used the venue GiST index; radius and category filters returned expected data, and top-20 ordering matched an independent haversine comparison within 5.646 m. The AQ station table remains empty, so representative station performance is not established.

**Objective:** Find candidate venues near a user and compute geodesic distances in meters.

### Work and requirements
- 5.1 validate latitude [-90,90], longitude [-180,180], finite numbers, radius and maximum results; 5.2 implement geography point construction (longitude first) and ST_DWithin radius filter using GiST index.
- 5.3 calculate ST_Distance on geography, order by distance and UUID tie-breaker; 5.4 combine venue filters with nearby query and enforce bounds; do not confuse straight-line and route distance.
- 5.5 expose nearby endpoint before dynamic ID route; consider bounding-box only if frontend requires it. Avoid retaining precise user location by default.
- 5.6 verify known distances, boundary cases, same point, empty results, invalid input and query plans on representative data; do not fetch every venue and filter in Python.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/geospatial.py` — coordinate/radius contract.
- `backend/app/db/repositories/spatial.py` and `backend/app/db/repositories/venues.py` — PostGIS query functions.
- `backend/app/services/venue_service.py` and `backend/app/api/venues.py` — nearby endpoint and service; catalog filters are separate from radius filters.
- `backend/app/db/models/venues.py` — existing geography index; migration only if demonstrated missing.
- `backend/tests/unit/test_geospatial_schemas.py`, `backend/tests/integration/test_geospatial.py`, `backend/tests/api/test_geospatial_api.py`.

### Completion gate
Implementation includes bounded WGS84 input, `ST_DWithin`, distance ordering with UUID tie-break, and response limits. Re-run tests and read-only representative `EXPLAIN (ANALYZE, BUFFERS)` before claiming current query-plan performance. The application code does not log request coordinates in inspected application-level paths. The local smoke server disabled access logging; deployment/proxy access-log redaction remains to be confirmed.

### Learning topics
Geodesic vs planar distance, SRID, GiST, ST_DWithin, ST_Distance, EXPLAIN.
