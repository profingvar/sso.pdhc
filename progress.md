# sso.pdhc — Progress Tracking

Follows deployment plan numbering from readme.md. Each completed step includes tests deployed and their results.

---

## Phase 1 — Project Foundation

**1.a** — DONE. Directory structure created, venv initialised (Python 3.14.3), requirements.txt with all dependencies installed, .gitignore created.
**1.b** — DONE. `.env.example` created with all documented variables. `.env` created with generated SECRET_KEY. Not committed.
**1.c** — DONE. `Dockerfile` (python:3.12-slim + gunicorn) and `docker-compose.yml` (PostgreSQL 16 on 9003, app on 9000, health-checks) created.
**1.d** — DONE. `start.sh` at repo root (kills ports, checks Docker, starts DB + app, Ctrl+C cleanup). `safe_restart.sh` for server-side restarts. Both executable.
**1.e** — DONE. 29/29 tests passed. Results: `results/2026-03-18T08-05-13Z_results/phase1_tests.txt`

Tests deployed:
- TestVenvAndDependencies (9 tests): all imports verified (Flask, SQLAlchemy, JWT, bcrypt, dotenv, Flask-WTF, Flask-Cors, fhir.resources, psycopg2) — all PASSED
- TestAppFactory (3 tests): create_app, testing mode, health endpoint — all PASSED
- TestProjectStructure (13 tests): all directories, packages, config files verified — all PASSED
- TestStartScript (4 tests): start.sh + safe_restart.sh exist and are executable — all PASSED

## Phase 2 — Database Design

**2.a** — DONE. `initial_sql_design.txt` written with all 12 tables, enums, indexes, FHIR annotations.
**2.b** — DONE. 12 SQLAlchemy models implemented. ARRAY columns replaced with JSON for cross-DB compatibility. FHIR_RESOURCE_TYPE class attribute on Patient, Professional, Organisation, Group. Enums enforced for user_type, professional_role, group_type, membership_status, access_request_status, proposal_status.
**2.c** — DONE. `scripts/init_db.py` — drops and recreates all tables from model metadata.
**2.d** — DONE. `scripts/create_su.py` — bootstrap SU from .env, idempotent, bcrypt password hashing.
**2.e** — DONE. 24/24 tests passed. Results: `results/2026-03-18T08-14-27Z_results/phase2_tests.txt`

Tests deployed:
- TestAllTablesCreated (2 tests): all 12 tables exist, correct count — PASSED
- TestUserModel (3 tests): create, GUID valid UUID, user_type enum — PASSED
- TestPatientModel (2 tests): create with FHIR type, personnummer 12 chars — PASSED
- TestProfessionalModel (1 test): create with role enum + FHIR type — PASSED
- TestOrganisationModel (1 test): create with FHIR type — PASSED
- TestUserOrganisationModel (2 tests): junction create, user.organisations populated — PASSED
- TestGroupModel (1 test): create with group_type enum + FHIR type — PASSED
- TestMembershipModel (2 tests): create pending, approve changes status — PASSED
- TestGroupProposalModel (1 test): create pending — PASSED
- TestLeaderRequestModel (1 test): create pending — PASSED
- TestAccessRequestModel (1 test): create with all fields — PASSED
- TestInviteModel (1 test): create with expiry — PASSED
- TestRevokedTokenModel (1 test): create with expiry — PASSED
- TestFHIRAnnotations (4 tests): Patient/Practitioner/Organization/Group types — PASSED
- TestGUIDUniqueness (1 test): all user GUIDs unique — PASSED

## Phase 3 — Core Application

