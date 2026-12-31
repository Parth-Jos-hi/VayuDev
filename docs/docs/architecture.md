# Architecture

## Approach
Modular monolith first: FastAPI routers → Pydantic contracts → domain services → SQLAlchemy/PostGIS or external adapters. Jobs reuse the same services outside HTTP. Do not introduce microservices, distributed queues, vector databases or LLM orchestration without demonstrated requirements. Existing agent boundaries can be thin deterministic orchestration; no model hallucination in ranking/AQI/routing.

```mermaid
flowchart TD
  U[Web user / owner / admin] --> UI[Frontend]
  UI --> API[FastAPI API / auth dependencies]
  UI --> AUTH[Supabase Auth]
  API --> CAT[Catalog and geospatial]
  API --> REC[Recommendation and scoring]
  REC --> CAT
  REC --> RT[Routing service]
  REC --> AQ[Air quality context]
  API --> OWN[Owner / review / verification / moderation]
  API --> FC[Forecast serving]
  CAT --> DB[(PostgreSQL / PostGIS)]
  AQ --> DB
  OWN --> DB
  FC --> DB
  RT --> RP[Approved routing provider]
  OWN --> OBJ[Private evidence storage]
  J[CLI / scheduled jobs] --> DB
  J --> P[CPCB / OpenAQ / Open-Meteo adapters]
  J --> ML[Validated forecast pipeline]
  P --> DB
  ML --> DB
```

## Boundaries
| Layer | Responsibility | Must not do |
|---|---|---|
| API | Auth dependencies, validation, status codes, response models | Direct provider parsing or multi-step domain logic |
| Services | Domain policy, transaction boundaries, orchestration | Depend on HTTP response objects |
| Integrations | External HTTP/storage/CSV translation, timeouts and errors | Decide trust or recommend unsafe access |
| DB | Constraints, storage, spatial query, atomicity | Store secrets or raw unnecessary location trails |
| Jobs | Scheduling/CLI, logs, exit codes, retry control | Duplicate services or bypass authorization policy |
| ML | Offline evaluation/model lineage; validated inference | Mix future data into training features |
| Frontend | Accessible presentation and consent, API use | Treat UI visibility as authorization |

## Request flows
Discovery: validate coordinates/radius → indexed PostGIS search → eligibility → score → optional route and AQ context with bounded work → response including reasons, confidence and statuses. Optional integrations fail independently; no external HTTP within an open long-lived DB transaction.
Ingestion: provider adapter → raw metadata + normalized observation → validation/dedup → transaction write → checkpoint → last-success metrics. Use overlap to recover late arrivals; store source time separately from fetched time.
Owner: authenticated submission → duplicate/evidence check → pending state → admin decision transaction → scoped owner relationship → allowed changes → re-verification as needed. Evidence stays private; signed links short-lived.
Forecast: approved data snapshot → chronological evaluation → approved artifact/version → prediction job → forecast table/API; serve unavailable if no valid model.

## Architecture decisions and constraints
- Use WGS84 geography point for distances, longitude first in WKT/GeoJSON; API named lat/lon fields.
- DB owns identity uniqueness and state invariants; services own policy; migration review mandatory.
- Use UTC aware storage; display local time with timezone; preserve source temporal semantics.
- Prefer bounded cache only when measurement shows need; cache key includes provider, mode, inputs and policy version; avoid caching private payloads across users.
- Stage 7 failure does not block Stage 8 ingestion. Stage 12 depends on validated Stage 8 data. Stage 9/10/11 extend verification without rewriting ETL.
- Trust, AQ confidence, score and verified access are separate dimensions.
