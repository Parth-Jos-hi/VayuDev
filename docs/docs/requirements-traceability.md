# Requirements traceability and release gates

| PRD | Use cases | Stage | Verification |
|---|---|---|---|
| F01 | UC05–09 | 2 | JWT/profile/permission tests |
| F02 | UC01, UC11 | 3 | ETL, DB constraints and reconciliation |
| F03 | UC01 | 4 | Catalog list/detail API contracts |
| F04 | UC01–02 | 5 | Spatial integration and query bounds |
| F05 | UC02 | 6 | Eligibility, ranking, missing-data policy |
| F06 | UC03 | 7 | Mock provider and separate live reliability gate |
| F07 | UC04, UC11 | 8 | Provider/QC/AQI/staleness/checkpoint tests |
| F08 | UC06–08 | 9 | Claim/submission/approval/cross-owner tests |
| F09 | UC05 | 10 | Review, GPS, private evidence and moderation tests |
| F10 | UC09 | 11 | Trust policy, audit, revocation and anti-abuse tests |
| F11 | UC10 | 12 | Baseline, leakage, forecast release gate |
| F12 | UC01–10 | 13 | Browser E2E and accessibility |
| F13 | UC01–11 | 14 | Staging, CI, restore, load and operations |

Each gate requires actual test evidence and user confirmation; provider/ML release may remain disabled despite completed code. All enabled features must satisfy privacy/security and no false safety claims. See stage files for exact proposed change scopes.
