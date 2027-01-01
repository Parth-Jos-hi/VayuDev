# Project status ? validation checkpoint 31 December 2026

| Stage | Implementation checkpoint | Validation evidence |
|---|---|---|
| 0 | Implemented | FastAPI app and health endpoint load; local health smoke returned 200. |
| 1 | Implemented and validated on isolated test project | PostGIS 3.3.7; Alembic current and head `613f09a21d45`; project confirmed distinct from the earlier Supabase project. |
| 2 | Implemented; automated checks passed | JWT, permissions, auth API tests passed. Authenticated manual success calls still need a disposable user token (T12). |
| 3 | Implemented and data-loaded on test project | Existing venue import loaded 2,539 source rows; reconciliation reported zero rejects, missing, unexpected, mismatched rows, or duplicate OSM identities. |
| 4 | Catalog and detail implementation validated | API and integration regressions passed; public filters, pagination, search, UUID errors and private-field omission were smoke-checked. |
| 5 | Geospatial implementation validated on venue data | Automated regressions passed; populated venue GiST plans and nearest-order comparison checked. AQ station spatial performance remains unverified because no station rows exist. |
| 6 | Deterministic scoring implementation validated; policy sign-off open | Unit/integration/API regressions passed. Empty AQ tables produce `insufficient_evidence`. Existing weights remain unchanged; owner approval/version is not recorded. |
| 7 | Routing and agent implementation validated; live exposure gate open | Automated regressions passed and one Valhalla route plus one minimal LLM request succeeded. These are connectivity checks only. Live pollution-aware ranking remains deferred until Stage 8 ingestion. |
| 8 | Historical and bounded live validation passed | Live OpenAQ evidence scored 219 nearby candidates and covered three live Valhalla alternatives. Broader provider reliability and policy dependencies remain documented in stages/stage-08.md. |
| 9?14 | Roadmap plans only | Do not infer implementation from stage documents. |

## Validation summary

On 31 December 2026, 864 tests were collected and passed: 696 unit, 76 API/health, and 92 integration. The dedicated test project was migrated to head and populated by the existing venue job. The source CSV was not modified. A local API smoke pass checked public behavior and expected no-token 401 responses. No authenticated manual success flow was possible because no disposable-user token was configured locally.

Venue queries used the spatial GiST index. Catalog/search/nearby timing measurements were made across the remote session pooler and include connection/network overhead; they are observations, not production latency targets. The AQ station table is empty, so AQ spatial plans and live route-exposure ranking lack representative observations. OpenAQ, Valhalla and the LLM each had one low-volume successful smoke request; this is not provider reliability qualification. The public Valhalla demo remains unsuitable as a production commitment.

## Remaining Stage 0?7 gates

- T12: provide a disposable Supabase user's short-lived token locally as `VAYUDEV_TEST_TOKEN`; never paste it into chat or docs.
- T13: load a permitted representative AQ station fixture through the existing ingestion path, then validate station spatial plans and API behavior. Do not fabricate live data.
- T14: complete provider-specific terms, rate, error/retry, service suitability and operational qualification. Add a Valhalla client identity header before any deployed end-user use of its public demo, or select a suitable endpoint.
- T15: recover or explicitly approve/version the scoring policy and resolve official AQI eligibility methodology. No scoring weights were changed.
- T16: maintain the Stage 8 handoff. Live pollution-aware route ranking is deferred until Stage 8 validates fresh, spatially relevant PM2.5 observations.

The detailed evidence and fixed 17-check roadmap are in [testing.md](testing.md).
