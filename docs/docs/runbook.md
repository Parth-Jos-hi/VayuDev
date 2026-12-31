# Operations runbook

## Incident handling
Identify scope, capture request/run IDs and safe timestamps, avoid logging secrets. Distinguish core catalog DB issue from optional integration. If external provider fails, mark unavailable or stale, preserve verified last good records, avoid retry storms. Communicate status and limitations. Record resolution, root cause and follow-up.

| Symptom | Check | Action |
|---|---|---|
| Venue count mismatch | active DB, dataset path/hash, ingestion counts, OSM source | Read-only verify/reconcile; inspect rejects; do not blindly truncate or reimport |
| DB connection/pool failures | connection limits, health, credentials, migration head | stop nonessential jobs, recover DB, check credentials safely |
| Routing unavailable | quota, response schema, coverage, timeouts | degrade ETA/geometry, preserve geodesic search; manual provider test |
| AQ feed stale | last success, source timestamps, quota, checkpoint | backoff; recover overlapping window with dedup; never fabricate values |
| AQI anomaly | methodology version, units, window/coverage, source changes | quarantine suspect data, mark partial/unavailable, correct via versioned policy |
| Duplicate owner/claim | case version, existing ownership and audit | pause conflicting approval, review manually; no direct DB overwrite |
| Evidence leak | storage policy, signed URL logs, affected objects | revoke access/URLs, rotate secrets, assess incident and notification duties |
| Forecast stale/drift | model approval, input coverage, issue time | disable forecast; show observations separately; re-evaluate |

## Recovery checklist
Verify backup integrity and restore to isolated environment; compare schema/row counts and key integrity; check application version compatibility; restore production only through authorized plan. Test incident workflow, document RPO/RTO targets after infrastructure selection. Scheduled job retry must not skip uncommitted data. Review monitoring and data retention regularly.
