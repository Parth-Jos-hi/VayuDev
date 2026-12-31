# Security, authorization and privacy

## Threat model and controls
| Risk | Control | Verification |
|---|---|---|
| Invalid JWT/role injection | Verify signature/issuer/audience/expiry/subject; trusted role; strict update schema | Stage 2 tests |
| IDOR/owner takeover | Check resource ownership and approved state on each write; admin decision audit | Stage 9 cross-owner tests |
| Malicious uploads | Size/type/content validation, private bucket, signed scoped URL, quarantine/scanning as appropriate, metadata policy | Stage 9/10 upload tests |
| GPS spoofing/replay | Accuracy/time bounds, nonce/duplicate rules, consent, no claim of certainty | Stage 10 scenarios |
| Review manipulation | Rate limits, uniqueness policy, suspicious activity flags and human review | Stage 10/11 tests |
| Provider abuse/cost | Bounded radius/limit, route top-K, quota budget, timeouts, cache as needed | Stage 7/8 load/error tests |
| SQL injection | Bound parameters/ORM, whitelisted sorting and filters | API/security tests |
| SSRF | Fixed approved provider hosts; no arbitrary user-supplied URLs fetched | Adapter tests |
| Secret exposure | Environment/secret manager, redact logs, no service role in client | CI/manual scan |
| Data leakage | Explicit public response schemas, private evidence, CORS allowlist, no precise GPS logs | Contract/privacy tests |
| Race/replay approvals | Transactions, optimistic version/lock, idempotent decisions where appropriate | Integration tests |

## Role matrix (proposed; align actual role names)
| Operation | Anonymous | User | Approved owner | Moderator/admin |
|---|---|---|---|---|
| Public catalog/nearby/recommendation | Yes | Yes | Yes | Yes |
| Own profile/review/claim submission | No | Own only | Own only | Own only unless authorized separate review |
| Edit venue facility claims | No | No | Scoped approved venues, allowed fields | Explicit policy |
| Set verification or approve claims | No | No | No | Authorized reviewer with audit |
| View raw evidence | No | Own scoped where policy permits | Own scoped | Assigned/authorized case only |
| Role changes/system config | No | No | No | Privileged authorized admin only |

## Privacy lifecycle
Collect only necessary contact, evidence and location. Separate transient discovery location from visit-verification signal. Define consent, retention durations, deletion/anonymization, appeal and access audit before production; do not invent legally approved retention periods. Redact query strings containing precise locations, credentials, identity docs and provider keys from logs. Evidence URLs short-lived and scoped. HTTPS; secure cookie/CSRF design if cookies used; token storage decision with threat analysis; verify actual auth framework. Review applicable law and provider license at launch; no legal compliance guarantee from this plan.
