# Architecture and product decision log

| ID | Decision | State / rationale |
|---|---|---|
| D01 | Delhi-first OSM candidate import | Confirmed project baseline; not verified shelters |
| D02 | PostgreSQL/PostGIS, FastAPI, SQLAlchemy/Alembic/Pydantic | Confirmed existing stack |
| D03 | Composite OSM identity and nullable identity for non-OSM | Confirmed Stage 3 design; protect verification during refresh |
| D04 | Owner shop registration belongs to Stage 9 | User explicitly confirmed |
| D05 | Routing provider selection | Current code uses Valhalla pedestrian routing and defaults to a public demo endpoint. Production provider/availability approval remains open; the public endpoint has fair-use limits. |
| D06 | CPCB integration in Stage 8 | Confirmed intent; exact API/coverage/limits require validation |
| D07 | OpenAQ and Open-Meteo roles | Proposed based on research; do not assume approved live usage |
| D08 | Exact scoring weights, AQI methodology/severe and freshness policy | Current code has explicit weights and thresholds, but the approval/version record for weights was not found. Research leaves official AQI eligibility and some breakpoint conventions unresolved. Keep implementation unchanged pending owner policy signoff. |
| D09 | Owner shop category constraint change | Required decision before accepting new shop category; no silent coercion |
| D10 | Modular monolith with optional thin agents | Proposed architecture guardrail; reconcile existing agent layout |
| D11 | Trust thresholds and evidence retention | Open; synthetic research not production validation |
| D12 | Forecast model/horizon and release threshold | Open; evaluate baselines and coverage first |
| D13 | Frontend stack, map provider, production hosting | Open; inspect existing code and terms |
| D14 | Stage 4, 10–14 numbering | Reconstructed; original roadmap not accessible |
| D15 | Workload progress estimate | Updated audit estimates appear in the Stage 0–7 implementation handoff; estimates are not measured project telemetry. |

For new decisions record ID/date/context/options/decision/reason/evidence/consequences/owner/status. Do not silently revise existing project decisions.
