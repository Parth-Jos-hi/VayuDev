# UX / UI design specification

Proposed responsive design; no visual assets or frontend code generated. Framework, map provider and branding must be confirmed against existing project.

## Information architecture
Public: Home → search/map/list → venue detail → recommendations → route / air-quality context. Auth: sign in, profile. Community: review and evidence submission/status. Owner: dashboard → claim existing or add shop → evidence → status → authorized venue edits. Admin: review queue → case detail → decision/audit. Forecast panel only if validated/released.

## Screen requirements
| Screen | Content and interaction | Critical states |
|---|---|---|
| Home/discovery | Manual location, consented locate button, search, radius/category/access filters, map + accessible list | loading, denied GPS, empty, unverified, offline |
| Venue detail | Name/category, address if known, distance, access and facility status, last verification, source, hours, contact only when approved | unnamed, restricted, unknown hours, stale evidence |
| Recommendations | Ranked cards, score reasons and confidence, missing signals, optional route/AQ | no eligible venue, partial recommendation, degraded provider |
| AQ panel | Outdoor station, distance, timestamp, pollutant units, data source and observation type; AQI method | stale, missing coverage, modeled vs measured; no indoor inference |
| Route panel | Mode, map geometry, duration and route distance if returned; straight-line distance separate | no route, provider unavailable, unsupported mode |
| Owner form | New shop vs claim, location pin/manual fields, category, facility claims, evidence upload, consent, preview | duplicate warning, unsupported category, pending/rejected, upload failure |
| Owner dashboard | Own approved venues and pending requests, editable fields, update history | revoked access, conflict, reverification pending |
| Review/evidence | Review content, optional visit signal, upload, consent and status | accuracy insufficient, duplicate, moderation pending |
| Admin queue | Filters, case detail, protected evidence, decision reason, audit/appeal | unauthorized, version conflict, sensitive evidence access |

## Proposed design tokens
Use semantic neutral surfaces, readable dark text, primary blue/teal accent; verify contrast with actual colors. Status label + icon, never color alone. Candidate/pending/unknown neutral; restricted clearly marked; verified evidence specifies what is verified, not a green blanket safety badge. AQ categories follow approved methodology with text and numerical values; forecast distinct visual treatment. Responsive spacing scale (4/8/12/16/24/32 px proposed), readable body 16px baseline, map does not trap keyboard focus. Support zoom and screen-reader list equivalent.

## Interaction principles
Show data source and timestamp near values; explain unknown vs no vs verified. Ask location permission only on action and provide fallback. Do not force signup for public browse unless product policy changes. Never expose raw evidence or user GPS. Avoid unsafe directions into restricted property; show access constraints and recommend confirmation. No invented occupancy or purification effect. Use skeleton/loading and retry with context; keep existing results marked stale if permissible. Error messages actionable and nontechnical. Use consistent API status mapping.
