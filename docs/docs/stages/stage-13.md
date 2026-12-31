# Stage 13 — Frontend development

**Status / evidence:** Reconstructed; frontend stack not confirmed.

**Objective:** Deliver accessible user, owner and administrator experiences using existing backend contracts.

### Work and requirements
- 13.1 inspect existing frontend and confirm framework, map library, tile provider/license and auth integration; do not assume React/Next.js as established. Establish design tokens, responsive layout, accessibility and API client.
- 13.2 public home/search, map/list discovery, filters, venue detail and verification evidence summary; request geolocation only after consent, allow manual search, use explicit marker states.
- 13.3 recommendation explanation, route distance/ETA if available, air-quality panel with station distance/source/time/observed vs modeled vs forecast, uncertainty and stale state; never use green styling to imply guaranteed safe air.
- 13.4 auth/profile, community reviews/evidence, owner claim/new shop form/status/dashboard, admin queue and case review. API enforces authorization regardless of UI visibility.
- 13.5 loading, empty, permission-denied, offline/degraded, error and retry states; keyboard, contrast, text labels and accessible map alternative. Avoid displaying personal contact information without policy.
- 13.6 tests for components, API mocking, role navigation, accessibility, mobile layout, end-to-end journeys and degraded providers. Ensure public map attributions and no secret service keys in client build.

### Files and folders (reuse actual equivalents)
- `frontend/` — inspect before selecting framework; proposed framework-neutral organization below.
- `frontend/src/pages/` or framework route directory — discovery, venue, recommendations, profile, owner, admin screens.
- `frontend/src/components/` — map/list, filters, status labels, air-quality and route panels, evidence controls.
- `frontend/src/features/` — auth, venues, recommendations, owners, reviews, admin; create only used directories.
- `frontend/src/lib/api.ts`, `auth.ts`, `frontend/src/styles/` — proposed typed client/auth/design tokens if TypeScript selected.
- `frontend/tests/`, `frontend/.env.example` — tests and public config template.

### Completion gate
Core user/owner/admin flows accessible and responsive; provider degradation shown; authorization and privacy enforced by API; E2E tests pass.

### Learning topics
Web routing, state management, API clients, auth sessions, map rendering, accessibility, browser security, E2E tests.
