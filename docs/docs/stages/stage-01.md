# Stage 1 — Database foundation

**Status / evidence:** Confirmed complete.

**Objective:** Establish durable relational and geospatial storage.

### Work and requirements
- Configure PostgreSQL/Supabase connection, engine and session lifecycle; enable PostGIS and confirm connection permissions.
- Establish declarative base, model registry, Alembic migrations and spatial index on venue geography POINT SRID 4326.
- Use UUID primary keys, timezone-aware timestamps, explicit constraints and transactional migrations. Validate migrations on disposable DB; never reset production.
- Review existing schema rather than replacing it; record actual Alembic head and migration history.

### Files and folders (reuse actual equivalents)
- `backend/app/db/session.py` — engine/session factory; inspect actual names.
- `backend/app/db/models/venues.py` — existing venue ORM.
- `backend/app/db/base.py` — proposed location for base if not already elsewhere.
- `backend/migrations/env.py`, `backend/migrations/versions/` — existing migration chain.
- `backend/tests/conftest.py` — existing savepoint-based integration fixture.

### Completion gate
Connection, CRUD, spatial storage, rollback and upgrade tests pass; PostGIS and indexes confirmed.

### Learning topics
ORM, transactions, SQL constraints, migrations, geography, spatial indexes.
