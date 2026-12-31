# Configuration and dependencies

Names below are proposed mapping keys; inspect existing settings class and `.env.example` before adopting. No secrets in this package. Use actual dependency lock/manifest and only install new dependencies after necessity and compatibility checks.

| Setting | Scope / purpose | Stage |
|---|---|---|
| DATABASE_URL | Server-only DB connection | 1 |
| SUPABASE_URL, auth issuer/audience/JWKS configuration | Auth validation/public URL as appropriate; no server secret in client | 2 |
| VENUE_DATASET_PATH, VENUE_BATCH_SIZE | Job config if needed; current CLI default path and 500 batch | 3 |
| API_PREFIX, CORS_ALLOWED_ORIGINS | Existing router and frontend origins | 4/13 |
| NEARBY_MAX_RADIUS_M, NEARBY_MAX_LIMIT | Bounded queries, proposed policy | 5 |
| SCORING_POLICY_VERSION | Versioned weights and eligibility | 6 |
| ROUTING_PROVIDER, ROUTING_API_KEY | Provider disabled until selected; key server only | 7 |
| ROUTING_TIMEOUT_S, ROUTING_TOP_K, ROUTING_REQUEST_BUDGET | Bounded provider work; tune after tests | 7 |
| CPCB_API_KEY, CPCB_RESOURCE_ID | data.gov.in access; verify resource and query | 8 |
| OPENAQ_API_KEY, OPENMETEO_* | Provider config subject to access terms | 8 |
| AQ_INGEST_ENABLED, AQ_REFRESH_INTERVAL, AQ_REQUEST_BUDGET | Schedule only after measured quotas/freshness | 8 |
| AQI_METHOD_VERSION, AQ_STALE_POLICY | Verified methodology and source-specific policy | 8 |
| STORAGE_BUCKET, STORAGE credentials | Private server-side evidence access | 9/10 |
| TRUST_POLICY_VERSION, EVIDENCE_RETENTION_POLICY | Reviewed policy, no invented timeouts | 11 |
| FORECAST_ENABLED, FORECAST_MODEL_VERSION | Disabled unless approved model exists | 12 |
| PUBLIC_API_BASE_URL, PUBLIC_MAP configuration | Browser-safe only; map attribution | 13 |
| ENVIRONMENT, LOG_LEVEL | Runtime config; redaction | 0/14 |

Local/test/staging/prod separate values and DB/storage. Never paste actual API keys into prompts or logs. Mask request URLs if query API key is required. Rotate compromised keys. Fail startup only for essential configuration; optional provider unavailable has explicit status. No assumed exact external quotas, prices or version constraints.
