# Stage 5 — Geospatial engine

**Status / evidence:** Stage name supported by prior discussions.

**Objective:** Find candidate venues near a user and compute geodesic distances in meters.

### Work and requirements
- 5.1 validate latitude [-90,90], longitude [-180,180], finite numbers, radius and maximum results; 5.2 implement geography point construction (longitude first) and ST_DWithin radius filter using GiST index.
- 5.3 calculate ST_Distance on geography, order by distance and UUID tie-breaker; 5.4 combine venue filters with nearby query and enforce bounds; do not confuse straight-line and route distance.
- 5.5 expose nearby endpoint before dynamic ID route; consider bounding-box only if frontend requires it. Avoid retaining precise user location by default.
- 5.6 verify known distances, boundary cases, same point, empty results, invalid input and query plans on representative data; do not fetch every venue and filter in Python.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/geospatial.py` — coordinate/radius contract.
- `backend/app/services/geospatial_service.py` — PostGIS query functions.
- `backend/app/api/routes/venues.py` — nearby endpoint; reuse catalog filters.
- `backend/app/db/models/venues.py` — existing geography index; migration only if demonstrated missing.
- `backend/tests/unit/test_geospatial_schemas.py`, `backend/tests/integration/test_geospatial.py`, `backend/tests/api/test_nearby_venues.py`.

### Completion gate
Radius and ordering correct; query uses spatial filtering; invalid/oversized requests rejected; location privacy documented.

### Learning topics
Geodesic vs planar distance, SRID, GiST, ST_DWithin, ST_Distance, EXPLAIN.