**3.a** — DONE. Flask app factory with config, DB init (SQLite for test, PostgreSQL for prod), teardown, middleware registration.
**3.b** — DONE. Config loads .env, validates required vars, TestConfig for testing. Service credentials parsed from SSO_CLIENT_ID_*/SSO_CLIENT_SECRET_* pairs.
**3.c** — DONE. DB session management: request-scoped via Flask g, commit on success, rollback on error. Context manager for scripts.
**3.d** — DONE. JWT service: issue (HS256, UUID jti), decode, validate (with revocation check), revoke, prune expired.
**3.e** — DONE. Auth middleware: @require_auth, @require_su, @require_professional, @require_patient, @require_group_admin. All GUID-based.
**3.f** — DONE. CSRF via Flask-WTF. API routes (/api/*) exempt (Bearer token auth).
**3.g** — DONE. CORS via Flask-Cors. Origins from ALLOWED_ORIGINS config.
**3.h** — DONE. In-memory rate limiter. Per-IP, configurable max_requests/window.
**3.i** — DONE. File-based audit logging. JSON lines, daily rotation, 90-day retention.
**3.j** — DONE. GET /api/health — status, DB connectivity, uptime.
**3.k** — DONE. 23/23 tests passed. Full suite: 76/76. Results: `results/2026-03-18T08-19-28Z_results/phase3_all_tests.txt`

Tests deployed:
- TestAppFactory (3): creates app, testing config, secret key — PASSED
- TestConfigModule (2): test config values, service credentials parsing — PASSED
- TestJWTService (7): issue, decode, wrong secret, expired, revoked, not revoked, unique jti — PASSED
- TestAuthMiddleware (5): no token 401, invalid token 401, require_su 401, require_professional 401, require_patient 401 — PASSED
- TestCSRF (1): API routes exempt — PASSED
- TestCORS (1): headers present — PASSED
- TestRateLimiter (2): under threshold OK, over threshold 429 — PASSED
- TestAuditLog (1): writes JSON to file — PASSED
- TestHealthEndpoint (1): returns ok in test mode — PASSED

## Phase 4 — Authentication API

**4.a** — DONE. `src/services/auth_service.py` — verify_password (bcrypt), hash_password, authenticate_user (email+password→User), build_access_blob (composite profile for /me endpoint with groups, phases, org IDs for professionals; patient_guid, registries for patients).
**4.b** — DONE. `src/routes/auth.py` — auth blueprint at `/api/auth`. POST /login with SSO handshake (next+state→redirect with token), callback URL allowlist validation. Supports JSON and form data.
**4.c** — DONE. GET /me — returns access blob (professional or patient shape). GET /me/service — same plus service credential validation via X-SSO-Client-Id/X-SSO-Client-Secret headers.
**4.d** — DONE. POST /logout — revokes token (adds jti to revoked_tokens table with explicit commit). POST /change-password — verifies current password, min 8 chars for new password.
**4.e** — DONE. Blueprint registered in app factory. Rate limiting on login (20 req/min).
**4.f** — DONE. 20/20 tests passed. Full suite: 96/96. Results: `results/2026-03-18T09-15-00Z_results/phase4_all_tests.txt`

Bug fix: `_get_current_user()` cached `g.current_user` at app-context level. In pytest-flask (shared app context), this caused stale user cache across requests — logout revocation was invisible to subsequent /me. Fixed with per-request caching using `id(request._get_current_object())`.

Tests deployed:
- TestLogin (7 tests): success, wrong password, nonexistent email, missing fields, SSO handshake redirect, reject unallowed callback, SSO fail redirect — all PASSED
- TestMe (4 tests): professional blob (orgs, groups, phases), patient blob (registries, FHIR type), SU admin, no token 401 — all PASSED
- TestMeService (3 tests): valid credentials, invalid credentials, missing credentials — all PASSED
- TestLogout (2 tests): revokes token (re-auth returns 401), without auth 401 — all PASSED
- TestChangePassword (4 tests): success (can re-login), wrong current password, too short, missing fields — all PASSED

## Phase 5 — Patient API

**5.a** — DONE. `src/routes/patient.py` — POST /api/patient/register: self-enrolment creates user (type=patient) + patient row. Validates personnummer (12 digits regex), organisation_guid exists, email/personnummer uniqueness. Returns FHIR Patient-shaped response (201).
**5.b** — DONE. GET /api/patient/registry-status — authenticated patient: returns in_registry, registries list, personnummer, organisation_guid. @require_patient enforces access control. FHIR Patient resourceType on response.
**5.c** — DONE. 13/13 tests passed. Full suite: 109/109. Results: `results/2026-03-18T09-30-00Z_results/phase5_all_tests.txt`

Bug fix: rate limiter state (module-level dict) persisted across test files. Added `reset_rate_limits()` call in app fixtures for auth and patient tests.

Tests deployed:
- TestPatientRegister (9 tests): success (FHIR shape), invalid personnummer (too short, non-digits), duplicate email, duplicate personnummer, nonexistent org, password too short, missing fields, can login after register — all PASSED
- TestRegistryStatus (4 tests): returns correct data (in_registry, registries), professional forbidden (403), no auth (401), FHIR response shape — all PASSED

## Phase 6 — Professional & Group API

**6.a** — DONE. GET /api/groups — lists own approved groups with FHIR Group resourceType shape, is_admin flag, membership_status.
**6.b** — DONE. POST /api/groups/request-membership — creates pending membership. Duplicate check, group existence validation. Audit-logged.
**6.c** — DONE. POST /api/groups/request-admin — creates leader_request (pending). Duplicate pending check. Audit-logged.
**6.d** — DONE. GET /api/groups/admin/pending — group admin sees pending memberships for their groups. SU sees all groups. Shows user email, group name, timestamps.
**6.e** — DONE. POST /api/groups/admin/decide — approve/reject pending membership. Authority check (admin of the specific group or SU). Sets decided_by_guid. Audit-logged.
**6.f** — DONE. POST /api/groups/admin/invite — create time-limited invite token (UUID, configurable hours_valid). Authority check. Audit-logged.
**6.g** — DONE. POST /api/groups/join-by-invite — redeem invite token → pending membership. Expiry check (timezone-safe), duplicate membership check.
**6.h** — DONE. 22/22 tests passed. Full suite: 131/131. Results: `results/2026-03-18T09-50-00Z_results/phase6_all_tests.txt`

Bug fix: datetime comparison in join-by-invite — SQLite stores naive datetimes, so added tzinfo normalization before comparing with timezone-aware `datetime.now(timezone.utc)`.

Tests deployed:
- TestListGroups (3): approved groups with FHIR shape, empty for new pro, patient forbidden — PASSED
- TestRequestMembership (4): creates pending, duplicate rejected (409), nonexistent group (404), missing field — PASSED
- TestRequestAdmin (2): creates leader_request, duplicate pending rejected — PASSED
- TestAdminPending (2): admin sees pending, non-admin forbidden — PASSED
- TestAdminDecide (5): approve, reject, already decided (409), non-admin of group forbidden, SU can decide any — PASSED
- TestAdminInvite (2): create invite, non-admin forbidden — PASSED
- TestJoinByInvite (4): end-to-end flow, expired token (410), invalid token (404), duplicate membership (409) — PASSED

## Phase 7 — SU Admin API

**7.a** — DONE. GET /api/admin/users — lists all users with full membership detail, org IDs, professional/patient info. SU only.
**7.b** — DONE. POST /api/admin/promote-su — promotes professional to SU admin. Requires caller password confirmation. Rejects patients. Audit-logged.
**7.c** — DONE. DELETE /api/admin/users/<user_guid> — deletes user. Cascade null on decided_by refs. Cannot delete self. Audit-logged.
**7.d** — DONE. DELETE /api/admin/groups/<group_guid> — deletes group with cascade (memberships, invites). Audit-logged.
**7.e** — DONE. POST /api/admin/assign-group-admin — sets user as admin in group. Requires existing membership. Audit-logged.
**7.f** — DONE. GET/POST /api/admin/group-proposals — list pending; approve (creates group) or reject. Audit-logged.
**7.g** — DONE. GET/POST /api/admin/leader-requests — list pending; approve (sets is_admin on membership) or reject. Audit-logged.
**7.h** — DONE. GET/POST /api/admin/access-requests — list pending/endorsed; approve (creates user + professional + org link + phase memberships) or reject. Full lifecycle. Audit-logged.
**7.i** — DONE. GET/POST /api/admin/organisations — list with FHIR Organization shape; create with duplicate name check. Audit-logged.
**7.j** — DONE. GET /api/admin/export-users (CSV download); POST /api/admin/import-users (CSV upload, skip existing, temp password). Audit-logged.
**7.k** — DONE. GET/PUT /api/admin/oath-overview — read/write oath_overview.csv service registry. Audit-logged.
**7.l** — DONE. 31/31 tests passed. Full suite: 162/162. Results: `results/2026-03-18T10-15-00Z_results/phase7_all_tests.txt`

Tests deployed:
- TestListUsers (3): SU sees all users, includes memberships, non-SU forbidden — PASSED
- TestPromoteSU (4): success, wrong password, patient rejected, already SU — PASSED
- TestDeleteUser (3): success, cannot delete self, not found — PASSED
- TestDeleteGroup (2): success, not found — PASSED
- TestAssignGroupAdmin (2): success, not member — PASSED
- TestGroupProposals (3): list, approve creates group, reject — PASSED
- TestLeaderRequests (2): list, approve — PASSED
- TestAccessRequests (3): list, approve creates user, reject — PASSED
- TestOrganisations (3): list FHIR shape, create, duplicate rejected — PASSED
- TestExportImport (3): CSV export, import, skip existing — PASSED
- TestOathOverview (2): read empty, write and read back — PASSED
- TestNonSUForbidden (1): all 16 admin endpoints return 403 for non-SU — PASSED

## Phase 8 — Public / Catalog API

**8.a** — DONE. GET /api/public/organisations — organisation catalog (single source of truth), no auth required, rate limited (60/min).
**8.b** — DONE. GET /api/public/groups — read-only group catalog with type, no auth, rate limited.
**8.c** — DONE. GET /api/public/group-leaders — lists group admins + SU admins with names (for access request form), no auth.
**8.d** — DONE. POST /api/public/access-request — submit professional access request with full validation (email, password min 8, name, role, org, leader). Creates pending AccessRequest record. Rate limited (5/min). Audit-logged.
**8.e** — DONE. 12/12 tests passed. Full suite: 174/174. Results: `results/2026-03-18T10-30-00Z_results/phase8_all_tests.txt`

Tests deployed:
- TestPublicOrganisations (2): lists orgs without auth, has GUIDs — PASSED
- TestPublicGroups (2): lists groups without auth, has GUIDs — PASSED
- TestPublicGroupLeaders (2): includes SU + group admin, has names — PASSED
- TestAccessRequest (6): success (pending status), missing fields, invalid role, nonexistent org, duplicate email, short password — PASSED

## Phase 9 — Frontend (UI)

**9.a** — DONE. Base template (`base.html`) with PDHC Layout Standard adaptation: navbar (context-aware for auth state), flash messages, CSRF token injection, responsive grid, badge system, card components.
**9.b** — DONE. Login page with SSO handshake redirect handling (`next`+`state` params). Auto-redirect for existing sessions. Callback URL allowlist validation.
**9.c** — DONE. Dashboard: shows user profile (type, email, SU badge), professional view (name, role, orgs, groups table with status/admin badges), patient view (personnummer, registry status).
**9.d** — DONE. SU admin page: user table (with CSV export/import), promote SU (password confirmation), delete user, organisations (create), access requests (endorse/approve/reject), group proposals (approve/reject), leader requests (approve/reject), groups (delete), oath overview table.
**9.e** — DONE. Group admin page: pending membership requests table (approve/reject), invite link generator (group dropdown, configurable hours).
**9.f** — DONE. Onboarding pages: register patient (personnummer, org dropdown), join by invite, request group membership, suggest new group, request professional access (full form with role/org/phases/leader dropdowns), change password.
**9.g** — DONE. Docs page: allowlisted document download, path-traversal safe (404 on unknown files).
**9.h** — DONE. Landing page: service cards (login, register, request access), registered services table from `oath_overview.csv`.
**9.i** — DONE. 32/32 tests passed. Full suite: 206/206. Results: `results/2026-03-18T11-00-00Z_results/phase9_all_tests.txt`

Bug fix: `pytest-flask` plugin kept app context alive between test client requests, causing `g`-based session cache to persist — revoked tokens were invisible to subsequent requests. Removed `pytest-flask` from requirements.txt (not used by any test fixture).

Tests deployed:
- TestBaseTemplate (3): landing renders, login has CSRF token, navbar shows login when unauthenticated — PASSED
- TestLoginPage (4): renders, success redirects to dashboard, fail shows error, SSO handshake redirect with state — PASSED
- TestDashboard (4): requires login, professional view, patient view, SU shows admin link — PASSED
- TestSUAdminPage (4): requires SU (non-SU redirected), renders for SU, create organisation, decide access request — PASSED
- TestGroupAdminPage (3): requires group admin, renders for SU, renders for group admin — PASSED
- TestOnboardingPages (9): register patient page, register success, request access page, join requires login, request join renders, suggest group renders, suggest group creates proposal, change password renders, change password success — PASSED
- TestDocsPage (2): renders, path traversal blocked (404) — PASSED
- TestLandingPage (1): renders with service list section — PASSED
- TestLoginFlowEndToEnd (2): full login→dashboard→logout→blocked flow — PASSED

## Phase 10 — FHIR 5 Compliance

**10.a** — DONE. `GET /fhir/metadata` — CapabilityStatement resource (FHIR R5 v5.0.0). Describes all supported resources (Patient, Practitioner, Organization, Group), interactions (read, create, search-type), security (OAuth/JWT), and custom operations (login, me, logout). Content-Type `application/fhir+json`. Blueprint registered in app factory.
**10.b** — DONE. `src/services/fhir_validator.py` — validates FHIR resource payloads using `fhir.resources` R5 library. Supports Patient, Practitioner, Organization, Group, CapabilityStatement. Raises `FHIRValidationError` with details. `src/fhir/schemas.py` — helper functions to convert internal models to FHIR resource shapes (`patient_to_fhir`, `practitioner_to_fhir`, `organization_to_fhir`, `group_to_fhir`). All outputs validated against R5 models.
**10.c** — DONE. `oath_overview.csv` with correct schema: `service_name`, `service_url`, `api_health_url`, `capability_statement_url`, `endpoints_url`, `privilege_level`, `notes`.
**10.d** — DONE. 20/20 tests passed. Full suite: 226/226. Results: `results/2026-03-18T11-30-00Z_results/phase10_all_tests.txt`

Bug fix: `test_admin.py` fixture was deleting `oath_overview.csv` without restoring. Changed to backup/restore pattern so FHIR schema tests find the file.

Tests deployed:
- TestCapabilityStatement (7): endpoint 200, content-type fhir+json, resourceType correct, fhirVersion 5.0.0, has Patient/Practitioner/Organization/Group resources, security OAuth, validates as FHIR R5 — PASSED
- TestFHIRValidator (7): Patient/Practitioner/Organization/Group valid, missing resourceType raises ValueError, unsupported type raises ValueError, invalid Group (missing required fields) raises FHIRValidationError — PASSED
- TestFHIRSchemas (4): patient_to_fhir, practitioner_to_fhir, organization_to_fhir, group_to_fhir all validate against R5 models — PASSED
- TestOathOverviewSchema (2): CSV exists, has correct 7 columns — PASSED

## Phase 11 — Integration & Endpoint Testing

**11.a** — DONE. `tests/conftest.py` updated with comprehensive shared fixtures: `app` (test app with all config), `client`, `seeded_app` (SU admin, professional/group_admin, patient, org, group, with tokens for all roles). Rate limit reset in fixture.
**11.b** — DONE. `scripts/test_endpoints.sh` — bash script testing all API endpoints against the capability statement. Tests: health, FHIR metadata, auth (unauthenticated + authenticated if seed data available), public endpoints, patient endpoints, group endpoints, admin endpoints, frontend pages. Generates timestamped report in `results/`.
**11.c** — DONE. Full test suite: 226/226 passed. Results: `results/2026-03-18T11-45-00Z_results/phase11_all_tests.txt`. Endpoint test script ready for live testing against running instance.

## Phase 12 — Documentation

**12.a** — DONE. `app/docs/mkdocs.yml` — Material theme, Mermaid diagrams, search, syntax highlighting, full nav structure.
**12.b** — DONE. `app/docs/docs/architecture.md` — system context diagram, ER data model (all 12 tables), auth flow sequence, SSO handshake (H1–H4) sequence, access blob schema (patient + professional), decision tree flowchart, middleware stack, port allocation.
**12.c** — DONE. `app/docs/docs/api-reference.md` — all endpoints grouped by blueprint (health, FHIR, auth, patient, groups, admin, public). Each with method, path, auth requirement, request/response examples, error codes. 40+ endpoints documented.
**12.d** — DONE. `app/docs/docs/integration-guide.md` — service registration, SSO handshake implementation (H1–H4 with code), access blob usage, patient/professional authorization pseudocode, `map_action_to_phase()` reference, organisation as single source of truth, `oath_overview.csv` schema, error handling table, new service checklist.
**12.e** — DONE. `app/docs/docs/admin-manual.md` — SU admin operations (user management, CSV export/import, org management, group lifecycle, proposals, leader requests, access request workflow), group admin operations (pending requests, invite links), audit trail.
**12.f** — DONE. `app/docs/docs/deployment-guide.md` — local dev setup (start.sh, .env, DB init, verify), server deployment (Docker, production .env, safe_restart.sh), nginx reverse proxy config, DNS, first-run checklist, backup/restore, log rotation, API key management with rotation procedure, port allocation.
**12.g** — DONE. `app/docs/docs/user-guide.md` — professional workflow (login, dashboard, group membership, invites, admin requests, suggest group, change password), patient workflow (registration, login, dashboard, registry status), access request for new professionals, common tasks.
**12.h** — DONE. `mkdocs build` completed successfully. All 7 pages + index rendered to `app/docs/site/`. Output: index.html, architecture/, api-reference/, integration-guide/, admin-manual/, deployment-guide/, user-guide/, 404.html, sitemap.xml, search/. Full test suite re-run: 226/226 passed.

## Phase 13 — Hardening & Final Check

**13.a** — DONE. OWASP Top 10 review completed:

- **SQL Injection** — MITIGATED: all queries via SQLAlchemy ORM, no raw SQL
- **XSS** — MITIGATED: Jinja2 autoescaping enabled, no `|safe` on user input
- **Open Redirect** — MITIGATED: `next` URL validated against `ALLOWED_CALLBACK_URLS` allowlist
- **Path Traversal** — MITIGATED: docs download uses explicit allowlist of 7 filenames
- **CSRF** — MITIGATED: Flask-WTF on forms, API routes exempt (use Bearer tokens)
- **Rate Limiting** — MITIGATED: login (20/min), public (60/min), access-request (5/min)
- **Broken Auth** — MITIGATED: bcrypt hashing, JWT with jti + revocation table, configurable expiry
- **Security Misconfiguration** — FIXED: added security headers (X-Frame-Options: DENY, X-Content-Type-Options: nosniff, X-XSS-Protection, Referrer-Policy, Strict-Transport-Security), cookie security (SESSION_COOKIE_SECURE, HTTPONLY, SAMESITE=Lax), MAX_CONTENT_LENGTH (16 MB upload limit)

Hardening changes applied to `app/src/app.py`. All 226 tests still passing.

**13.b** — DONE. Final rule compliance check:

| Rule | Status | Verification |
|------|--------|-------------|
| R1 | OK | top_rules.md unchanged |
| R2 | OK | readme.md, progress.md, changed_files.md all present |
| R3 | OK | readme.md uses 1.a–13.b numbering |
| R4 | OK | progress.md tracks all phases with test results |
| R5 | OK | initial_sql_design.txt exists as reference |
| R7 | OK | Dockerfile + docker-compose.yml in app/ |
| R8 | OK | API key rules documented in readme.md |
| R9/R20 | OK | scripts/test_endpoints.sh created |
| R10 | OK | PostgreSQL on localhost:9003 |
| R11 | OK | Results stored in results/<timestamp>_results/ |
| R14 | OK | _obs_gateway_repo not touched |
| R15 | OK | FHIR R5: CapabilityStatement, fhir.resources v8 validator, resource shapes |
| R16 | OK | Ports 9000–9003, start.sh kills and manages all |
| R17 | OK | changed_files.md tracks all edited files |
| R18 | OK | All external refs use UUID4 GUIDs |
| R19 | OK | safe_restart.sh prepared |
| R21 | OK | App in app/ folder with venv, requirements.txt updated |
| R22 | OK | nginx config isolated, deployment guide warns about fragility |
| R23 | OK | .env fully prepared, create_su.py bootstraps SU from .env |

All required files present. 226/226 tests passing. Documentation built. All phases complete.

## 2026-04-29 — External Partners feature (plans/external_partners_plan.md)

Workflow for registering external organisations as authenticated callers
of PDHC, with stable per-partner GUIDs that contract.pdhc references in
FHIR Contract.signer.party.reference. Replaces the broken KEYAUTH_SERVICE_*
service-key UI (which always rendered "No keyed services configured"
because nothing in prod set those env pairs).

**What landed locally** (not yet deployed):

- New ORM models: `ExternalPartner` + `ExternalPartnerAudit` (plan §3).
- New blueprint at `src/routes/partners.py` with 11 endpoints (public
  lookup, internal validate, SU CRUD + rotate / suspend / reactivate /
  revoke / audit / catalogue).
- Admin UI integrated into `su_admin.html` (server-rendered + small JS):
  register form with checkbox-driven scope and service selection from a
  closed catalogue; partners table with status badges and per-row
  lifecycle actions; secret shown exactly once at create / rotate.
- 22 new tests in `tests/test_partners.py`. Full suite green (253 / 253).

**Test results — `pytest`:**

- `tests/test_partners.py` — 22 / 22 passed.
- `tests/test_models.py::TestAllTablesCreated` — updated EXPECTED_TABLES;
  passes.
- Whole repo suite — 253 / 253 passed in ~114 s.

**Open / next steps (per plan §8 rollout):**

1. **Deploy** — pack via `pack_deploy.sh`, operator transfers + extracts
   on miserver:/usr/local/www/sso.pdhc/, runs `python scripts/init_db.py`
   to materialise the two new tables, then `safe_restart.sh`. The
   migration is idempotent (Base.metadata.create_all) and additive — no
   data loss possible.
2. **Step 4** of the plan (extending each PDHC service's request loader
   to recognise `partner:<guid>` sources) is **not** yet done — needs a
   per-service code change in 13 services, gated on the operator
   approving partner #1 in production first. Out of scope for this
   commit.
3. **Step 5** (contract.pdhc reference validation + inline display) —
   not yet done. Self-contained next change in contract.pdhc; also
   gated on at least one production partner existing.
4. **Step 6** (delete the legacy `KEYAUTH_SERVICE_*` config block in
   `src/config.py` + the unused frontend routes that fed the old UI) —
   deferred. Operator should grep prod env on miserver for any
   `KEYAUTH_SERVICE_*=` first; if nothing, safe to remove.

## 2026-04-29 — Ticket #96 closed: external_partner folded into organisations

The morning's External Partners deploy created a separate
`external_partner` table. Per ticket #96 (raised by the operator
mid-afternoon: *"Externa organisations should be 'organisations'!
Otherwise they fall out of contract"*) this broke FHIR Contract
referencing — `Contract.signer.party.reference` is meant to point at
Organisation, not at a custom Partner type.

Refactor landed and deployed:

- `organisations` extended with `is_external` bool + 18 partner-
  specific columns (auth_kind, allowed_scopes, allowed_services,
  client_secret_hash, api_key_hash, status, expires_at,
  last_rotated_at, revoked_at, revoke_reason, country_code,
  org_number, description, contact_name/email/phone, updated_at,
  created_by_user_guid).
- `organisation_audit` (one table) replaces the per-population
  `external_partner_audit`.
- `external_partner` and `external_partner_audit` dropped — no
  production rows lost; only the smoke-test row from the morning's
  deploy was discarded.
- FHIR Contract reference convention now `Organisation/<guid>`
  uniformly. The previous `https://sso.pdhc.se/Partner/<guid>` shape
  is retired.
- API surface kept: `/api/admin/partners/*` endpoints still work,
  filter `Organisation by is_external=true`. JSON responses carry
  both `partner_guid` (legacy alias) and `guid` (canonical) so the
  SU admin page JS continues to work without rewrite.

**Ticket #96 closed** via POST /api/tickets/96/respond at 16:35 with
the full resolution text; status now `completed`.

**Test results — `pytest`:**

- `tests/test_partners.py` — 22 / 22 passed.
- `tests/test_models.py` — passes (EXPECTED_TABLES updated:
  `external_partner*` removed, `organisation_audit` added).
- Whole repo suite — 253 / 253 passed.

**Migration on miserver** (idempotent SQL applied via colima ssh →
docker exec sso_db psql): organisations got the new columns + FK,
organisation_audit created, obsolete tables dropped. gunicorn
restarted via /tmp/sso_restart.sh; /api/health 200 with
`database: connected`.

Pushed to `profingvar/formserviceFHIR` as commit `5065ccb`.

---

# Access-model reform (rollup #396) — progress

The v3-locked reform (2026-07-03, `Paper_sso/Roles for access to patient
data - v3 … DECISIONS LOCKED.docx`) moves SSO from the flat
`organization_ids` + `professional_role` blob to an
`affiliations[]` + zone/role/consent model. Legal correctness (PDL,
Lag 2022:913, GDPR, EHDS) is the governing priority. Numbering follows
the S/D/X/M ticket labels, not the older `1.a` scheme.

## Reconcile (prereq) — commit `13adeb4`

Before building the reform, 17 deployed-but-uncommitted SSO files (from
the #43/#44 era) were reconciled into git — verified sha256-identical
across local / prod-disk / running container, then committed. Git is now
authoritative for sso.pdhc (matters for the deploy runbook's pull path).

## S1–S8 — sso.pdhc (all DONE, committed + pushed, NOT yet deployed)

- **S1 (#397)** — commit `8074987`. Formalized CareOrganisation /
  CareUnit as views on the existing self-referential Organisation table
  (`parent_caregiver_guid`); added `care_hierarchy` service with a
  2-level guard + read-only hygiene scan script. Tests: `test_care_hierarchy.py` (17).
- **S2–S6 (#398–#402)** — commit `63ce3c9`. Role registry (7 seed roles,
  role→phase matrix), ResearchProject registry, Affiliation binding
  (person↔care_unit↔role, replaces UserOrganisation), Option-C runtime
  phase intersection (`granted ∩ (role.permitted ∪ {planning})`), and
  `build_access_blob` rewritten to emit `affiliations[]`,
  `active_affiliation_guid`, `session_phases` **alongside every legacy
  field (dual-emit)**. Backfill script + `test_affiliation_model.py` (30).
- **S7 (#403)** — commit `e935054`. Blob-contract test pinning the
  dual-emit shape; first SSO CI (`.github/workflows/test.yml`).
- **S8 (#410)** — commit `3c30cac`. SU-only registry management:
  `/api/registry` blueprint (Role + ResearchProject CRUD, SU-only writes,
  reads open to any professional; CareOrg/CareUnit read projections) +
  `validate_care_hierarchy` wired into the SU-only org create/edit path.
  `test_registry.py` (15). Affiliation assignment stays SU-only.
- **D2 (#405)** — commit `98d4e05`. Personnummer confinement guard:
  audit confirmed pnr lives only in ips PatientIndex.identifier_value +
  the sso patient-login anchor; the access blob emits it for no user
  type. Regression guard `test_blob_never_leaks_personnummer`.

**Test results:** whole sso suite **328 / 328 pass** (was 313 + 15 S8).
`EXPECTED_TABLES` updated for the 3 reform tables (roles,
research_projects, affiliations).

## Cross-repo reform work

- **D1 (#404)** — ips.pdhc commit `fccb302`. Added `ehds_opt_out`,
  `quality_registry_opt_out`, `consented_research_projects` (JSONB) to
  `PatientIndex` + `primary_care_unit_guids()` helper. Reconciled: the
  other two v3 consents already exist richer — `allow_sharing_in_care` →
  `PatientConsent` (#198), care-units → `PatientClinicAssignment`.
  Idempotent ALTER migration for prod. +3 tests (17/17).
- **X1 (#407)** — canonical access-log tuple + `purpose`/`access_basis`
  closed enums locked in `plans/pdhc_data_shapes.md §5` + wire-alias
  inventory. Per-service adoption rides M0.
- **X2 (#408)** — gateway.pdhc commit `29b0e13`. Reference implementation
  of universal `X-Operator-Session-Id` propagation: reusable
  `outbound_session_headers()` helper on all synchronous onward calls +
  operator-session capture at ingest / replay on the async cdr1 forwarder
  (chain-of-custody across the queue gap). `session_id` = JWT `sid`
  (#191), already live → **no deploy dependency**. +7 tests. #408 left
  open (cross-cutting); per-repo adoption tracked in continuation **#423**.
  **2026-07-08: #408 CLOSED.** Per-repo adoption (#423) deployed to all 7
  repos on miserver (cdr migration `e3f4a5b6c7d8` applied; rollback tags
  `<image>:pre_x2`). Prod e2e passed: one sid (`e2e-x2-408-20260708`)
  captured at gateway ingest → replayed on the real forwarder HTTP hop
  (visible in cdr `ingest_raw.headers_json`) → carried on both cdr
  `cambio_delivery_log` rows. Cambio external hop config-disabled; worker
  replay unit-proven. Side finds: contract prod git reconciled to origin
  (`ccc7f44`, incl. revert of #350's broken in-container 127.0.0.1 bind);
  cdr prod git-ified at `b66c392`; gateway→cdr dev service key → **#440**.
- **S9 (#411)** — **DONE + DEPLOYED 2026-07-09** (commit `82d0e1e`, migration
  `add_user_status.sql` applied, rollback `sso-app:pre_s9`). Guided
  professional sign-on: access-request approval now creates a PENDING
  person (User.status) with a NO-ACCESS blob (`activation_pending`);
  SU-only affiliation CRUD + server-side completeness
  (`activation_service.py`) gate activation (409 + missing list);
  guided panel in su_admin.html renders the server-computed checklist.
  +9 tests, full suite 323/323.
- **M0 (#409)** — consumer-migration tracker: 11 Wave-3 sub-tickets
  **#412–#422** created, ticked into `Paper_sso/repos_to_reform.md`.
  Consumer CODE all committed + green; **the 7-service consumer DEPLOY
  campaign (#428–#434) is now COMPLETE — see "Deploy status — M0 consumer
  campaign" below.** #409 umbrella + #422 (per-reader wiring) stay open.

## Deploy status — DEPLOYED 2026-07-06

S1–S8 went **live on the macmini 2026-07-06** (image `sha256:8f8587c6…`,
rollback target `sha256:9314e021…`). Followed the runbook: backups
(`~/backups/predeploy/sso.pdhc/…2026-07-05T14-26-24Z`), sha-verified prod
source matched baseline `13adeb4` (5/5 modified src files identical; only
stale test files differed), shipped reform src by tar (prod dir is NOT a
git checkout), built new image via `docker-compose` v1 (v2 plugin absent),
ran backfill from a throwaway `docker-compose run --rm app` container
**before** swapping (avoided the missing-table 500 window), then
`up -d app`. Backfill: **7 roles · 9 affiliations · 0 flagged**. Care
hierarchy: 7 vårdgivare · 1 vårdenhet · 0 violations. Post-swap: health
200, clean boot, `/api/registry/*` → 401 (wired), all 10 SSO-dependent
services 200.

Two `init_db()` bugs fixed mid-deploy (backfill + verify_care_hierarchy
scripts called `init_db()` bare; now source `DATABASE_URL` from env) —
commits pushed. ips D1 ALTER applied to `ips-db-1` (3 columns). ips **app**
redeploy DEFERRED — it predates D1 code (`fccb302`); harmless (old ORM
ignores the columns), rides the first D1-consumer work.

Prior status (kept for history): S1–S8 (`13adeb4..3c30cac`) green + pushed. Runbook: `docs/deploy_reform_S1-S8_runbook.md`. Critical
ordering: build image → run backfill from a throwaway `docker compose
run --rm app` container (creates the 3 tables + seeds roles + backfills
affiliations) **while old code still serves** → then swap. Reason:
`affiliation_service.active_affiliations` has no missing-table guard and
prod boot does not run `create_all`, so serving new code before the
tables exist would 500 every professional `/api/auth/me` and break auth
platform-wide. Deploying unblocks X2's per-repo adoption and all of M0.

## Deploy status — M0 consumer campaign DEPLOYED 2026-07-07

All **7 consumer-reform deploys live on the macmini 2026-07-07** (campaign
tickets #428–#434, worked one-by-one, low-blast-first). Every service
stayed healthy throughout; no data loss (SoT cdr1 7063, ips patients 146,
dashboard 7019 all intact); final platform sweep all services 200.

| # | Service | Ticket | Image | Method | Migration |
|---|---------|--------|-------|--------|-----------|
| 1 | rosetta | #428/#417 | `89765f4b` | new release, git app overlay | +1 benign catch-up `b7f2a1c3d901` (measurement_source_url) |
| 2 | plan | #429/#421 | `4b11d124` | `git ff-merge` origin/main | none |
| 3 | dashboard | #430 (#415 zone part) | `8bb94c8c` | release overlay (+pruned 2 dead dupes) | none |
| 4 | cdr1 | #431/#416 | `1f9a1b27` | surgical 2-file (SoT, 7063 rows) | none |
| 5 | request | #432/#419 | `1c2a364d` | `git ff-merge` full catch-up (app+worker) | none |
| 6 | ips | #433/#404 | `cf5b3271` | surgical 3-file (PII service) | none (D1 cols pre-ALTERed) |
| 7 | gateway | #434/#418 | `9ac562bc` | surgical + migration (ingest boundary) | `e9f0a1b2c3d4` operator_session_id |

**Every prod dir was behind git in a different way** (release-symlink /
flat dir / git-checkout / stale-HEAD partial deploy) — none matched the
ticket's naive "code only, no migration" assumption, so each got a full
divergence audit (container-vs-git manifest + novelty scan) before any
mutation. Notable:
- **rosetta** — prod predated the repo; catch-up applied one benign
  additive migration the container had never received.
- **request** — a `git ff-merge` also shipped merged-but-undeployed
  **FHIR R5 conformance** fixes (#377/#381); `/api/v1/metadata` now emits
  `fhirVersion 5.0.0`. Resolved the long-standing "request runs behind".
- **ips** — prod incoherently diverged; a blanket catch-up would have
  activated spärr patient-facing copy still **pending legal sign-off**, so
  deployed the surgical D1+#422 scope only.
- **gateway** — proved all 31 "modified" working-tree files were
  non-novel (matched real commits) before touching the ingest boundary;
  ran the migration from a throwaway container **before** swapping;
  forwarder verified against the new `operator_session_id` column.

Backups (rollback image tags + source tars + gateway full DB dump) in
`~/backups/predeploy/<service>/` on miserver.

## Known follow-ups

- **Reform tails still open:** **#422** per-reader consent wiring
  (rosetta/cdr2–6/analyse call ips `analysis-filter`); **#408/#423**
  per-repo X2 `X-Operator-Session-Id` adoption; **#415** dashboard
  roles-hack removal + EHDS/consent joins (only the zone-swap shipped).
- **Deploy-surfaced cleanups (2026-07-07, non-blocking):** **#435**
  dashboard `test_auth` SSO-revalidation mock; **#436** cdr1 hygiene
  (prune 3 dead analyse-split files + 17 pre-existing `test_fhir_read`
  fails); **#437** ips full git reconcile (**needs legal sign-off on
  spärr copy first**); **#438** gateway git-HEAD reconcile (stale label
  over a proven-non-novel partial deploy).
- Deferred: **D3 (#406)** spärr inre/yttre reconcile (blocked on ips-team
  confirmation); **S9 (#411)** guided sign-on UI.
- **#424** (gateway's 10 pre-existing broken tests) — **RESOLVED** during
  gateway deploy prep; suite now green, fixes rode along in #434.

## 2026-08-05 — SU admin-page audit + doc reform-sync (phase B)

Audit request: "Is the SU admin page correctly reflecting SSO capabilities?
Is the local manual/documentation up to date?" Findings (read-only, Rule 12/19):

Admin page (su_admin.html) — mostly faithful, but:
1. Orphaned **Service Key Management** JS (lines ~759–848) drives km-* IDs that
   no longer exist in the body → live TypeError on every load; the backend
   endpoints (/api/admin/service-keys[/…/generate]) + KEYED_SERVICES still exist.
   Restore-vs-remove decision → phase A.
2. **Care hierarchy (S8 #410)** not surfaced: create-org form is name-only, no
   parent/internal-external column, though the API supports parent_caregiver_guid
   + is_external and affiliations REQUIRE an internal care unit.
3. **Role/Research-Project registries** have no management UI (panel only
   consumes them as dropdowns).
- external-partners.md was orphaned from nav + download allowlist + admin card.

Phase B done (docs, local only — operator deploys):
- admin-manual.md: corrected the WRONG "Approved → memberships for all requested
  phases (auto-approved)" text to the S9 reality (pending user, zero access,
  SU assigns affiliation+phase then activates); added sections for Affiliations
  & Guided Activation (S9), Care Hierarchy (S8), Role/Research-Project registries,
  External Partners; fixed stale group-type enum → free-form category.
- SSO_Service_Functions_SV.md: added "Åtkomstmodell-reformen (S1–S9)" section;
  updated professional-attribute + SU-functions lists.
- mkdocs.yml: External Partners added to nav; `mkdocs build` regenerated site
  (exit 0; external-partners + admin-manual pages present).
- NOTE: this is LOCAL only. Operator must deploy the rebuilt docs to the server
  per Rule 12/19 (site/ + source .md). Also note progress "Known follow-ups"
  above lists S9 (#411) as deferred — it is in fact DONE + deployed (git log).

Phase A (code/UI: su_admin.html service-key card, care-hierarchy org fields,
registry admin section, ALLOWED_DOCS + docs card wiring) — NEXT.

## 2026-08-05 — SU admin-page reform-sync (phase A) DONE

Closed the 3 gaps + 1 broken remnant found in the phase-B audit:
1. **Service Key Management** — RESTORED the HTML card (matched to the orphaned
   km-* JS + live /api/admin/service-keys endpoints). No more load-time TypeError.
2. **Care hierarchy (S8 #410)** — org list now carries kind/parent; create-org
   form takes an optional parent vårdgivare (validated); NEW /admin/set-org-parent
   inline re-parent per internal org; table shows Vårdgivare/Vårdenhet/External.
3. **Registries** — NEW Roles + Research-Projects CRUD card (create/list/delete)
   against /api/registry/*, with permitted-phase checkboxes on roles.
4. external-partners.md wired into ALLOWED_DOCS + the docs card (nav done in B).

Validation: py_compile + jinja parse clean; test_admin (32) + registry/frontend/
care-hierarchy/affiliation (79) + full test_frontend (36, incl. 2 new hierarchy
tests) all green. LOCAL only — operator deploys su_admin.html + frontend.py per
Rule 12/19 (graceful restart of sso_app; note the sso safe_restart Colima-forward
gotcha in memory before restarting).

Deferred/notes: role EDIT (PUT) not surfaced in the registry card (create+delete
only); affiliation is_admin flag still not sent by the S9 form; org is_external
toggle stays API/Partners-panel only (create-org here is internal-only by design).

## Ticket #707 — `require_organisation` removed, and why it must not come back (2026-09-29)

(Committed as "#709" — the ticket was created afterwards and came back as
#707. See ~/T7_sidewinder/docs/wiring_triage_2026-09-29.md for the mapping.)

The #704 triage found a complete auth decorator in
`app/src/middleware/auth_middleware.py` — "a professional must hold at least
one organisation membership, SU admins bypass" — applied to no route. It was
written before 2026-03-24, deployed uncommitted, and swept into git by the
#365 reconciliation (13adeb4), so there is no ticket and no author's note
recording what it was for.

The triage asked whether a rule somebody intended was going unenforced.
**It is the other way round: applying it would have been a bug.**

The only routes it fits are the four `@require_professional` ones in
`routes/groups.py`, and every one of them is how a professional *obtains* a
membership — `GET /api/groups`, `request-membership`, `request-admin`,
`join-by-invite`. Gating those on already holding one is a permanent lockout
for every new professional. `tests/test_groups.py::TestRequestMembership`
already proves it: its "regular" professional holds no `UserOrganisation`
row and must get a 201.

The rule *is* enforced, just not at this door. The access blob carries
`organization_ids` and every consuming service scopes its rows to it
(Rule 24), so an org-less professional sees nothing anywhere. The SU console
shows the state directly — a red "No org" badge beside a "+ Org" control in
`templates/su_admin.html` — because the intended answer is an administrator
assigning an organisation, not a 403 at the user.

**Changed.** The decorator is gone; a comment block stands in its place
carrying the whole argument, so the next person to notice the gap reads the
reasoning instead of re-adding it. Four tests
(`TestOrgLessProfessionalKeepsTheRoute`) fail if it returns, including one
that asserts the attribute no longer exists.

333 tests pass.

**Not deployed.** This removes dead code and changes no behaviour, and
rebuilding `sso_app` is the highest-blast-radius restart on the platform —
every service validates every request against it. It rides along with the
next sso deploy. Prod disk is therefore one no-op behind git for
`auth_middleware.py`; that is git-ahead, not the prod-ahead divergence
pattern that silently reverts on a pull.

## #704 item 1 — `revoked_tokens` had a pruner and no caller (2026-09-29)

`POST /api/auth/logout` inserts a row into `revoked_tokens` on every logout.
`prune_expired_tokens` in `src/services/jwt_service.py` was written and
correct; nothing called it. The table had been growing since March.

It matters more than the row count suggests: `validate_token` queries this
table **on every request on every service**. CLAUDE.md §11 forbids caching
the access blob, so each service revalidates against sso.pdhc every time,
and each revalidation reads here. This is the platform's hot path.

**A row is dead the moment it expires.** It exists to make `validate_token`
reject a token *before* the token's own `exp`. Once `exp` has passed,
`decode_token` raises `TokenExpiredError` before the revocation check is
reached, so the row can no longer change any answer. No grace margin is
needed either: `expires_at` is written from the token's own `exp` and
compared against the same process's clock, so no database clock is involved
and there is nothing to skew. `test_a_pruned_row_cannot_un_revoke_a_live_token`
pins that argument.

**Added**
- `count_expired_tokens(session)` — read-only, so `--dry-run` is safe to
  point at production.
- `prune_expired_tokens` now returns the number deleted (and still does not
  commit — the caller owns the transaction, matching `revoke_token`).
- `app/scripts/prune_tokens.py` — the caller, in the same standalone-script
  idiom as `create_su.py` and `init_db.py`, since sso.pdhc has no Flask CLI.

Verified against a scratch sqlite database: 3 expired + 1 live →
`--dry-run` reported "4 rows, 3 expired (1 still doing work). Nothing
changed", the real run pruned 3 and kept the live one, and a second run was
a clean no-op.

### Still to do — operator steps, not done here

1. **Deploy.** This ships with the #707 `require_organisation` removal; both
   are waiting on one sso rebuild. Nothing prunes until the script is on the
   server.
2. **First run, dry.** Read the count before deleting anything — the table
   has never been pruned, so the number is the interesting part:
   ```
   docker exec sso_app python scripts/prune_tokens.py --dry-run
   ```
3. **Cron**, alongside request.pdhc's consent reconciler. Daily is ample;
   the rows are small and nothing depends on prompt removal:
   ```
   7 4 * * *  /opt/homebrew/bin/docker exec sso_app python scripts/prune_tokens.py >> ~/logs/prune_tokens.log 2>&1
   ```
   Not installed — a cron entry is a standing change to server state and is
   the operator's call (§15).

## DEPLOYED 2026-09-29 — #707 removal + #704 pruner, one rebuild

Both changes that were waiting for a deliberate sso rebuild are now live.

**Divergence check first.** sso.pdhc's prod directory is not a git checkout,
so rather than trusting the three files being changed, all 52 `.py` files
under `app/src` + `app/scripts` were hashed against the pre-change baseline
(67dca5a). **Prod matched exactly — no server-side drift**, which also
confirmed c696b6e (constant-time `/me/service` compare) was already live.

**Deploy.** Predeploy tar + the rollback image id recorded at
`~/backups/predeploy/sso.pdhc/20260929T104223Z_*`; rollback image
`sha256:fa791ff6…`. Files copied, `py_compile`d, then
`docker-compose up -d --build` from `/usr/local/www/sso.pdhc/app`. Not
`safe_restart.sh` — its `PORTS=(9000-9003)` kill -9 takes out the host side
of Colima's `sso_db` forward — and not `docker restart`, which keeps
create-time env.

**Verified in the new container:** `require_organisation` absent (0), the
removal note present (1), `count_expired_tokens` present (1),
`scripts/prune_tokens.py` shipped (1). Clean gunicorn boot, no errors.
Platform container health identical before and after: 25 healthy, 0
unhealthy, 43 total. `sso.pdhc.se/api/health` 200 in 30 ms, and gateway,
request and onboard all still 200.

**First prune.** Dry run reported **64 rows, 64 expired, 0 still doing
work** — so the delete could not affect any live token. Pruned all 64; a
second dry run reported 0. sso healthy throughout.

Worth stating plainly: 64 rows is small. The finding was right in kind —
nothing had ever pruned the table and it grew without bound — but the rate
is roughly one row per logout, so it was years from being a problem rather
than months. It sits on the hot path, which is why it is worth closing, not
because the table was large.

### Cron INSTALLED 2026-09-29

```
7 4 * * * docker exec sso_app python scripts/prune_tokens.py 2>&1 | while read l; do echo "$(date -u) $l"; done >> /Users/miserver/logs/prune_tokens.log
```

Daily at 04:07 UTC, in miserver's crontab beside the consent reconciler.
Notes on the shape of that line:

- **No `%` anywhere.** In a crontab a bare `%` means a newline and must be
  escaped; a `date +%F` in a cron line is a classic way to install something
  that silently never runs. `date -u` with no format string avoids the trap
  entirely.
- **Timestamped through a `while read` loop** rather than a prefix
  substitution, for the same reason. Without it the log would be undated
  lines with no way to tell when a run happened.
- **Plain `docker`, not an absolute path**, matching the reconciler line —
  the crontab sets `PATH` in its header. The docker context is inherited
  correctly from cron; verified by running the exact line under
  `env -i HOME=... PATH=...`.

The existing crontab was backed up to `~/backups/crontab.bak.<UTC>` before
either edit, and the install refused to proceed unless the backup was
non-empty and contained the known reconciler line. Both prior entries
verified intact afterwards.

Verified end to end: the exact crontab command run under a cron-like
environment exited 0 and wrote
`Tue Sep 29 10:48:50 UTC 2026 revoked_tokens: 0 rows before, 0 pruned, 0 remain.`
The first scheduled run is 04:07 UTC tomorrow.

## 2026-10-07 — #784 SSO reform: landing page, person registry, organisations

Operator-requested reform of the user-facing surfaces. Mostly presentation, but
investigation turned three items into real defects, two of which the existing
337-test suite could not have caught.

### The three defects behind the cosmetic requests

**1. "Export CSV does not work" — it answered 401 for every browser click.**
The admin page linked `<a href="/api/admin/export-users" target="_blank">`.
That route is `@require_auth`, and `require_auth` accepts ONLY an
`Authorization: Bearer` header (`middleware/auth_middleware.py::_get_current_user`).
A browser following a link sends the session cookie and no bearer token, so the
new tab contained `{"error": "authentication_required"}`.

It was an asymmetry, not a mystery. Import works because it already had a
session-authenticated twin at `/admin/import-users` in `frontend.py`; export
never got one. The API route is deliberately **not** loosened — a test now pins
that it still refuses a cookie-only request, so "fixing" this by weakening the
API would fail.

Why no test caught it: the suite exercised the API route *with a token*, where
it works. Nothing exercised the link a human clicks.

**2. The organisation name could never render.** The Person Registry resolved
it with `{% set org_name = o.name %}` inside a nested `{% for %}`. Jinja2
scopes such an assignment to the loop iteration, so `org_name` was always `''`
on the way out and the cell **always** fell back to `org_id[:8]`. Verified
against jinja2 3.1.6 before changing anything rather than assumed. The route
now passes an explicit `org_names` mapping, which also replaces an
O(users x orgs) scan with a lookup. A dangling assignment now reads
"(unknown org abcd1234…)" instead of a bare hex fragment.

**3. Imported accounts kept a known shared password indefinitely.** Not in the
ticket — found while documenting the import template, which has to state that
every imported account is created as `changeme01`. That is only safe to say if
the account must change it, and `force_change_on_next_login` was being left
False. The gate that enforces it (`_force_password_change_gate`) already
existed; import simply never set the flag. Now set, and a test walks an
imported user through `/dashboard` to prove the redirect fires — asserting the
column alone would have proved nothing.

### Delivered

| item | what |
|---|---|
| A1/A2 | platform-standard nav ribbon `PDHC / sso.pdhc`, copied verbatim from the 8 siblings that already carry it. In `base.html`, so every page gets it. sso.pdhc was one of the services that never adopted it. |
| A3 | Platform Services table + Connected Services cards removed, with the ~120-line health prober and the `oath_overview.csv` read behind them |
| A4/A5 | the two cards retitled to the action ("Register as a patient to join the health data registry", "Request access as a healthcare professional") |
| B1 | session-authenticated `GET /admin/export-users` |
| B2 | the file input says "CSV file of people to add:" |
| B3 | "Show template" panel + `GET /admin/users-csv-template`, both generated from one `USER_CSV_COLUMNS` contract shared with the importer and the export, so the three cannot drift |
| B4 | GUID / email / type / name / role packed into one Person cell; 10 columns to 6 |
| B5 | organisation by name (see defect 2) |
| B6 | tooltips on Promote SU / Reset pw / Flush / Del, saying what each does and does not do |
| C1 | Organisations grouped: each vårdgivare with its vårdenheter nested beneath, externals in their own section, and the **spärrgräns** meaning stated — a vårdenhet is the boundary a patient block applies across, so the level is a legal fact and not a label. A unit whose parent guid resolves to nothing is surfaced, not hidden; grouping by parent would otherwise have made it vanish. |
| D1/D2 | Documentation and Service Registry panes removed. The `/docs/download/*` routes are untouched and a test pins that. |
| E1 | registries pane explains what it decides, not what it is |

### Tests

`app/tests/test_sso_reform_784.py` — 24 tests, **22 fail against the untouched
tree** (verified by `git stash`). The 2 that pass either way are deliberate
regression guards: that the API export route still refuses a cookie, and that
removing the Documentation pane did not take the docs routes with it.

`test_frontend.py::TestLandingPage` had `assert 'Platform Services' in html`
— correct for ticket #59, which built it. Inverted to assert absence, because
both sections were rendered from a CSV read that is now gone: if either
returned it would render empty, which looks like an outage rather than a
removal.

**Two test bugs found and fixed in my own tests, both the same mistake:**
anchoring on a bare class name (`org-chip`, `org-section-row`) matched the
CSS rule that defines it, earlier in the document, rather than the markup.
One of them made an assertion pass against a slice of stylesheet. A third
assertion matched the old page's prose "External partners are managed in the
External Partners panel below" and so passed *before* the change — the #729
trap exactly. All three now anchor on `class="..."` and assert structure.

### NOT deployed — Rule 12 / Rule 19

`top_rules.md` reserves web deployment of this service to the operator ("no ssh
or scp from the plan"), and sso.pdhc is the service every other service
revalidates tokens against on every request. Local suite green; deploy awaiting
the operator. No auth behaviour was changed: this is presentation, one missing
session-authenticated route, and one password-policy flag.

### 2026-10-07 — #784 DEPLOYED, and two things the deploy taught

Operator overrode Rule 19 ("deploy it"). Live and healthy:
`{"database":"connected","service":"sso.pdhc","status":"ok"}`. Verified on the
live site: the two new card titles are present, Platform Services and Connected
Services are gone, the PDHC ribbon is there, and `/admin`,
`/admin/export-users` and `/admin/users-csv-template` all 302 for anonymous.
In-container greps confirm the new code is in the image rather than the host
only. Backup: `miserver:~/backups/predeploy/sso.pdhc/20261007T120154Z/`.

**1. The compare step caught a bug in my own deploy script.** It resolved the
live tree from `sso_app`'s compose `working_dir` — `/usr/local/www/sso.pdhc/app`
— and then appended `app/src/...`, so it looked for `.../app/app/src/...` and
reported all four files as "does not exist on the server yet". Had it copied
blindly it would have created a phantom `app/app/` tree, the rebuild and the
health probe would both have passed, and the deploy would have been reported
successful while the service kept serving the old code. The script now resolves
the source root by looking for `src/` under both candidates and refuses to guess.

It was then strengthened past the original design. The useful question is not
"does the server differ from my new file" — it must — but **"does the server
still match what I started from"**. The bundle now carries a `baseline/`
directory straight out of `git show HEAD~1`, and each file is classified
SAFE-REPLACE (server == baseline, so my edits are the only change) or
*** DRIFT *** (server was edited and never committed), which aborts. All four
reported SAFE-REPLACE.

**2. A four-file deploy upgraded every Python dependency.** `requirements.txt`
pins with `>=`, and the `COPY requirements.txt` layer missed cache, so
`--build` resolved the whole stack fresh:

| package | now |
|---|---|
| bcrypt | **5.0.0** (major bump) |
| Flask | 3.1.3 |
| SQLAlchemy | 2.1.3 |
| gunicorn | 26.2.0 |
| PyJWT | 2.15.1 |
| pydantic | 2.13.5 |

This was not intended and is worth knowing: **any `--build` on this service
re-resolves its dependencies.** The bcrypt major bump is the dangerous one — if
its API or hash format had moved, nobody could log in and the failure would look
like "wrong password" rather than a deploy fault. Checked rather than assumed:

* hash/verify roundtrip in-container — 60-char hash, right password True, wrong False
* all 6 stored hashes are `$2b$`, 60 chars, and bcrypt 5.0.0 parses every one
  (returns False for a wrong password instead of raising), so existing logins work
* `GET /api/auth/me/service` with bad credentials returns 401 with the expected
  JSON, not a 500 — the cross-service path every sibling depends on still runs
* SQLAlchemy 2.1.3 is the version that flips the default postgres driver (#711);
  harmless here because the URL pins `+psycopg2` explicitly, and `database:
  connected` confirms it
* no errors in `sso_app` logs since the deploy

Follow-up worth a ticket: pin these dependencies, or accept that every rebuild
of the platform's auth service is also an unreviewed dependency upgrade.

## EPS C3a — #890 answered (2026-11-02)

Decision document: `plans/eps_relative_identity.md`. **No code and no schema
change** — #890 is a decision ticket, and the migration it specifies is
operator-applied per Rule 12/19.

The four answers:

1. **`user_type`**: a third ENUM member `'relative'`, plus a `Relative` profile
   table. Not a synthetic blob like `partner` — `partner` works that way because
   it is a *machine* (client-secret auth); a human login needs `password_hash`,
   `status`, `force_change_on_next_login`, `password_changed_at` and
   `token_revocation_epoch`, all of which exist only on `users`.
2. **Verification**: the account is exactly as weak as a patient's —
   `/api/patient/register` is unauthenticated and its promised config gate does
   not exist (filed as **#904**). So the authority sits in the *grant*, not the
   account: a 256-bit invite token hashed at rest plus a code spoken out of
   band, the pattern onboard.pdhc already uses for its provider window.
3. **Organisation**: none, and the blob OMITS `organization_ids` rather than
   sending `[]` — which is what the patient branch already does, so consumers
   already tolerate it. The grant does not widen org scope; it resolves the
   relative to the patient, whose own path is not org-scoped at all.
4. **Revocation**: three existing mechanisms carry over unchanged; the fourth
   (ending the grant) holds #890's property **only** if the grant is resolved
   from the DB inside `build_access_blob` on every request and never baked into
   the JWT.

Operator ruling recorded (A3, #879): **both parties may REDUCE access; only the
patient may INCREASE it.**

Unblocks #889 (EPS C3) and should reduce its estimate: read-as-patient needs no
new branch in ips's `care_access_policy`, only the blob fields and the audit
distinction between actor (`user_guid`) and subject (`patient_guid`).

Control run: all 18 `file:line` citations in the document were verified by
reading each cited line. **Four were wrong** (off by one or two) and were
corrected, then re-verified.

## #904 — self-enrolment is INTENDED; the docstring was the defect (2026-11-02)

**382 passing**, from 370. Three controls, each failing on its own assertion.

### Step 1 answered itself, and it inverts the ticket's step 2

#904 said everything depended on whether patient self-enrolment is intended in
production. Measured: `frontend.register_patient` serves
`register_patient.html` at `/register-patient`, its docstring reads "Patient
self-registration", and it had **no decorator at all**. So self-enrolment is
intended, by two anonymous paths — and the path with a user interface was the
LESS protected of the two, since the JSON route at least carried a rate limit.

That makes #904's step 2 — "implement the flag the docstring promises, default
closed" — the wrong fix. It would break a real feature. What replaced it is a
matching rate limit on the HTML route, not a gate.

### The most important thing this ticket established is a NON-change

#904 observed, neutrally, that no checksum validation exists. **Acting on that
would be a defect.** The platform requires synthetic personnummer to carry an
INVALID checksum (#405 confinement), so a Luhn check would reject every
synthetic patient the platform creates on purpose — including this module's own
`199001011234` and `200101011234`, both of which fail Luhn by design.

So `test_an_invalid_checksum_is_ACCEPTED` is not a lax test; it is the
confinement rule made enforceable. A source guard refuses a Luhn
implementation, and control 1 added the "obvious" hardening and failed both.

### Step 3

The dead `config = current_app.config` is gone, and the docstring no longer
promises a flag that exists nowhere in `app/src` — verified by searching for
four plausible names, none present.

### Three of my own test bugs, and two were the same mistake

- I picked `200202021234` as a Luhn-FAILING number. It passes. The test's own
  premise guard caught it, which is what a premise guard is for.
- A source guard searching for "luhn"/"checksum" matched **the route's own
  docstring explaining why there is no checksum**. Fixed by parsing with `ast`
  and dropping every docstring first.
- A test asserting the phrase "Dev-mode only flag" was absent from the
  docstring failed, because the new docstring QUOTES the old promise while
  explaining it was false. Asserting the absence of a phrase cannot distinguish
  a claim from a correction, so it now asserts the property: the function reads
  no config flag.

The last two are one instrument error made twice in a single file — a guard
that matches the comment explaining the guard, which is #843's lesson wearing
different clothes.

### Left alone deliberately, filed as #910

The enumeration oracle (both paths reveal whether a personnummer is enrolled)
is rate-limited and otherwise untouched, with a test pinning its current
behaviour: a registration form that cannot say "already registered" cannot be
used. The anonymous GET publishing every organisation's guid, and the duplicate
enrolment implementations, are #910 — both about the same two routes, so they
want fixing together.

## 2026-11-19 — external read grants (2ade96d, 1b8b33f, 039f169)
- SU issues a key `rg.<guid>.<secret>` (sha256 at rest, shown once) to an EXTERNAL partner: patient organisations, targets (cdr1/cdr2/cdr3/ips), legal purpose (statistics / quality_assurance / quality_registry / research + named projects), at most 48 h. The 48 h ceiling is also checked against created_at at validation, so a hand-stretched row is still refused. Revoke takes effect on the next read (targets validate on every request).
- `POST /api/internal/read-grants/validate` (X-SSO-Client-Id/Secret against SERVICE_CREDENTIALS): 200 scope, 401 bad key (unknown grant and wrong secret answer alike), 403 with reason revoked / expired / partner_inactive / cdr_not_granted.
- Two defects found after the first deploy, both invisible to Bearer-only API tests:
  1. the panel fetched organisations from Bearer-only /api/admin/organisations while the page is session-signed → empty picker, no key could be issued. Fixed by rendering the list into the page; tests now go through a session.
  2. no purpose on the grant, so the CDRs asked ips for "research" with no project → ips allows nobody. Fixed: purpose chosen per key (operator decision).
- Tests: test_read_grants.py 21. Suite 466 passed.
- DB: `read_grants` created by scripts/init_db.py (create_all, additive); `purpose_code`, `research_project_guids` added by ALTER (after pg_dump `~/backups/predeploy/sso.pdhc/pre_extread_20261119T141013Z.pgdump`).
- Deployed as overlay image (rollback `sso-app:pre_extread`). Live: InterSystems holds grant 55457741… (statistics; cdr1-3 + ips; Hackathon, Hackathon_klin1, Hackathon_klin2; expires 2026-11-21 14:14Z). The first grant (no purpose) is revoked.

## 2026-11-19 — S9 panel under the SU session + change role in place
- Defect: the SU admin page is signed in by session cookie, but its S9 panel (employments, affiliations, activation) and the role registry fetched Bearer-only /api routes, and nothing put a Bearer in the page (`window.SSO_TOKEN` / cookie `sso_token` are set nowhere). In a browser, Load answered 401: no affiliation could be assigned from the UI. Same shape as the read-grants picker earlier today; every API test is Bearer, so all stayed green.
- Fix: `_get_current_user` accepts the session token when, and only when, the request carries a valid `X-CSRFToken` (a cross-site page can make the browser send the cookie, never the token). Bearer clients unchanged. The page's three header helpers send the token.
- New: `PATCH /api/admin/users/<g>/affiliations/<a>` changes role (+ research projects) in place, same rules as create (shared helper), (person, unit, role) unique → 409, audited `affiliation_update` with from/to. UI: role select + "Byt roll" per affiliation row.
- New: `/admin/set-professional-role` (doctor/nurse/other label on the person), select in the Users table, audited.
- Tests: test_s9_session_ui.py 7 — all through a session; 5 fail with the old middleware (mutation-checked). Suite 473 passed.
- DEPLOYED 2026-11-19 as overlay image FROM the running image (rollback tag `sso-app:pre_s9sess`, files `*.pre_s9sess.<ts>` in /usr/local/www/sso.pdhc/app). Baseline 4/4, health 200, hashes ok; no-auth GET and PATCH 401, forged CSRF header without a session 401, junk Bearer 401, /login 200; siblings 200.

## 2026-11-22 — #1040: second factor for patient accounts + patient link (patient app stage 1, epic #1039)

Built against `~/T7_sidewinder/plans/patient_app_contract.md` s1. LOCAL ONLY: not deployed, no `.env` touched, the `_PATIENTAPP` pair not registered (operator steps: `app/docs/docs/deployment-guide.md`, "Patient app (#1040)").

### What exists now
- **Blob** (patients only, always present): `patient_link` = `{ips_patient_guid, linked_at, linked_by}` or `null`; `second_factor` = `{enrolled, verified, method, verified_at}`. `verified` is a claim in the TOKEN (`sfm`/`sfa`, written only by `issue_token(second_factor=...)`), so a password-only token on an enrolled account says `verified: false`.
- **Second factor**: passkey (`webauthn==2.7.1`) first, TOTP (`pyotp==2.9.0`) as reserve. Login for a patient: password → `/login/second-factor` (NO token until the factor) → verified token. Not enrolled: token without the claim → `/second-factor` to enrol → session token re-issued with the claim. A patient token reaches a service callback only when verified.
- **Patient link**, two entrances, one link step: (1) care creates a patient invite (one-time link, 7 days) and the account is created already linked; (2) a self-registered patient makes a link code (`ABCD-EFGH`, one-time, 7 days, newest only) and care redeems it with the eps patient guid. Who may link: activated professional with an active affiliation to the unit, or SU. One account ↔ one patient both ways. Relink / unlink SU only, with a reason.
- **How patient accounts were created before**: `/register-patient` and `POST /api/patient/register`, both via `services/patient_enrolment.enrol_patient` (#910). Self-registration already existed and is unchanged; the invite path calls the same service. `models/invite.py` is a GROUP-join token and was NOT reused.
- **Secrets at rest** (`services/secret_store.py`): passkey = public key only; TOTP secret Fernet-encrypted (it cannot be hashed; first encryption-at-rest in this repo); invite token and link code as keyed hash (HMAC-SHA256). Keys derived from `SECRET_KEY` by HKDF, so no new secret in `.env` — and rotating `SECRET_KEY` now forces TOTP re-enrolment and voids outstanding invites/codes.
- **DB**: six NEW tables (`webauthn_credentials`, `totp_secrets`, `patient_links`, `patient_link_history`, `patient_invites`, `patient_link_codes`), created by `scripts/init_db.py` (`create_all`, additive). No existing table altered. **This repo has no Alembic**, so there is no revision id / head to report.
- **Routes**: see `app/docs/docs/api-reference.md` "Patient app" and `architecture.md` endpoint map.

### Found while here and fixed
- `GET /login?next=<url>` for an already-logged-in user minted a token and redirected to ANY url — the allowlist was only on the POST branch. A link opened by a logged-in user handed a valid token to that address. Both branches now use the same allowlist. Test + control below.

### Tests
- New: `app/tests/test_patient_app_1040.py`, 32 tests, all through the real routes with auth on (password login at `/login`, real WebAuthn ceremony against a software authenticator verified by py_webauthn, blob read back through `/api/auth/me/service` with service credentials). `audit` is replaced by a recorder so no event reaches the audit FILE.
- `app/tests/test_models.py`: table list +6.
- Suite: **473 passed before** → **505 passed after** (473 + 32), 0 failed.
- **Controls: 42 single-point reverts, each run on a copy of the tree, each made its test fail on an assertion** (none on an import or a crash). The first draft of one control ("verified follows the token") failed on a 500 instead; the mutation was wrong (it left a `None` to subscript), was rewritten, and then failed on the assertion. Two gates are layered so that one revert changes nothing, and were therefore reverted together and said so: SU-only relink (route decorator + service check) and the care form refusing a patient session (three layers).

### Not verified
- **The passkey JavaScript (`static/js/second_factor.js`) has never run in a browser.** The server side is exercised with real signed WebAuthn messages; the browser half (`navigator.credentials`, base64url conversion) is untested, on iPhone/iPad/Mac or anywhere.
- The Docker image was not rebuilt. Wheels for `webauthn`, `pyotp`, `cryptography==50.0.2` and `cbor2` exist for linux/aarch64 py3.12 (checked by `pip download`), but the build itself was not run.
- `init_db.py` was not run against Postgres; the tables were only created on SQLite by the tests. Unique constraints and `ON DELETE CASCADE` therefore have not been seen on Postgres.
- `scripts/test_endpoints.sh` got five no-auth probes; the script was not run.

### Known gaps, not fixed
- ~~`/login` (the HTML form) has no rate limit and there is no account lockout on wrong passwords.~~ Closed, see "login rate limit and lockout" below.
- ~~SSO cannot check that an eps patient guid exists or is listed at the unit.~~ Closed by the eps check, next section.
- An account with no factor enrols one with the password alone (trust on first use); an SU reset re-opens that.
- No recovery codes: a lost device is an SU reset.
- TOTP enrolment shows the key as text and an `otpauth://` link, no QR code.
- No SU panel for relink / unlink / reset: API only.
- Deleting a user (`DELETE /api/admin/users/<guid>`) relies on the database's `ON DELETE CASCADE` for the new tables; not exercised on Postgres.

## 2026-11-22 — #1040: the eps check on patient links (operator decision, on top of 98e3cf9)

The risk named above — a wrong eps guid at linking shows one patient another patient's tasks — is now checked. LOCAL ONLY, not deployed.

### What exists now
- `app/src/services/eps_client.py`: one call, `GET {EPS_BASE_URL}/api/v1/patients/<guid>/clinics` with `Authorization: ApiKey <EPS_API_KEY>`. No default URL.
- Called at the three points a guid enters: invite creation, link-code redemption, SU relink (`PUT /api/admin/patient-links/<user_guid>` now takes an optional `care_unit_guid`; existence always, unit when named). The guid must exist in eps and the patient must be listed at the unit.
- Fails closed, by name; nothing is written and a link code is not burned: `eps_not_configured` 503, `eps_unavailable` 503 (no answer, timeout, 401/403, 3xx, 5xx, a 200 that is not a list, a 404 that is not eps's own), `patient_not_found` 404, `patient_not_at_unit` 409. Audited as `patient_link_refused` with the reason.
- eps is asked only AFTER the affiliation / SU gate (and, for a code, a valid code), so nobody outside the gate learns whether a guid exists; a test asserts eps receives no call at all in those cases.
- Dev opt-out `EPS_LINK_CHECK_DISABLED`, honoured only under `FLASK_ENV=development` (the repo's existing dev switch); `create_app` refuses to start with it otherwise, and the run-time check ignores it too.

### Identifier spaces — verified, not assumed
Read in `ips.pdhc/gateway/app/models/clinic.py`: a clinic has its own `guid` (eps's row id, NOT an SSO identifier) and `organisation_guid`, documented there as "the sso organisation this clinic IS" and repeated by `to_dict()` as `care_unit_guid`. SSO's care-unit guid is `organisations.guid`. So the two are the same space through that field, and SSO compares with `care_unit_guid`/`organisation_guid`, never with `guid`. A test lists a patient at a clinic whose own `guid` equals the SSO unit guid and expects a refusal. Not verified against DATA: I did not look at production rows, so whether every production clinic has `organisation_guid` filled is unknown (one without it matches no unit, i.e. refuses).

### Which eps gate applies
`@require_auth` only (`ips.pdhc/gateway/app/services/auth_service.py`). Its `ApiKey` branch admits any key that is active, not revoked and not expired; a key with no user becomes a transient service-account user; no scope is consulted on this route (`require_scope` is not applied). So a plain key with no scopes is admitted and eps needs NO change for the check to work.

### Two things in eps the check cannot see (eps not edited; reported to the coordinator)
1. `GET /api/v1/patients/<guid>/clinics` joins `patient_clinic_assignments` without the `ended_at IS NULL` filter (`active_only()`), so a patient who has left a unit still counts as listed. "Active assignment" is therefore only as good as that route.
2. The route also resolves a FHIR `resource_id` and does not echo the platform guid, so SSO cannot tell which identifier it was given. A `resource_id` would pass and be stored; patientapp would then find no tasks (fails empty).

### Tests
- `app/tests/test_patient_app_1040.py`: 32 → 76 tests. Only `eps_client._http_get` is patched (a fake eps returning eps's own response shapes); the earlier 32 now run through the real check too.
- Suite: 505 before → **549 passed** after, 0 failed.
- Controls: 20 new single-point reverts, all failing on an assertion (one is `DID NOT RAISE` from `pytest.raises`). First run, 11 of the 20 failed on a `KeyError` instead: the tests indexed `['error']` on a body that, with the check removed, was a success. The tests were changed to compare `(status, .get('error'))` and all 20 then failed on the comparison. The earlier 42 controls were re-run afterwards: all 42 still fail on an assertion.

### Not verified
- No call was made to a real eps. The response shapes and the 404 body are read from the eps source in the local `ips.pdhc` checkout, which I did not compare with what is deployed.
- That `https://eps.pdhc.se` is the right production `EPS_BASE_URL` (taken from the workspace handbook's rename note).
- Accepting an invite does not re-ask eps (the guid was checked at invite creation, up to 7 days earlier). Deliberate; say if it should.

## 2026-11-22 — #1040: login rate limit and password lockout, all user types (operator decision, on top of a51fa2f)

LOCAL ONLY, not deployed.

### What exists now
- **Rate limit on the HTML `POST /login`**: the existing `rate_limit` decorator, 20/min, same as `/api/auth/login`. Only the POST counts; loading the page is free. What the mechanism actually does (read in `middleware/rate_limit.py` and `app.py`): the client is `request.remote_addr`; in production `ProxyFix(x_for=1)` sets it from the last `X-Forwarded-For` entry, i.e. what nginx saw; the log is in memory per gunicorn worker (two workers → about 40/min, reset at restart); and it is ONE allowance per address across all rate-limited routes. The caveat is written at the decorator line in `routes/frontend.py`.
- **Lockout in ONE place**, `auth_service.authenticate_user`, which both doors call: 5 consecutive wrong passwords lock password login for the account for 15 minutes; success resets; a failure older than 15 minutes no longer counts. State in the new table `login_lockouts` (database, not memory), created by `init_db.py`.
- **No enumeration**: unknown email, wrong password and locked account all return `None` from `authenticate_user`, so both doors answer identically; bcrypt is run in all three (dummy hash for an unknown email — it was NOT before: an unknown email returned without hashing, a timing oracle). Unknown emails create no row.
- **Visible to SU and audited**: `login_locked`, `login_refused_locked`; `GET /api/admin/login-locks`; `POST /api/admin/users/<guid>/unlock-login` (audited `login_unlock`). `scripts/unlock_login.py <email>` for when no SU can log in.
- **Not usable for a permanent lockout — what I chose**: time-based only, no escalation, and attempts made while locked are neither counted nor extend the lock, so hammering a locked account does not keep it locked. What remains, stated: an attacker who knows an address can re-lock it every 15 minutes with five wrong passwords, an SU's included. That is inherent in an account-keyed lock.
- The TOTP lock on the second step is unchanged.

### Tests
- New `app/tests/test_login_lockout_1040.py`, 9 tests through `POST /login` and `POST /api/auth/login`, clock injected (`login_lockout._now`), no sleeps, audit recorded not written.
- Suite: 550 before → **559 passed**, 0 failed (550 + 9; `test_models.py` table list +1).
- Controls: 16 single-point reverts, all failing on an assertion.
- "Comparable timing" is asserted by COUNTING bcrypt calls (one per attempt in every case), not by measuring time.
- The indistinguishability of the RESPONSE has no revert of its own: it follows from `authenticate_user` returning `None` in all three cases; the test compares the full API body and the full HTML page (CSRF token masked) across unknown / wrong / locked-wrong / locked-right.

### Not verified
- How the client address looks in production: I did not read the nginx config (operator-owned), so whether `X-Forwarded-For` is set, and whether anything sits in front of nginx, is unknown. If clients collapse into one address the rate limit will 429 everybody.
- `init_db.py` / the new table on Postgres. NOTE the ordering risk: once this code is deployed, every password login reads `login_lockouts`; if the table is missing, login fails with a 500. Run `init_db.py` before traffic.
- `scripts/unlock_login.py` was not run; the function it calls is tested.

## 2026-11-22 — #1049: patient self-registration (patient app v2, contract s7.1)

Built against `~/T7_sidewinder/plans/patient_app_contract.md` s7.1 (s1, s6 still apply). LOCAL ONLY: not deployed, no `.env` touched, no call to a live service.

**What changed**
- ONE service for both doors, `services/patient_enrolment.py::register_patient` (`/register-patient` and `POST /api/patient/register`): given/family name, personnummer, email (login), optional mobile (Swedish, normalised to `+467…`), care unit (registration list, narrowed by `PATIENT_REGISTRATION_UNITS`), password.
- eps `POST /api/v1/patients/self-register` (`services/eps_client.py::self_register`, `Authorization: ApiKey`). 201 -> account + `patient_link` (`linked_by: self-registration`, unit) in one transaction; 409 -> account UNLINKED; unreachable/unconfigured/odd -> form error, nothing created; a commit failure after eps created the patient rolls back and is audited.
- Uniform outcome: one page / one `202` body for duplicate, linked and unlinked; duplicates are not sent to eps, hash the password anyway, and every uniform answer is held to `PATIENT_REGISTRATION_MIN_SECONDS`.
- `PATIENT_REGISTRATION_SYNTHETIC_ONLY` (default true): a VALID check digit is refused ("Piloten tar bara emot testpersonnummer."). 10/12 digits and a real date required (`services/personnummer.py`). Applies to invite acceptance too.
- `?next=` kept only if `_is_allowed_callback` accepts it; carried to the **Logga in** link.
- Blob: `patient_link.care_unit_guid` (column already existed from #1040), `display_name` (new table `patient_profiles`).
- First login: #1040 already sent an unenrolled patient to enrolment before any service token. Gap closed: `POST /api/auth/login` with `next` no longer mints a handshake token for a patient.
- Swedish, patient-friendly registration page and result page.

**Tests**
- New `app/tests/test_patient_registration_1049.py`: 58 tests, real routes, auth on, blob through `/api/auth/me/service`; eps faked only at `eps_client._http_post` (`tests/eps_register_fake.py`). Personnummer synthetic; the one valid number used is Skatteverket's published test number (to show the refusal), never printed.
- Updated to v2 semantics (they encoded what s7.1 replaces): `test_patient_enrolment_910.py`, `test_patient.py::TestPatientRegister`, `test_self_registration_904.py` (the "enumeration oracle is still there" class is inverted: the product decision it waited for was taken; the flag-name guard allows the three named, read config keys), `test_frontend.py` (2), `test_patient_app_1040.py` (journey test: eps 409 -> link code), `test_models.py` (table list).
- Controls: 21 mutations, each reverting one change; every one makes its tests FAIL on an assertion (no other exception type). Record: `results/2026-11-22T12-38-07Z_results/controls_1049.txt`.
- Full suite before: 559 passed. After: **617 passed** (559 + 58 new; the updated tests keep their count), 0 failed. Record: `results/2026-11-22T12-38-07Z_results/pytest_full_1049.txt`.

**Operator, at deploy (not done)**: give SSO's eps key the scope `patients:self-register`; set `PATIENT_REGISTRATION_UNITS`; run `scripts/init_db.py` (creates `patient_profiles`). eps must have shipped s7.2 first. Deviations: `[v2 sso]` lines in the contract.

## 2026-11-22 — #1050 open registration closed
- `PATIENT_SELF_REGISTRATION` (default false): `/register-patient` shows "Du behöver en inbjudan", `POST /api/patient/register` answers 403 `registration_closed`; nothing is created and eps is not called. Register links hidden while closed.
- Tests: `tests/test_registration_closed_1050.py` (8; mutation control: 5 fail with the guard removed). Suite 629 passed.

## 2026-11-22 — #1050 step 2: invitation carries the name; personnummer checked with eps (LOCAL, not deployed)
- `POST /api/patient-links/invites` takes `given_name` + `family_name` (both or neither); new table `patient_invite_details` (`init_db.py` creates it; no column changes).
- `/patient-invite/<token>`: "Inbjudan från <unit>" + the name; the typed personnummer must be eps's (eps `identifier-match`, scope `patients:identifier-match`; sso never reads the number). Mismatch = form error, counted, audited without the number; 5 misses close the invite. eps down = "Försök igen om en stund", not counted.
- The name becomes `patient_profiles` (`display_name`). After the passkey the browser goes to `{PATIENTAPP_URL}/auth/login`.
- User guide, admin manual, API reference, architecture rewritten for invite-only (self-registration documented as closed by default; the link-code path kept for already-existing unlinked accounts, which the code still offers).
- Tests: `tests/test_patient_invite_1050.py` (9); `test_patient_app_1040.py` FakeEps answers identifier-match; `test_models.py` lists the new table. Suite 629 -> 638 passed. 4 mutation controls (S1-S4), each fails on an assertion. Loopback e2e with eps, dashboard and patientapp: 18/18.
- Operator, at deploy (not done): `scripts/init_db.py` (new table, BEFORE the code); eps key scope via `plans/patientapp_deploy/ops/pa7_invite_scope.sh` (workspace repo); no new `.env` key. `PATIENTAPP_URL` must be set (not verified on the server; blank = the patient stays on sso after the passkey, as before), `EPS_*` as for #1040/#1049.

## 2026-11-24 — #1045: SU second-factor reset issues a one-time re-enrolment code (operator decision "engångskod i display"; LOCAL, not deployed)
- The gap (security review): after `POST /api/admin/users/<guid>/second-factor/reset` the patient's next password login enrolled a new factor with the password ALONE, so anyone holding the password between the reset and the real patient's login could take the account over. The docstring called this deliberate; it is now closed.
- Now the reset also issues a one-time code, returned ONCE (JSON `reenrolment_code` + `message` "Visas bara en gång. Lämna koden till patienten efter att du har kontrollerat vem det är.", `Cache-Control: no-store`) and shown once on a new SU page (button **Återställ 2FA** on patient rows of `/admin` -> `POST /admin/second-factor-reset`, rendered, never flashed). Never logged or audited.
- Format: 10 chars from `ABCDEFGHJKMNPQRSTVWXYZ23456789` (the link-code alphabet), shown `XXXXX-XXXXX`, ~49 bits, `secrets.choice`. Stored as `secret_store.keyed_hash(SECRET_KEY, 'second-factor-reenrolment', '<user_guid>:<code>')` only.
- Expiry 72 h (spans a weekend without a second call; guessing is bounded by the 5 tries, not the expiry). Single use (conditional `UPDATE ... WHERE used_at IS NULL`). 5 wrong entries void it (atomic `UPDATE failed_attempts = failed_attempts + 1`, committed at once — the 2377eb5/cc29b24 pattern). A new reset deletes the row and writes a new one, so the old code and any grant from it die.
- Gate (fail closed): while a row is open (`completed_at` NULL) and no factor is enrolled, a patient password login gets NO token, only `/login/reenrol-code`; the handshake mints nothing; `POST /api/auth/login` answers `403 reenrolment_code_required`; the enrolment routes refuse any session without the `sf_reenrol` grant (bound to user + row guid, 30 min). The right code gives the unverified token + grant; enrolling a passkey/TOTP sets `completed_at`. One refusal text for unknown/wrong/expired/used/void; the reason goes to the audit only.
- Audit: `second_factor_reset` (+ `reenrolment_guid`, expiry), `second_factor_reenrol_code_refused` (reason), `..._locked`, `..._used`, `second_factor_reenrolment_complete`.
- Schema: NEW table `second_factor_reenrolments` (`src/models/second_factor_reenrolment.py`), created by `scripts/init_db.py` (`create_all`, additive). No column changes, no `.env` key.
- Docs: architecture (patient login + blueprint table), api-reference, admin-manual, user-guide (EN + SV), deployment-guide (SECRET_KEY rotation also voids these codes).
- Tests: `tests/test_reenrolment_code_1045.py` (12); `test_patient_app_1040.py::test_su_reset_removes_factors_and_ends_sessions` now expects `/login/reenrol-code`; `test_models.py` lists the new table. Suite 641 -> 653 passed. Mutation controls: gate reverted 10 failed; counter in Python 1; expiry removed 1; void check removed 1 (with the UPDATE filter too, 2); single-use check removed 0 — the conditional `UPDATE ... WHERE used_at IS NULL` refuses on its own, so that check is a redundant layer; with both removed 1 failed. Record: `app/results/*_results/1045_reenrolment_code.txt`.
- Tests in the new file: reset returns the code once (format, no-store, only a 64-char hash stored, 72 h); code never in audit or log; password alone after reset gets no token, cannot enrol, no handshake token, JSON login 403; a token without the code cannot enrol; the right code lets this session enrol and lifts the gate; the code works once; wrong code refused and counted; 5 wrong void it; concurrent wrong codes still void it; expired refused; a new reset replaces the old code and its grant; the SU page shows the code once, not in a flash.
- Operator, at deploy (not done): (1) `scripts/init_db.py` in the sso app container BEFORE the new code; (2) deploy the code. Accounts reset BEFORE this deploy and not yet re-enrolled have no row and so are NOT gated — find them (patient accounts with no factor that appear as `target_guid` in `second_factor_reset` audit events) and reset them again to issue a code. The www.pdhc.se copies (`pdhc/docs/sso/operator.html`, `technical.html`) are built from these markdown files and need the usual rebuild (separate repo, not done).

## 2026-11-24 — #1054 (record.pdhc stage 2, sso part): HSA-id and legitimation (LOCAL, not deployed)
- Schema: NEW table `professional_qualifications` (`src/models/professional_qualification.py`): `professional_guid` (unique, FK `professionals.guid`, deleted with the professional through an ORM cascade), `hsa_id` (unique when set), `legitimation`, `legitimation_verified` (false), `updated_at`, `updated_by_user_guid`. A table, not columns on `professionals`, so `scripts/init_db.py` (create_all) is the whole migration — the #1045/#1050 convention (this repo has no Alembic; the older column additions were hand-run SQL in `scripts/migrations/`).
- Rules (`src/services/professional_qualification.py`): HSA-id = `SE` + 10 digits + `-` + 1–18 `[A-Z0-9]`, max 31, stored upper-case. D8 pilot rule `HSA_ID_SYNTHETIC_ONLY` (default true): the serial part must start with `HSA_ID_SYNTHETIC_PREFIX` (default `SYNT`), so a real-looking HSA-id is refused (`hsa_id_not_synthetic`). Legitimation = one of Socialstyrelsen's 22 legitimationsyrken (ASCII codes, Swedish names), or none. `legitimation_verified` cannot be set (no HOSP lookup in the pilot) and is reset to false when legitimation changes.
- Set by SU only: `PUT /api/admin/users/<guid>/qualification` (+ a second SU check in the service) and a form on each professional's row of the SU page (`/admin/set-professional-qualification`). 409 `hsa_id_taken` from the check and from the unique index (race). Audited `set_professional_qualification` with from/to per field.
- Blob (`/api/auth/me` and `/me/service`): `hsa_id`, `hsa_id_synthetic`, `legitimation`, `legitimation_verified`, always present for a professional (also while activation is pending), NOT in `LEGACY_BLOB_FIELDS`. `affiliations[].role` (role per unit) was already there (S6) and is now pinned by a test. Also in `GET /api/admin/users`. Not added to the CSV export (fixed column contract) nor to `practitioner_to_fhir` (unused).
- Tests: `tests/test_professional_qualification_1054.py` (31).

## 2026-11-24 — #1059 (record.pdhc stage 6b, sso part): patient extract endpoint (LOCAL, not deployed)
- `GET /api/v1/patient-extract/<eps patient guid>` per `plans/record_pdhc_extract_contract.md` (`src/services/patient_extract.py`, route in `routes/patient_access.py`). Door: the professional's own Bearer only (the SU page session is refused; no service key). Gate: SU; or an activated professional with an active `doctor`/`nurse` affiliation to a unit where eps lists the patient (`eps_client.listed_units`, the invite check's eps call, factored out of `verify_patient`; no dev opt-out). Outside: 404 `not_found` (same as unknown); patient token 403; must_change_password 403; eps down/unset 503 (fails closed).
- Sections (non-empty only): `account` (the CURRENTLY linked account), `second_factors`, `invites`, `patient_link` (history event by event + the account's link codes), `reenrolments`. A previously linked account appears only as a guid in the history. One version per row (sso keeps no history), said in `notes`. `Cache-Control: no-store`. No rate limit (sso's limiter shares one bucket per IP across endpoints).
- Never: `SECRET_COLUMNS` = users.password_hash, patients.personnummer, totp_secrets.secret_enc, webauthn_credentials.credential_id/public_key, patient_invites.token_hash, patient_link_codes.code_hash, second_factor_reenrolments.code_hash. A test fails if a table in `TABLES_READ` gets a secret-looking column not listed.
- Audit: `patient_extract` on every call (outcome ok/refused, reason, patient, basis, counts per section), unauthenticated calls included.
- Tests: `tests/test_patient_extract_1059.py` (26).

**Suite**: before 653 (HEAD in a clean copy: 652 + `test_create_app`, which needs the repo's `.env` and passes in the tree); after **710 passed**, 0 failed (653 + 31 + 26). Record: `app/results/2026-11-24T17-00-00Z_results/`.

**Controls** (28 mutations, each reverting one change; `controls_1054_1059.txt`): every one fails its tests on an assertion, except two that are layers by design and pass ALONE — C2a (the `@require_su` decorator removed: the service's own SU check still refuses; both removed C2c: 2 fail) and C3a (the app-level HSA uniqueness check removed: the unique index still gives 409; both removed C3b: 2 fail). Blob not emitted 5; IntegrityError not mapped 1; format check permissive 19; synthetic rule off 2; legitimation list off 1; verified not reset 1; no cascade 1; fields in LEGACY_BLOB_FIELDS 1; audit removed 1. Extract: any professional passes 13; role filter off 1; eps listing ignored 4; eps failure allowed 6; password hash / TOTP secret / credential id / invite token hash / personnummer in the body 1 each (the secret test); refusals not audited 10; session accepted 1; earlier account shown under old patient 1; must_change_password unchecked 1; unactivated passes 1. Four tests were tightened after the first run so they fail on an assertion rather than KeyError/IndexError/an uncaught IntegrityError (C1, C3c, C9, E10 rerun).

**Operator, at deploy (not done)**: (1) `pg_dump`; (2) `python scripts/init_db.py` in the sso app container BEFORE the code (creates `professional_qualifications`; without it every professional's `/me/service` is a 500); (3) deploy the code. No `.env` key needed (`HSA_ID_SYNTHETIC_ONLY`/`_PREFIX` default to the pilot values). The extract uses the existing `EPS_BASE_URL`/`EPS_API_KEY`, no new eps scope. www.pdhc.se doc copies need the usual rebuild (separate repo).

## 2026-11-25 — #1055 (record.pdhc stage 3, sso part): second factor for PROFESSIONALS (LOCAL, not deployed)
- Decision D4 (a signing needs a second factor). This uses the #1040 mechanism, models (`webauthn_credentials`, `totp_secrets`, `second_factor_reenrolments`) and pages. **No new table, no schema change, no new `.env` key.**
- Enrolment: `/second-factor` serves any logged-in account (it was patients only). For a professional it is titled "Säkerhet / andra faktor", with a card on the Dashboard linking to it. Passkey and/or TOTP work as they do for patients. It is **optional**: a professional with no factor logs in exactly as before.
- Login (`second_factor_ui.professional_needs_step` = enrolled OR SU reset pending): an enrolled professional gets no token for the password alone. `/login` goes to `/login/second-factor`, and after the factor the session and service tokens carry the claim. `POST /api/auth/login` with `next` gives a 302 to `/login?next=` with no token (audited `login_sent_to_second_factor`); without `next` it gives a token with `verified: false`. A logged-in handshake carries the session's claim, or steps up first. SU admins are user_type professional and follow the same rule.
- Blob: `second_factor` = {enrolled, verified, method, verified_at} for every professional (also while activation is pending), same semantics as for patients (verified = THIS token), not a legacy field. Patients unchanged.
- SU reset: the **Återställ 2FA** button and `/admin/second-factor-reset` now also reset professionals (the JSON route already accepted any user). Same code, but the text says "personen". One deliberate difference: for a professional the right one-time code ENDS the reset (`complete_reenrolment` at redeem), so the account goes back to "no factor" and password login. Adding a new factor is offered, not required. Waiting for a new enrolment, as a patient must, would lock a professional out of every PDHC service once the 30-minute grant lapsed. Before the code is typed: no token (HTML), 403 `reenrolment_code_required` (JSON).
- Unchanged by design: the user cannot remove their LAST factor (a professional too); after enrolling, only an SU reset removes it.
- Tests: `tests/test_professional_second_factor_1055.py` (11). Two older tests changed on purpose: `test_patient_app_1040.py::test_professional_blob_is_unchanged` became `..._has_no_patient_link` (a professional's blob now has `second_factor`), and `test_reenrolment_code_1045.py` now expects the SU page to reset a professional (200) instead of refusing.
- Suite: before 710 (clean HEAD copy: 709 passed + `test_create_app`, which needs the repo `.env`); after **721 passed, 0 failed**. Record: `app/results/2026-11-25T12-00-00Z_results/`.
- Revert controls (12, each reverting one change; `controls_1055.txt`), and every one fails tests. M1 blob 10; M2 pages patient-only 8; M3 HTML login step 4; M4 handshake claim 1; M5 JSON login 2; M6 code ends professional reset 1; M7 SU page professional reset 1; M8 reset text 2; M9 needs_step ignores enrolment 5; M10 page heading 1; M11 login template `is_patient` 1 (the patient-text test); M12 dashboard link 1.
- Deploy (not done): code only. `WEBAUTHN_RP_ID`/`WEBAUTHN_ORIGIN` already serve the patient passkeys and are used unchanged. If they are unset, the page shows only TOTP. No init_db step.

## EPS C3a — #890 BUILT (2026-12-15)

Decision doc plans/eps_relative_identity.md is now IMPLEMENTED (it was answered 2026-11-02 but not coded). The companion ips.pdhc side (#889 PatientProxyGrant) was already built; this adds the SSO identity it depends on.

**What shipped (code):**
1. `relative` as a third `user_type` (models/user.py) + `Relative` profile model (FHIR RelatedPerson), mirroring patient/professional.
2. `build_access_blob` relative branch — IDENTITY ONLY (§1): `{user_type:relative, user_guid, relative_guid, display_name, fhir_resource_type}`. Deliberate omissions (§3): no `organization_ids` (omitted, not []), `build_affiliations_for_blob` never called, `is_su_admin` False. This is exactly what eps `require_patient_or_proxy` keys on (`user_type==relative`).
3. `POST /api/relative/register` — weak-baseline account (§2): email+password+display_name, no org, no personnummer, no default access.

**Tests:** app/tests/test_eps_relative_identity_890.py — 13 pass (model incl cascade; blob identity-only + the three ABSENCE controls; /me over real login; register 201/400/400/409). Regression: test_auth + test_patient* (105) and admin/service/blob/partner (-k, 135) all green; blob and enum change broke nothing. Results: results/2026-12-15T10-08-27Z_results/.

**Operator step (Rule 12/19) — NOT YET APPLIED:** app/scripts/migrations/890_add_relative_user_type.sql. On an EXISTING sso DB (prod + any local Postgres volume) run `ALTER TYPE user_type_enum ADD VALUE IF NOT EXISTS 'relative'` (must NOT be inside a transaction) + `CREATE TABLE IF NOT EXISTS relatives`. A FRESH DB gets both from create_all(). Until applied on the running DB, a relative account cannot be created there.

**DEFERRED (not in #890 core):** the invite-token / room-code redemption flow of plan §2 that binds a relative ACCOUNT to a specific GRANT out of band (spans ips<->sso). Not needed to demonstrate the EPS anomaly end to end; the account+grant+proxy-read path works without it. #904 (unauthenticated patient register) remains separate.

**Unblocks Full wire for the Esther sim:** create Mutter & Papi relative accounts -> Elias (patient login) grants each a PatientProxyGrant in eps -> they read Elias extract as proxy (read-only, revocable live).

## EPS C3b cease (#1101) — sso side BUILT (2026-12-15)

Completes the "delegation withdrawn when the patient app ceases" rule. ips side (system-revoke + archived belt) already committed on eps-c3b-1101-proxy-invite.

- EVENT cascade: patient_link.su_unlink now calls eps system_revoke_proxy for the unlinked patient (best-effort; a cascade failure is logged and never breaks the unlink). Account-close of a patient should call the same (future: wire deactivate_user when a patient-close path exists).
- ABANDONMENT sweep: services/proxy_inactivity.sweep + `flask revoke-inactive-proxies [--days 365] [--apply]`. Activity = users.last_login_at (set on login) or created_at. Dry run by default. Uses eps idempotent system-revoke.
- users.last_login_at added (migration 1101_add_last_login_at.sql, operator).
- eps_client.system_revoke_proxy (ApiKey, scope patients:proxy-admin).

Tests: test_proxy_cease_1101.py 7 pass (eps_client 200/500/not-configured; unlink cascade + fail-soft; sweep inactive-only + dry-run). Regression: test_auth + relative + 890 (52) green. Patient suites running.

OPERATOR: apply 1101_add_last_login_at.sql; the EPS_API_KEY sso uses must carry scope patients:proxy-admin; schedule `flask revoke-inactive-proxies --apply` (e.g. daily).

---

#1101 follow-up (2026-12-16) — blob patient_guid must be the linked ips guid.
Found with the first real patient-app patient (Elias): "Anhöriga" → "något gick
fel"; eps logged GET /api/v1/patient/proxy-grants → 404 "Patient record not found
in IPS". Root cause: build_access_blob set blob['patient_guid'] = sso
patients.guid (random uuid4), but eps require_patient resolves it directly
against ips PatientIndex.guid. The two differ when care creates the ips patient
first (the normal invite path): Elias sso 49a3fc17 vs ips 153a7dbe. sso held the
right value all along on patient_links.ips_patient_guid. Fix: when a link exists,
blob['patient_guid'] = link.ips_patient_guid; unlinked still falls back.
Affected ALL eps calls from the patient app (Anhöriga, #1072 forms, extract),
hidden because #1072 was never tested end-to-end with a real patient.

Tests: test_patient_guid_from_link_1101.py 2 pass (proven to FAIL without the
fix). test_models EXPECTED_TABLES +'relatives' (#890 drift). Full suite 753 pass.
Deployed to sso prod 2026-12-16: overlay image FROM sso-app:pre1101guid + COPY
the one file (no pip, no dep drift); release dir updated so a future --build
keeps the fix; rollback image sso-app:pre1101guid + file backup. Verified:
/api/health 200, Elias live blob patient_guid == 153a7dbe (== link.ips), siblings
(eps/dashboard/patientapp) 200.

---

#1103 (2026-12-16) — capture the relative's own personnummer at registration.
Mutter created a relative account via redeem with NO personnummer; relatives
table lacked the column. Needed so BankID can bind later (verifies against the
person's own pnr). Added: Relative.personnummer VARCHAR(13) NULL + migration
1103; relative_web.normalise_personnummer (SHAPE + valid DATE only — not the
Luhn check digit, which ips owns and which synthetic data fails by design, #990;
accepts synthetic AND real, refuses malformed); register now requires it and
stores YYYYMMDD-NNNN; relative_redeem.html gained a register-only pnr field with
the 12-digit no-bindestreck lay UX (as the patient invite). BankID integration
hangs off this anchor, not in scope.

Tests: 4 new in test_relative_redeem_1101.py (requires pnr, strips dash, stores
normalised, rejects malformed) — all proven to FAIL without the fix; 2 existing
updated (field now present/required). Full suite 755 pass. Deployed to sso prod
2026-12-16: migration applied (ALTER TABLE relatives ADD COLUMN), overlay image
FROM sso-app:pre1103 + COPY the 3 files (no pip), release dir updated, rollback
image sso-app:pre1103 + file backups. Mutter backfilled: personnummer
19901111-2428 (valid synthetic, +5 rule). Verified: health 200, guid fix intact,
siblings (eps/dashboard/patientapp) 200.

---

QC Batch #3 hardening (2026-12-29, branch fix/qc-batch3-sso-hardening) —
DEBT-45..48 from the pdhc-knowledge sso.pdhc repo card. sso freeze lifted by
Martin (INV-07, 2026-12-29). Not merged, not deployed (review first).

- DEBT-46: merged origin/fix-blob-patient-guid-1101 (#1101 blob patient_guid,
  #1103 relatives.personnummer) — the code live on the Mac mini — cleanly.
- DEBT-45: app/.dockerignore (the build context) + root .dockerignore exclude
  .env, .env.*, .env.bak*, *.bak*, *.pre*, tests/; .gitignore likewise.
  A rebuild purges the .env.bak* files baked into the live sso_app image.
- DEBT-47: /api/public/organisations/<g>/members returns no email (contract-web
  calls it without a credential and only uses user_guid, names, role; a blank
  name becomes "Unnamed professional" so its `|| m.email` fallback is never
  reached). /api/public/group-leaders drops is_su_admin. /api/public/
  access-request answers 202 with one generic body for new AND known emails
  (no 409 "Email already registered"); a known email stores nothing and is
  audited as access_request_existing_email.
- DEBT-48: partner/read-grant writes on a session cookie need a valid
  X-CSRFToken (Bearer unchanged, reads unchanged; the SU page already sends
  it). Credentialed CORS only on /api/* (/fhir/* without credentials, HTML
  none). Password change (API + web) bumps token_revocation_epoch and issues
  a fresh token for the caller (API: additive `token` field; web: session
  updated). require_service_key compares UTF-8 bytes (non-ASCII -> 401, not
  500). The generic Exception handler no longer echoes str(e).
  .env.example documents INTERNAL_SERVICE_KEY, KEYAUTH_SERVICE_*,
  HEALTH_CHECK_INTERVAL (the last two are read by config.py but not copied
  into app.config by create_app() — noted there, not changed).
- UI: micro-text floor 0.8rem (was 0.65–0.75rem), visible focus rings
  (:focus-visible + no `outline: none` on inputs). Delete-user and 2FA-reset
  already had confirm(); every confirm() naming a person/group is now built
  with |tojson in a single-quoted attribute (an email or group name with `'`
  could break out of the JS string before), delete-user text made explicit.
- Migrations 1101_add_last_login_at.sql and 1103_add_relative_personnummer.sql
  are both idempotent (ADD COLUMN IF NOT EXISTS). This file records 1103 as
  applied in prod on 2026-12-16; 1101 is unverified here.

Tests: new app/tests/test_qc_sso_hardening.py (members/leaders/access-request,
partner + read-grant CSRF on cookie, CORS scope, password-change revocation
API + web, non-ASCII service key, generic 500, confirm escaping, .dockerignore
/.gitignore). Updated: test_public.py (202, no 409), test_read_grants.py
(session issue sends X-CSRFToken). Full-suite result: see the commit message.
