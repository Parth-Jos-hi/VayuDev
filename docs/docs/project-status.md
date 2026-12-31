# Project status — implementation audit at 31 December 2026

| Stage | Implementation checkpoint | Evidence |
|---|---|---|
| 0 | Implemented | `backend/app/main.py`, `backend/pyproject.toml`, `backend/.env.example`; health endpoint is registered |
| 1 | Implemented; live DB verification not repeated | SQLAlchemy session/models and Alembic chain exist; do not infer deployed head from files alone |
| 2 | Implemented; live Supabase/JWKS validation not repeated | JWT verifier, current-user dependency, protected routes and auth tests exist |
| 3 | Implemented; ingestion not rerun | Venue reader, transformer, service, loader and jobs exist; original 2,539-row counts are a source baseline, not current DB counts |
| 4 | Core catalog API implemented in this change; tests written, not run | Public `GET /api/v1/venues` and `GET /api/v1/venues/{venue_id}` added; existing nearby/score/air-quality endpoints stay bearer-authenticated |
| 5 | Core geospatial implementation exists; manual query-plan/privacy checks remain | PostGIS nearby queries, bounded coordinate schemas and geospatial tests exist |
| 6 | Core scoring/recommendation implementation exists; policy approval and full regression remain to verify | Deterministic scoring, AQI, confidence and ranking services exist; research files retain important uncertainty limits |
| 7 | Core routing and agent implementation exists; live provider and pollution evidence validation remain open | Valhalla client, route exposure/ranking, authenticated agent tools and tests exist; Stage 7 note reports fresh PM2.5 route evidence was unavailable |
| 8–9 | Not implemented as stages in this task | Stage 8 provider pipeline and Stage 9 owner flows remain future work |
| 10–14 | Roadmap plans only | Do not infer implementation from stage documents |

## Validation status

No tests, live APIs, database commands, migrations, ingestion jobs or research experiments were executed for this update. The new Stage 4 catalog tests are written but unexecuted. `docs/stage-07-remaining-work.txt` records an earlier 841-test result; that is historical documentation, not a current pass result. The source tree and present API contracts were inspected read-only.

The prior status row calling Stage 4 “next” and Stage 7 an unrelated earlier branch was stale. The exact original roadmap is not recoverable from these files, so stage names follow the new reconstructed stage plans. Keep implementation, automated-test, manual/provider and release status separate.

## Stage update template
Stage/substage | date | changed files | actual tests & exit code | manual checks | unresolved blockers | decisions | completion estimate rationale | user confirmation. Do not mark expected results as actual. Do not overwrite old baseline when research changes without recording version.
