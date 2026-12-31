# Use cases and acceptance journeys

| ID | Actor / trigger | Main flow | Alternate / failure | Acceptance |
|---|---|---|---|---|
| UC01 | Visitor searches | Enter location or consent to GPS; nearby candidates; filters and detail | Denied GPS → manual location; no candidates → widen radius within bounds | Never require exact location permission |
| UC02 | Visitor requests recommendation | Preferences → eligibility → score → reasons and confidence | Unknown hours/access/facilities labeled; incompatible venues excluded from eligible results | Stable and explainable ranking |
| UC03 | Visitor requests route | Select candidate, mode; provider route | Provider timeout/quota/no route → show straight-line distance separately, no fabricated ETA | Provider status explicit |
| UC04 | Visitor checks air context | Nearest eligible station, observed pollutants, source/time, distance, calculated or provider AQI | Stale/insufficient coverage → unavailable/partial; modeled fallback clearly labeled | No outdoor-to-indoor inference |
| UC05 | User submits review | Sign in, choose venue, review/evidence with consent, moderation | Inaccurate GPS, duplicate, upload rejection or abuse | No direct verified status edit |
| UC06 | Owner claims existing venue | Find existing venue, submit proof, admin decision | Duplicate/conflict → manual review; rejected → reason/appeal | Only approved owner gains scoped access |
| UC07 | Owner adds a new shop | Submit name/category/coordinates/facilities/evidence, duplicate check, review | Unsupported category → policy decision; pending not shown as verified | Non-OSM identity supported, approval audited |
| UC08 | Owner updates approved venue | Edit permitted hours/availability/facility claims | Material change invalidates relevant evidence under approved policy | Protected fields remain protected |
| UC09 | Admin reviews | Queue, evidence, approve/reject/revoke, reason and audit | Concurrent decision conflict → reload; appeal | Atomic and role-authorized decision |
| UC10 | Visitor checks forecast | View model/version, issue/valid time, interval and horizon | No eligible model or stale forecast → unavailable | Distinct from observation |
| UC11 | Operator recovers feed | Observe lag, diagnose provider, replay idempotently | Rate limit, invalid payload → backoff/quarantine | No checkpoint advance on failed write |

## Cross-cutting acceptance scenarios
- Restricted schools/hospitals must not be represented as freely accessible; unknown status is not permission.
- Coordinates sent only as necessary; no precise location in analytics or logs by default.
- Source system changes schema unexpectedly: ingestion fails safely, records diagnostic category, old data remains marked stale.
- User tries role or owner injection: request rejected; database unchanged.
- Duplicate OSM identities across same element type: no duplicate rows; different element types may share numeric ID.
- Owner-submitted shop not automatically a verified cleaner-air shelter.
