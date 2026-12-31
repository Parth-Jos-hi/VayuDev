# Database design

## Confirmed venue baseline
PostgreSQL with PostGIS geography POINT SRID 4326 and spatial index. Earlier migration IDs a825f777f059, d8f9e6aec627, ac6b7cb002c4; inspect actual head and models. Existing `venues` model reported fields:

| Fields | Type / contract |
|---|---|
| id | UUID PK, generated |
| osm_type, osm_id | Nullable text/type and bigint; pair present or absent; positive ID; unique pair; OSM source requires pair |
| source | Text, default unknown; OSM ingestion sets osm |
| name, address | Nullable text |
| category | Text constrained to school, hospital, clinic, community_centre, library, university, public_building |
| location | Geography POINT SRID4326, not null, GiST index |
| raw_access, opening_hours, fee, operator, website, phone, email, wheelchair | Nullable text |
| access_type | unknown, restricted, conditional, explicitly_permitted |
| verification_priority | low, medium, high |
| verification_status | pending, verified, rejected |
| public_access_verified, indoor_space_verified, air_conditioning_verified, emergency_access_verified | yes, no, unknown |
| last_verified, last_synced_at | Nullable timezone-aware timestamps |
| verification_source, verification_notes | Nullable text |
| created_at, updated_at | Server/default timestamps; update timestamp on changes |

CSV has 24 fields; mapping changes access→raw_access, access_classification→access_type, lat/lon→location. `address` not sourced by baseline CSV. Upsert unique constraint reported `uq_venues_osm_identity`. Refresh updates source-owned metadata and location, last_synced_at, updated_at; selected NULL metadata preserves existing non-null values; do not overwrite independent verification, ownership, priority or address. Preserve UUID. New shop category requires approved constraint migration (Stage 9).

## Test database validation record (2026-12-31)

The separately configured Supabase test project was confirmed distinct from
the earlier project and initially had no venue or station rows. PostGIS 3.3.7
was enabled and Alembic was advanced to head `613f09a21d45` under the user's
explicit testing authorization. The existing venue discovery/import job then
loaded 2,539 rows from the processed CSV; reconciliation reported 2,539
expected/stored, zero rejected, missing, unexpected, or mismatched rows, and
zero duplicate OSM identities. The source CSV was not changed. The station
and observation tables remain empty. Full evidence and performance results
are in [testing.md](testing.md).

## Proposed additive logical schema (not migration-ready SQL)
Inspect existing auth/owner models before introducing any table. All identifiers, constraints and on-delete policies must be agreed and mapped to actual models. UUID PK unless provider natural identity; timestamp columns timestamptz; explicit FK/index for common lookups; no destructive cascade on audit evidence by default.

| Table / domain | Key fields (proposed) | Constraints and indexes |
|---|---|---|
| users/profiles (existing) | id/auth subject, display_name, trusted role, timestamps | unique auth subject; role changes privileged; never store password/token |
| ownerships / claims | id, venue_id, user_id, status, reason, reviewed_by, reviewed_at, version | FK user/venue; approved relationship uniqueness per policy; pending duplicate guard; index status |
| venue_submissions | id, submitted_by, proposed fields, point, status, resulting_venue_id, version | FK author; status check; duplicate detection service; review transaction |
| evidence | id, uploader_id, venue_id or scoped request, storage_key, type, checksum, status, consent_at, expires_at | private object key unique; upload status; scope constraint; access audit |
| reviews | id, venue_id, author_id, rating, text, status, visit_signal_id, timestamps | rating range; uniqueness policy; index venue/status/created_at |
| visit_signals | id, user_id, venue_id, accuracy_m, outcome, occurred_at, expires_at | minimal derived evidence; optional short-lived precise coordinates only with approved purpose |
| verification_events | id, venue_id, attribute, outcome, evidence_id, reviewer_id, valid_until, created_at | append audit history; controlled enum; index venue/attribute/time |
| moderation_cases | id, target type/id or explicit FKs, status, assigned_to, version | target integrity; queue index status/time |
| audit_events | id, actor_id, action, target, reason, before/after safe metadata, created_at | append-only access; redact sensitive data; retention policy |
| trust_snapshots | id, venue_id, confidence, reasons, policy_version, computed_at | index venue/time; no sensitive raw features public |
| aq_stations | id, provider/source station key, name, location, active, provenance | unique provider+external key; geography GiST; physical station mapping when validated |
| aq_sensors | id, station_id, provider sensor key, pollutant, unit, observation_type | unique source sensor identity; pollutant/unit mapping |
| aq_observations | id, sensor_id, interval_start/end or observed_at, value, normalized_unit, original_value/unit, retrieved_at, quality flags, source record identity | idempotent source key; index sensor/time; finite validated values; preserve temporal resolution and revisions per policy |
| aq_ingestion_runs/checkpoints | id/source/scope, last_success, watermark, counts/status/error_code, started/finished | unique checkpoint scope; update only on successful write; job lock |
| aqi_results (optional) | station_id, time window, index value/category, method_version, eligibility flags | unique station/window/method; nullable if unavailable; provenance links |
| forecast_models (optional) | version, target, training cutoff, dataset hash, evaluation metrics, artifact reference, approval | unique model version; no untrusted artifact loads |
| forecasts | station_id, model_version, pollutant, issue_time, valid_time, value/unit, interval | unique station/model/issue/valid/target; valid_time after issue_time; index station/valid time |

```mermaid
erDiagram
  USER ||--o{ OWNERSHIP : claims
  VENUE ||--o{ OWNERSHIP : has
  USER ||--o{ VENUE_SUBMISSION : submits
  VENUE ||--o{ REVIEW : receives
  USER ||--o{ REVIEW : writes
  VENUE ||--o{ VERIFICATION_EVENT : evaluated
  EVIDENCE ||--o{ VERIFICATION_EVENT : supports
  VENUE ||--o{ TRUST_SNAPSHOT : scores
  AQ_STATION ||--o{ AQ_SENSOR : contains
  AQ_SENSOR ||--o{ AQ_OBSERVATION : reports
  AQ_STATION ||--o{ FORECAST : predicts
  FORECAST_MODEL ||--o{ FORECAST : generates
```

## Migration and transaction strategy
Review autogenerate output, use additive migrations, backfill safely before not-null/unique constraints, validate on staging snapshot/disposable DB; inspect spatial index and query plan. Transaction boundary belongs to service; external calls outside long transactions. Ingestion atomically upserts batches, checkpoints only after commit; approval/owner assignment/audit atomic. Race-sensitive decisions use version check or row lock. Define retention and anonymization before deleting user evidence; no production reset. Restore drill before irreversible migration. Do not add all proposed tables now: implement at their stage only.
