# Stage 3 — Venue data ingestion

**Status / evidence:** Confirmed complete by user.

**Objective:** Import 2,539 Delhi OSM candidate venues through a validated, repeatable ETL pipeline.

### Work and requirements
- 3.1 review dataset; 3.2 review model; 3.3 extend schema and constraints; 3.4 Pydantic normalization; 3.5 strict CSV reader; 3.6 transform to database records; 3.7 preparation service; 3.8 transactional batch upsert; 3.9 logging; 3.10 executable job; 3.11 database verification; 3.12 pipeline and record-level reconciliation.
- OSM identity is (osm_type, osm_id); same numeric ID across element types is valid. Non-OSM venue rows may have no OSM identity. Reject malformed structural CSV input; skip and count invalid/duplicate rows according to existing service policy.
- Use longitude-first WKT POINT and aware UTC sync timestamps; preserve ownership and verification fields during refresh, and preserve selected optional fields on incoming NULL. Default batch size 500; max 1000. No implicit deletion for missing rows.
- Baseline dataset all pending verification; never present it as a verified shelter list. Reconcile source identities, mapped attributes and coordinate tolerances.

### Files and folders (reuse actual equivalents)
- `data/processed/vayudev_master_facilities.csv` — canonical import path; confirm against actual repository (research directory also contained a copy).
- `backend/app/db/models/venues.py`, `backend/migrations/versions/` — venue fields and checks.
- `backend/app/schemas/venues.py` — VenueIngestionSchema.
- `backend/app/integrations/venue_dataset.py` — strict CSV reader.
- `backend/app/services/venue_transformer.py`, `venue_ingestion_service.py`, `venue_loader.py` — transformation, validation and transactional load.
- `backend/app/core/logging.py` — log configuration.
- `backend/app/jobs/discover_venues.py`, `verify_venues.py`, `reconcile_venues.py` — CLI, aggregate and record checks (last two paths from prior guidance; inspect actual files).
- `backend/tests/unit/test_discover_venues.py`, `test_ingestion_logging.py`, `backend/tests/integration/test_venues_db.py`, `test_venue_pipeline.py` — tests from prior stages; discover remaining actual files.

### Completion gate
User confirmed stage complete. Baseline 2,539, six batches at size 500, zero invalid/duplicates expected; re-run verification only when needed; do not assume latest output is available.

### Learning topics
ETL, strict CSV, Pydantic, composite unique keys, upsert, savepoints, CLI, reconciliation.
