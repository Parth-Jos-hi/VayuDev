# Product requirements document (PRD)

## Purpose and scope
Enable people to locate potentially suitable indoor facilities during poor outdoor air conditions, understand limitations of the available data and compare options. Initial geography is Delhi because the imported OSM dataset covers Delhi; expansion (e.g. Uttarakhand) depends on provider and venue coverage. The system must distinguish candidates, owner claims, independently reviewed evidence and environmental observations.

## Users and outcomes
| Persona | Need | Success |
|---|---|---|
| Visitor | Find suitable nearby venues quickly | Can browse without forced GPS, filter access, see distance and confidence |
| Registered community user | Share observations and corrections | Can submit evidence with consent and see moderation outcome |
| Owner | Add shop/facility or claim an existing venue | Receives review status; can update authorized fields after approval |
| Moderator/admin | Maintain data integrity | Can investigate duplicate claims, review evidence, audit decisions and revoke access |
| Operator | Keep feeds and services reliable | Knows last successful ingest, provider failures, backup/restore and release state |

## Functional requirements
| ID | Requirement | Priority | Stage |
|---|---|---|---|
| F01 | Secure identity, profile, role and resource authorization | Must | 2 |
| F02 | Repeatable OSM ETL, provenance and verification preservation | Must | 3 |
| F03 | Public venue read/list/detail/filter and bounded pagination | Must | 4 |
| F04 | Geodesic nearby search with spatial index and bounded radius | Must | 5 |
| F05 | Explainable ranking, eligibility and confidence | Must | 6 |
| F06 | Provider-backed travel route and explicit degradation | Should; live release conditional | 7 |
| F07 | Validated AQ observations, provenance, freshness and Indian AQI where eligible | Must for AQ feature | 8 |
| F08 | Owner shop submissions, claims, evidence and controlled edits | Must | 9 |
| F09 | Community reviews, visit and facility evidence, moderation | Must | 10 |
| F10 | Trust policy, anti-abuse, audit and revocation | Must | 11 |
| F11 | Evaluated forecasts with uncertainty and model lineage | Conditional on evidence | 12 |
| F12 | Responsive accessible UI for user/owner/admin | Must | 13 |
| F13 | Deployable, observable and tested service | Must | 14 |

## Nonfunctional requirements
- Security: deny by default for privileged routes, object-level ownership checks, no service keys in browser, private evidence, no credential leakage.
- Reliability: bounded query/provider work, atomic writes, idempotent jobs, explicit failure and stale states, testable restore.
- Data integrity: source IDs, timestamps, quality flags, no null-to-zero imputation without validated policy, verification history protected from OSM refresh.
- Accessibility: keyboard navigation, focus, contrast, readable text alternatives to maps, explicit status labels, manual location option.
- Performance: benchmark catalog/nearby/recommendation p50/p95, query plans, provider latency and job lag on representative deployment; set targets after measurement, no invented SLA.
- Privacy: minimize precise location and evidence retention; consent, restricted access, account deletion and retention policy; verify jurisdiction-specific legal obligations before launch.
- Explainability: reason codes and policy version for ranking, source/measurement type and time for AQ, independent verification vs owner claims.

## Out of scope unless separately approved
Guaranteed clean indoor air; emergency routing or medical triage; real-time occupancy without credible data; scraping or republishing prohibited data; unauthorized access to private premises; citywide pollution interpolation or route exposure claims without validated spatial models; deep learning solely for novelty; payment/booking system; multi-city rollout without validation.

## Launch acceptance
All Must requirements for enabled features have passing tests and approved policies. Optional routing and forecasting stay disabled or honestly degraded if provider/validation gates fail. Admin can review and audit claims. Public UI explicitly labels candidate status and stale/unavailable data. Deployment and restore checks completed; no unresolved high-severity security defects. Product success metrics (to define baseline): successful discovery sessions, qualified candidates viewed, evidence review turnaround, correction rate, provider freshness and error rate, forecast validation metrics; avoid implying actual health benefit without study.
