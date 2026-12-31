# Configuration and dependencies

The active settings are `backend/app/core/config.py`; the matching placeholders are in `backend/.env.example`. Keep real values in the ignored local `.env` or a deployment secret store. No actual `.env` values were read during this audit.

| Setting | Scope / purpose | Stage |
|---|---|---|
| DATABASE_URL | Required server-only PostgreSQL connection string | 1 |
| SUPABASE_URL | Required setting; current JWT verifier does not directly call this value | 2 |
| SUPABASE_JWT_ISSUER, SUPABASE_JWKS_URL | Required issuer and public signing-key discovery URL for ES256 bearer validation | 2 |
| VENUE_DATASET_PATH, VENUE_BATCH_SIZE | Job config if needed; current CLI default path and 500 batch | 3 |
| GEOSPATIAL_PAGE_SIZE, GEOSPATIAL_MAX_PAGE_SIZE, GEOSPATIAL_MAX_OFFSET and radius settings | Existing bounded catalog, nearby venue and station queries | 4/5 |
| SCORING_* and AIR_QUALITY_FRESHNESS_SECONDS | Existing deterministic scoring policy, coverage and freshness settings | 6 |
| VALHALLA_BASE_URL, VALHALLA_HTTP_TIMEOUT_SECONDS, VALHALLA_MAX_RETRIES, VALHALLA_MAX_REQUEST_BUDGET and ROUTING_* | Existing pedestrian route provider, bounded retries/sampling and route scoring | 7 |
| OPENAQ_API_KEY and OPENAQ_* | Existing OpenAQ client; key is required when making provider requests | Existing ingestion; Stage 8 review |
| LLM_API_KEY, LLM_BASE_URL, LLM_MODEL and LLM_* | Optional OpenAI-compatible service for `/api/v1/agent/chat`; route returns a clear unconfigured response without a key | 7 |
| CPCB_API_KEY / DATA_GOV_IN_API_KEY | Not present in settings or `.env.example`; proposed only if Stage 8 selects the OGD resource | 8 |
| OPENMETEO_* | No configuration/client implementation found; Stage 8 provider review only | 8 |
| AQ_INGEST_ENABLED, AQ_REFRESH_INTERVAL, AQ_REQUEST_BUDGET | Schedule only after measured quotas/freshness | 8 |
| AQI_METHOD_VERSION, AQ_STALE_POLICY | Verified methodology and source-specific policy | 8 |
| STORAGE_BUCKET, STORAGE credentials | Private server-side evidence access | 9/10 |
| TRUST_POLICY_VERSION, EVIDENCE_RETENTION_POLICY | Reviewed policy, no invented timeouts | 11 |
| FORECAST_ENABLED, FORECAST_MODEL_VERSION | Disabled unless approved model exists | 12 |
| PUBLIC_API_BASE_URL, PUBLIC_MAP configuration | Browser-safe only; map attribution | 13 |
| ENVIRONMENT, LOG_LEVEL | Runtime config; redaction | 0/14 |

Supabase bearer-token validation uses the configured public JWKS URL and does not need a Supabase API key in this backend code. `DATABASE_URL`, `SUPABASE_URL`, issuer, and JWKS URL are required settings. `OPENAQ_API_KEY` is needed for OpenAQ provider calls. `LLM_API_KEY` is optional until agent chat is expected to invoke an external LLM. Current Valhalla client uses no API key and defaults to a public demo endpoint; production suitability is unresolved. No CPCB key variable exists yet. Separate local/test/staging/production credentials, never log secrets, and mask any key passed in a URL.
