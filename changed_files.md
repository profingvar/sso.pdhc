# Changed Files Tracking

All edited files listed with full path (Rule 17).

---

| Date       | File                          | Action  |
|------------|-------------------------------|---------|
| 2026-04-16 | sso.pdhc/app/src/app.py       | Ticket #74 (#58 followup): re-applied HTTPException pass-through in `@app.errorhandler(Exception)` that had been lost when local was synced server→local during #70. Added `from werkzeug.exceptions import HTTPException` import + `if isinstance(e, HTTPException): return e` before generic 500 branch. Deployed via scp + SIGHUP on master pid 1142 (no restart). Verified: `curl https://sso.pdhc.se/no-such-path` was 500, now 404; sso /api/health still 200; contract/plan/dashboard/rosetta SSO-dependent /health still 200. |
| 2026-04-16 | sso.pdhc/app/oath_overview.csv | Ticket #73: fixed `cgm.pdhc.pdhc.se` → `cgm.pdhc.se` (duplicate subdomain typo) + added 4 missing rows (cdr, dashboard, rosetta, forms) so the services-overview table covers every active pdhc service. Health URLs pulled from CLAUDE.md §3 (cdr/dashboard/rosetta use /healthz, forms uses /api/health). Deployed via scp; local and server sha match 6593e531. Server backup `/tmp/oath_overview.server.bak.20260416T201631Z.csv`. |
| 2026-03-18 | claude1/CLAUDE.md             | Created |
| 2026-03-18 | claude1/readme.md             | Updated — fixed folder structure, references, missing models, start.sh location |
| 2026-03-18 | claude1/progress.md           | Created |
| 2026-03-18 | claude1/changed_files.md      | Created |
| 2026-03-18 | claude1/open_questions.md     | Created — CTO review questions, answered by operator |
| 2026-03-18 | claude1/readme.md             | Rewritten — incorporated all 14 CTO review decisions |
| 2026-03-18 | claude1/progress.md           | Updated — new step numbering to match revised plan |
| 2026-03-18 | claude1/readme.md             | Updated — added docs/ folder, Phase 12 documentation (7 docs), Phase 13 hardening |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 12/13 steps added |
| 2026-03-18 | claude1/.gitignore            | Created |
| 2026-03-18 | claude1/app/requirements.txt  | Created |
| 2026-03-18 | claude1/app/.env.example      | Created |
| 2026-03-18 | claude1/app/.env              | Created (not committed) |
| 2026-03-18 | claude1/app/Dockerfile        | Created |
| 2026-03-18 | claude1/app/docker-compose.yml | Created |
| 2026-03-18 | claude1/start.sh              | Created |
| 2026-03-18 | claude1/app/safe_restart.sh   | Created |
| 2026-03-18 | claude1/app/src/__init__.py   | Created |
| 2026-03-18 | claude1/app/src/app.py        | Created (stub for Phase 1) |
| 2026-03-18 | claude1/app/src/models/__init__.py | Created |
| 2026-03-18 | claude1/app/src/routes/__init__.py | Created |
| 2026-03-18 | claude1/app/src/services/__init__.py | Created |
| 2026-03-18 | claude1/app/src/fhir/__init__.py | Created |
| 2026-03-18 | claude1/app/src/middleware/__init__.py | Created |
| 2026-03-18 | claude1/app/tests/__init__.py | Created |
| 2026-03-18 | claude1/app/tests/conftest.py | Created |
| 2026-03-18 | claude1/app/tests/test_foundation.py | Created |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 1 complete |
| 2026-03-18 | claude1/initial_sql_design.txt | Created |
| 2026-03-18 | claude1/app/src/db.py         | Updated — session management, request scope, context manager |
| 2026-03-18 | claude1/app/src/models/user.py | Created |
| 2026-03-18 | claude1/app/src/models/patient.py | Created |
| 2026-03-18 | claude1/app/src/models/professional.py | Created |
| 2026-03-18 | claude1/app/src/models/organisation.py | Created |
| 2026-03-18 | claude1/app/src/models/user_organisation.py | Created |
| 2026-03-18 | claude1/app/src/models/group.py | Created |
| 2026-03-18 | claude1/app/src/models/membership.py | Created |
| 2026-03-18 | claude1/app/src/models/group_proposal.py | Created |
| 2026-03-18 | claude1/app/src/models/leader_request.py | Created |
| 2026-03-18 | claude1/app/src/models/access_request.py | Created |
| 2026-03-18 | claude1/app/src/models/invite.py | Created |
| 2026-03-18 | claude1/app/src/models/revoked_token.py | Created |
| 2026-03-18 | claude1/app/src/models/__init__.py | Updated — register all models |
| 2026-03-18 | claude1/app/scripts/init_db.py | Created |
| 2026-03-18 | claude1/app/scripts/create_su.py | Created |
| 2026-03-18 | claude1/app/tests/test_models.py | Created |
| 2026-03-18 | claude1/app/src/config.py      | Created |
| 2026-03-18 | claude1/app/src/app.py         | Updated — full factory with config, DB, middleware |
| 2026-03-18 | claude1/app/src/services/jwt_service.py | Created |
| 2026-03-18 | claude1/app/src/services/audit_log.py | Created |
| 2026-03-18 | claude1/app/src/middleware/auth_middleware.py | Created |
| 2026-03-18 | claude1/app/src/middleware/csrf.py | Created |
| 2026-03-18 | claude1/app/src/middleware/cors.py | Created |
| 2026-03-18 | claude1/app/src/middleware/rate_limit.py | Created |
| 2026-03-18 | claude1/app/tests/test_core.py | Created |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 2+3 complete |
| 2026-03-18 | claude1/app/src/services/auth_service.py | Created — authenticate_user, build_access_blob, hash/verify password |
| 2026-03-18 | claude1/app/src/routes/auth.py | Created — login, me, me/service, logout, change-password |
| 2026-03-18 | claude1/app/src/app.py         | Updated — registered auth blueprint |
| 2026-03-18 | claude1/app/src/middleware/auth_middleware.py | Updated — per-request cache fix for _get_current_user |
| 2026-03-18 | claude1/app/tests/test_auth.py | Created — 20 tests for auth API |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 4 complete |
| 2026-03-18 | claude1/app/src/routes/patient.py | Created — register, registry-status |
| 2026-03-18 | claude1/app/src/app.py         | Updated — registered patient blueprint |
| 2026-03-18 | claude1/app/tests/test_patient.py | Created — 13 tests for patient API |
| 2026-03-18 | claude1/app/tests/test_auth.py | Updated — rate limit reset in fixture |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 5 complete |
| 2026-03-18 | claude1/app/src/routes/groups.py | Created — groups, membership, admin, invites (8 endpoints) |
| 2026-03-18 | claude1/app/src/app.py         | Updated — registered groups blueprint |
| 2026-03-18 | claude1/app/tests/test_groups.py | Created — 22 tests for group API |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 6 complete |
| 2026-03-18 | claude1/app/src/routes/admin.py | Created — 16 SU admin endpoints |
| 2026-03-18 | claude1/app/src/app.py         | Updated — registered admin blueprint |
| 2026-03-18 | claude1/app/tests/test_admin.py | Created — 31 tests for admin API |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 7 complete |
| 2026-03-18 | claude1/app/src/routes/public.py | Created — public/catalog API (4 endpoints) |
| 2026-03-18 | claude1/app/src/app.py         | Updated — registered public blueprint |
| 2026-03-18 | claude1/app/tests/test_public.py | Created — 12 tests for public API |
| 2026-03-18 | claude1/progress.md           | Updated — Phase 8 complete |
| 2026-03-18 | claude1_sso/app/src/routes/frontend.py | Created — frontend blueprint (landing, login/logout, dashboard, SU admin, group admin, onboarding, docs) |
| 2026-03-18 | claude1_sso/app/src/templates/base.html | Created — PDHC Layout Standard base template |
| 2026-03-18 | claude1_sso/app/src/templates/login.html | Created — login page with SSO handshake |
| 2026-03-18 | claude1_sso/app/src/templates/dashboard.html | Created — dashboard per role |
| 2026-03-18 | claude1_sso/app/src/templates/su_admin.html | Created — SU admin panel |
| 2026-03-18 | claude1_sso/app/src/templates/group_admin.html | Created — group admin panel |
| 2026-03-18 | claude1_sso/app/src/templates/register_patient.html | Created — patient registration |
| 2026-03-18 | claude1_sso/app/src/templates/request_access.html | Created — professional access request |
| 2026-03-18 | claude1_sso/app/src/templates/request_join.html | Created — request group membership |
| 2026-03-18 | claude1_sso/app/src/templates/suggest_group.html | Created — suggest new group |
| 2026-03-18 | claude1_sso/app/src/templates/join.html | Created — join by invite |
| 2026-03-18 | claude1_sso/app/src/templates/change_password.html | Created — change password |
| 2026-03-18 | claude1_sso/app/src/templates/docs.html | Created — docs download page |
| 2026-03-18 | claude1_sso/app/src/templates/landing.html | Created — landing/service list |
| 2026-03-18 | claude1_sso/app/src/app.py     | Updated — registered frontend blueprint |
| 2026-03-18 | claude1_sso/app/tests/test_frontend.py | Created — 32 frontend tests |
| 2026-03-18 | claude1_sso/app/requirements.txt | Updated — removed pytest-flask (caused session cache interference) |
| 2026-03-18 | claude1_sso/progress.md        | Updated — Phase 9 complete |
| 2026-03-18 | claude1_sso/app/src/fhir/capability_statement.py | Created — CapabilityStatement endpoint + FHIR blueprint |
| 2026-03-18 | claude1_sso/app/src/fhir/schemas.py | Created — FHIR R5 schema helpers (patient, practitioner, organization, group) |
| 2026-03-18 | claude1_sso/app/src/services/fhir_validator.py | Created — FHIR R5 validator using fhir.resources |
| 2026-03-18 | claude1_sso/app/src/app.py     | Updated — registered FHIR blueprint |
| 2026-03-18 | claude1_sso/app/oath_overview.csv | Created — service registry CSV with schema header |
| 2026-03-18 | claude1_sso/app/tests/test_fhir.py | Created — 20 FHIR compliance tests |
| 2026-03-18 | claude1_sso/app/tests/test_admin.py | Updated — oath_overview.csv backup/restore in fixture |
| 2026-03-18 | claude1_sso/progress.md        | Updated — Phase 10 complete |
| 2026-03-18 | claude1_sso/app/tests/conftest.py | Updated — comprehensive shared fixtures for all roles |
| 2026-03-18 | claude1_sso/app/scripts/test_endpoints.sh | Created — endpoint test script against capability statement |
| 2026-03-18 | claude1_sso/progress.md        | Updated — Phase 11 complete |
| 2026-03-18 | claude1_sso/app/docs/mkdocs.yml | Created — MkDocs Material config |
| 2026-03-18 | claude1_sso/app/docs/docs/index.md | Created — documentation landing page |
| 2026-03-18 | claude1_sso/app/docs/docs/architecture.md | Created — system context, data model, auth flows, decision tree |
| 2026-03-18 | claude1_sso/app/docs/docs/api-reference.md | Created — all API endpoints with examples |
| 2026-03-18 | claude1_sso/app/docs/docs/integration-guide.md | Created — downstream service integration guide |
| 2026-03-18 | claude1_sso/app/docs/docs/admin-manual.md | Created — SU and group admin operations |
| 2026-03-18 | claude1_sso/app/docs/docs/deployment-guide.md | Created — local dev and server deployment |
| 2026-03-18 | claude1_sso/app/docs/docs/user-guide.md | Created — professional and patient workflows |
| 2026-03-18 | claude1_sso/progress.md        | Updated — Phase 12 complete |
| 2026-03-18 | claude1_sso/changed_files.md   | Updated — Phase 12 files tracked |
| 2026-03-18 | claude1_sso/app/src/app.py      | Updated — security headers, cookie security, MAX_CONTENT_LENGTH |
| 2026-03-18 | claude1_sso/progress.md        | Updated — Phase 13 complete, all phases done |
| 2026-03-18 | claude1_sso/changed_files.md   | Updated — Phase 13 files tracked |
| 2026-03-18 | start.sh                       | Updated — renamed formserviceFHIR → sso.pdhc, fixed python3 → python for venv |
| 2026-03-18 | app/src/templates/base.html    | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/landing.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/change_password.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/dashboard.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/docs.html    | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/group_admin.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/join.html    | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/login.html   | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/register_patient.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/request_access.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/request_join.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/su_admin.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/templates/suggest_group.html | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/src/fhir/capability_statement.py | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/.env                       | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/.env.example               | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/safe_restart.sh            | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/scripts/test_endpoints.sh  | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/tests/conftest.py          | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/tests/test_frontend.py     | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/docs/mkdocs.yml            | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/docs/docs/index.md         | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/docs/docs/integration-guide.md | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/docs/docs/api-reference.md | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | initial_sql_design.txt         | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | progress.md                    | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | readme.md                      | Updated — renamed formserviceFHIR → sso.pdhc |
| 2026-03-18 | app/docs/docs/subservice-onboarding.md | Created — comprehensive subservice onboarding & acceptance specification |
| 2026-03-18 | app/docs/mkdocs.yml            | Updated — added subservice-onboarding + pre-deployment-checklist to nav |
| 2026-03-18 | app/docs/docs/pre-deployment-checklist.md | Created — comprehensive pre-deployment checklist (keys, secrets, first login, all config) |
| 2026-03-18 | app/src/routes/frontend.py     | Updated — added subservice-onboarding + pre-deployment-checklist to ALLOWED_DOCS |
| 2026-03-18 | app/src/templates/su_admin.html | Updated — added documentation download section |
| 2026-03-18 | pack_deploy.sh                 | Created — builds deployment tarball excluding venv, .env, .git, caches |
| 2026-03-18 | server_deploy.sh               | Created — server-side deployment script (unpack, venv, deps, DB init, gunicorn) |
| 2026-03-19 | nginx_implement_server19March.md | Created — generic nginx server installation guide (isolated environment) |
| 2026-03-19 | app/scripts/server_backup.sh   | Created — full server backup script (files + DB dump to ~/backups) |
| 2026-03-19 | app/src/app.py                 | Updated — ProxyFix middleware, WTF_CSRF_SSL_STRICT, db import fix |
| 2026-03-19 | start.sh                       | Updated — Colima socket, venv auto-create, gunicorn daemon, health check |
| 2026-03-19 | start.sh                       | Updated — comprehensive pre-flight checks, auto-start Colima/Docker, dc wrapper, DB timeout, keep-alive loop |
| 2026-03-19 | start.sh                       | Updated — Colima auto-recovery: 3 attempts, force-stop stale VM, delete+recreate on 2nd failure, clean Lima socket/pid files |
| 2026-03-19 | start.sh                       | Updated — runs fully in background, no blocking loop, exits after health check |
| 2026-03-19 | stop.sh                        | Created — graceful shutdown: gunicorn, port cleanup, docker-compose down |
| 2026-03-24 | app/src/services/auth_service.py | Updated — added `organisation_warning` flag to access blob for org-less professionals |
| 2026-03-24 | app/src/middleware/auth_middleware.py | Updated (prev session) — added `@require_organisation` decorator |
| 2026-03-24 | app/src/routes/admin.py         | Updated (prev session) — added user-org assignment/removal API endpoints |
| 2026-03-24 | app/src/routes/frontend.py      | Updated (prev session) — added org column + assign/remove org UI handlers |
| 2026-03-24 | app/src/templates/su_admin.html | Updated (prev session) — org column, assign/remove buttons in admin panel |
| 2026-03-25 | app/src/config.py              | Updated — added HEALTH_CHECK_INTERVAL config var (default 300s) |
| 2026-03-25 | app/src/app.py                 | Updated — added /api/service-health endpoint (server-side aggregated health checks) |
| 2026-03-25 | app/src/templates/su_admin.html | Updated — 3 health dots per service (API/DB/Frontend), cyclic polling via setTimeout |
| 2026-03-25 | app/requirements.txt           | Updated — added requests>=2.32.0 for server-side health checks |
| 2026-03-25 | app/.env                       | Updated — added HEALTH_CHECK_INTERVAL=300 |
| 2026-04-05 | app/src/models/organisation.py | Updated — added push_endpoint_url, push_secret columns |
| 2026-04-05 | app/src/routes/public.py       | Updated — include push_endpoint_url in public org listing |
| 2026-04-05 | app/src/routes/admin.py        | Updated — org PUT endpoint, push-config GET endpoint |
| 2026-04-05 | app/src/middleware/auth_middleware.py | Updated — added require_service_key decorator |
| 2026-04-05 | app/src/config.py              | Updated — added INTERNAL_SERVICE_KEY config |
| 2026-04-05 | app/src/routes/internal.py     | Created — internal service-to-service push-config endpoint |
| 2026-04-05 | app/src/app.py                 | Updated — registered internal blueprint, CSRF exempt |
| 2026-04-14 | app/src/templates/landing.html | Updated — status-dot probe tries `mode:'cors'` + JSON parse first, driving the dot from the service's `status`/`database` fields. Falls back to `mode:'no-cors'` reachability for services that haven't enabled CORS on /health yet. Ticket #38. |
| 2026-04-14 | app/src/templates/landing.html | Follow-up — relaxed CORS probe to match `app.py::_check_one_service`: services returning `{"status":"ok"}` without a `database` field (plan.pdhc, contract.pdhc) now show green with `API ok · DB not reported`, instead of red `Degraded: DB unknown`. Reload + screenshot from user revealed the regression. |
| 2026-04-15 | app/src/templates/dashboard.html | Renamed dashboard card "Organisations" → "Assigned Organisations" (clarifies it's the user's assignments, not a directory). Ticket #42 part 1. |
| 2026-04-15 | app/src/templates/su_admin.html | Org listing first table now shows Name only; GUID moved to the row's `title` attribute (hover-tooltip). SU still has GUID access for debugging without it dominating the visual. Ticket #42 part 2. |
| 2026-04-15 | app/src/models/user.py | Added `force_change_on_next_login: bool DEFAULT FALSE` and `password_changed_at: datetime NULL`. Ticket #43. Schema delta applied on server via `ALTER TABLE users ADD COLUMN IF NOT EXISTS …` (no alembic in sso.pdhc). |
| 2026-04-15 | app/src/routes/admin.py | `POST /api/admin/users/<guid>/reset-password` (SU-only) — generates a 16-char alphanumeric temp password (~95 bits entropy, shell-safe charset), sets `force_change_on_next_login=True`, stamps `password_changed_at`, returns plaintext temp pw **once** (never persisted). Accepts optional `{temp_password}` override. Ticket #43. |
| 2026-04-15 | app/src/routes/auth.py | `/api/auth/login` now includes `must_change_password` in the JSON response (and `?must_change_password=1` in the SSO-handshake redirect). `/api/auth/change-password` clears the flag on success + stamps `password_changed_at`. Ticket #43. |
| 2026-04-15 | app/src/services/auth_service.py | `build_access_blob` exposes `must_change_password` so sibling services' /me/service validations can honour the SU-forced reset too. Ticket #43. |
| 2026-04-15 | app/src/routes/frontend.py | Added `/admin/reset-password` HTML form handler (SU-only, flashes plaintext temp pw once for out-of-band hand-off). Added `before_app_request` gate that redirects logged-in users with `force_change_on_next_login` to `/change-password` (skips /api/*, /static/*, /change-password itself, /login, /logout). Cleared flag + stamped `password_changed_at` in the existing page-level change_password() handler. Ticket #43. |
| 2026-04-15 | app/src/templates/su_admin.html | Added "Reset pw" button per user in the Actions column, with confirm + reminder that the temp password is shown once. Ticket #43. |
| 2026-04-15 | app/src/models/user.py | Added `token_revocation_epoch: datetime NULL`. Ticket #44. Nullable so pre-existing tokens remain valid; SU bump → all outstanding tokens rejected on next use. Schema delta applied via `ALTER TABLE … ADD COLUMN IF NOT EXISTS`. |
| 2026-04-15 | app/src/services/jwt_service.py | `validate_token` now loads the subject user and, if `token_revocation_epoch` is set, rejects tokens with `iat < epoch` (raises `TokenRevokedError`). Handles naive-UTC datetimes from Postgres `timestamp without time zone`. Ticket #44. |
| 2026-04-15 | app/src/routes/admin.py | `POST /api/admin/users/<guid>/flush-sessions` (SU-only) — bumps `token_revocation_epoch` to `now()`, audit-logs, returns the new epoch. Ticket #44. |
| 2026-04-15 | app/src/routes/frontend.py | `/admin/flush-sessions` HTML form handler (SU-only) — same mechanic as the API route; refuses to flush the SU's own sessions to avoid self-logout. Ticket #44. |
| 2026-04-15 | app/src/templates/su_admin.html | Added "Flush" button per user (alongside Reset pw) with confirm modal. Ticket #44. |
| 2026-04-15 | app/src/routes/admin.py | `DELETE /api/admin/organisations/<guid>` (SU-only): hard-blocks with 409 when patients still reference the org (lists count + up to 5 sample patient GUIDs); cascades UserOrganisation and ALL AccessRequest rows (pending and decided — history survives in audit log). Plus `GET /api/admin/organisations/<guid>/dependents` helper for UI counts. Ticket #45. |
| 2026-04-15 | app/src/routes/frontend.py | `/admin/delete-organisation` HTML form handler mirrors the API logic (hard patient-block, cascades UserOrg+AccessRequest, audit). `admin_page()` now enriches each organisation with `patient_count` / `user_assignment_count` / `access_request_count` for the confirm modal. Ticket #45. |
| 2026-04-15 | app/src/templates/su_admin.html | Organisations table now columns Name / Users / Patients / Requests / Actions. Delete button per row with confirm showing the cascade counts; disabled (with tooltip) when `patient_count > 0`. Ticket #45. |
| 2026-04-15 | app/src/models/user_phase.py | Created — `UserPhase` junction (user_guid, phase, granted_by_guid, granted_at) with `UniqueConstraint('user_guid','phase')`. `PHASE_NAMES = ('planning','request','provider','analysis')` matches group_type_enum so `build_access_blob` can union group-derived and direct grants without name translation. Ticket #46. |
| 2026-04-15 | app/src/models/__init__.py | Registered `UserPhase` with `Base.metadata`. Ticket #46. |
| 2026-04-15 | app/src/services/auth_service.py | `build_access_blob.effective_phases` now unions approved-group-derived phases AND direct `UserPhase` grants. Direct-phase query wrapped in try/except so a missing `user_phases` table degrades gracefully. Shape of `effective_phases` unchanged — downstream services unaffected. Ticket #46. |
| 2026-04-15 | app/src/routes/admin.py | Three new SU-only endpoints: `GET /api/admin/users/<guid>/phases` (lists with source `direct` vs `via_group:<name>`), `POST /api/admin/users/<guid>/phases {phase}` (idempotent grant), `DELETE /api/admin/users/<guid>/phases/<phase>` (revoke — flags `still_implicit_via_group` in response). Ticket #46. |
| 2026-04-15 | app/src/routes/frontend.py | `/admin/grant-phase` + `/admin/revoke-phase` HTML form handlers (SU-only, audit-logged). `admin_page()` now enriches each professional user with `direct_phases: list[str]` and `group_phases: list[{phase,group_name}]` for the template, and passes `phase_names` for the grant dropdown. Ticket #46. |
| 2026-04-15 | app/src/templates/su_admin.html | New "Phases" column in users table. Direct grants rendered as removable green pills with `×`; group-derived as blue pills tagged `(grp)` with the group name in the title attribute. Per-user `+ Phase` dropdown + Grant button. Ticket #46. |
| 2026-04-15 | sso_db schema delta | Server-side: `CREATE TYPE phase_enum AS ENUM ('planning','request','provider','analysis')` + `CREATE TABLE user_phases (...)` with `uq_user_phase`. Idempotent backfill from approved memberships populated 13 rows (planning:3 / request:4 / provider:3 / analysis:3). Gunicorn master pid 1142 HUPed → worker 32291; health green. Ticket #46. |
| 2026-04-15 | app/src/routes/frontend.py | `group_admin_page()` now loads per-admin-group member rosters with each member's orgs (with names), direct phases, and group-derived phases. Four new SU-only routes: `/group-admin/{assign-org,remove-org,grant-phase,revoke-phase}` mirror the `/admin` equivalents but redirect back to `/group-admin` so SU can manage groups + orgs + phases without leaving the pane. Ticket #47. |
| 2026-04-15 | app/src/templates/group_admin.html | New per-group "Members" card listing approved members with org pills (green `×` remove for SU) and phase pills (direct green + group-derived blue `(grp)`). Add-org dropdown + grant-phase dropdown per row, visible only when `current_user.is_su_admin`. Non-SU group admins see read-only pills + keep existing invite/decide flows. Ticket #47. |
| 2026-04-15 | app/docs/docs/api-reference.md | Updated /me + /me/service + change-password sections for must_change_password (#43), token_revocation_epoch 401 (#44), and effective_phases union (#46). Added 5 admin endpoints: POST /admin/users/<guid>/reset-password, POST .../flush-sessions, GET/POST .../phases, DELETE .../phases/<phase>. Ticket #56. |
| 2026-04-15 | app/docs/docs/architecture.md | Added force_change_on_next_login, token_revocation_epoch, UserPhase to ER diagram. Updated both blob JSON examples with must_change_password. Added sequence diagrams for forced-password-reset (#43) and bulk-session-flush (#44). Middleware stack step 4 now mentions the epoch check. Ticket #56. |
| 2026-04-15 | app/docs/docs/admin-manual.md | New SU sections: Forcing a Password Reset (#43), Flushing User Sessions (#44), Managing Direct Phase Grants (#46). Audit-trail list extended to cover new admin actions. Ticket #56. |
| 2026-04-15 | app/docs/docs/subservice-onboarding.md | §4.2 now explicitly forbids blob caching (with rationale). New §4.7 (must_change_password handling) and §4.8 (401-on-epoch handling). Error-handling table + acceptance tests (F13–F15) + Phase C checklist (C.7–C.9) extended. Ticket #56. |
| 2026-04-15 | app/docs/docs/integration-guide.md | `authorize_professional_action()` now short-circuits on must_change_password (before SU bypass). Error-handling table adds #44 + #43 rows. New Troubleshooting subsection for common caching/grant-source pitfalls. Ticket #56. |
| 2026-04-15 | app/docs/docs/deployment-guide.md | First-Run checklist now verifies users.force_change_on_next_login, users.token_revocation_epoch, user_phases table presence. Added "Downstream services must not cache the access blob" warning alongside BOOTSTRAP warning. Ticket #56. |
| 2026-04-15 | app/docs/docs/pre-deployment-checklist.md | New Section J: Downstream Service Compatibility (#43, #44, #46) — J.1 per-request blob validation, J.2 must_change_password, J.3 flush-sessions, J.4/J.5 direct phase grant/revoke. Ticket #56. |
| 2026-04-15 | app/docs/docs/user-guide.md | New end-user section under "Changing Your Password": "When an Admin Resets Your Password" explains the auto-redirect-to-change-password flow and contrasts with session-flush. Ticket #56. |
| 2026-04-15 | app/src/services/auth_service.py | Ticket #57: decoupled `effective_phases` from group_type. Now sourced exclusively from `UserPhase` grants; groups are orthogonal category metadata. `build_access_blob.groups[]` entries keep `group_type` as a free-form category label but never feed phase access. Shape of `effective_phases` unchanged — field name + membership check semantics preserved. |
| 2026-04-15 | app/src/models/user_phase.py | Ticket #57: docstring now describes `UserPhase` as the **sole** source of phase access (previously shared with group-derived union). PHASE_NAMES values unchanged. |
| 2026-04-15 | app/src/routes/admin.py | Ticket #57: `decide_access_request` no longer auto-creates phase memberships on approval. Response now includes `requested_phases_pending_su_grant` so the approving SU sees which phases need explicit grant calls. |
| 2026-04-15 | app/src/routes/frontend.py | Ticket #57: `admin_decide_access_request` mirrors the admin.py decoupling (no auto-grant on approval). Flash message instructs SU to grant phases explicitly. `admin_page()` now surfaces `requested_phases` on each AccessRequest row for the decision UI. |
| 2026-04-15 | app/src/templates/su_admin.html | Ticket #57: "Type" column on All Groups / Group Proposals renamed to "Category" with tooltip clarifying no phase-access implication. Explanatory paragraph. Access Requests table gained a "Requested" column showing `requested_phases` as badges. |
| 2026-04-15 | app/scripts/phases_migration_report.py | Created. Read-only CLI listing `(user_guid, email, phase, via_group_guid, via_group_name)` for users who previously held a phase via group membership but have no matching `UserPhase` row. SU reviews + grants explicitly; no auto-backfill. Ticket #57. |
| 2026-04-15 | app/tests/test_auth.py | Ticket #57: seed_data now explicitly adds `UserPhase(user=pro, phase='planning')`. New `test_me_effective_phases_ignores_group_type` verifies that a user with approved membership in a `planning`-typed group but no UserPhase row has `effective_phases == []`. |
| 2026-04-15 | app/tests/test_admin.py | Ticket #57: `test_approve_access_request_creates_user` now asserts `requested_phases_pending_su_grant` in the response. New `test_approve_access_request_does_not_grant_phases` confirms approval does NOT create UserPhase or any new Membership rows. |
| 2026-04-15 | app/tests/test_models.py | Bumped EXPECTED_TABLES to 13 (adds `user_phases`) and imported UserPhase so Base.metadata.create_all registers it. Fixed stale count from #46. |
| 2026-04-15 | app/docs/docs/architecture.md | Ticket #57: `effective_phases` section rewritten from "union of group-derived + direct grants" to "direct UserPhase grants only; groups are orthogonal category metadata". ER diagram `Group.group_type` annotated as category label that does NOT confer phase access. |
| 2026-04-15 | app/docs/docs/api-reference.md | Ticket #57: Blob field table entry for `effective_phases` updated to "direct UserPhase grants only". Admin endpoints rewritten: GET phases no longer returns `group_derived_phases`; DELETE phase no longer mentions "group-derived branch" preserving the phase. |
| 2026-04-15 | app/docs/docs/admin-manual.md | Ticket #57: Managing Phase Grants section rewritten — direct UserPhase is the sole source of phase access; access-request approval no longer auto-grants phases; reference to `scripts/phases_migration_report.py`. |
| 2026-04-15 | app/docs/docs/subservice-onboarding.md | Ticket #57: §4.2 blob field table for `effective_phases` + `groups` updated. Groups documented as orthogonal category metadata, never to be treated as phase-access signals. |
| 2026-04-15 | app/docs/docs/integration-guide.md | Ticket #57: code comment on phase check rewritten for decoupled model. Troubleshooting row added: user approved into a planning-typed group but without `planning` phase access is expected behaviour (#57). |
| 2026-04-15 | app/docs/docs/pre-deployment-checklist.md | Ticket #57: Section J gained J.6 (groups do NOT grant phases), J.7 (access-request approval does not auto-grant), J.8 (pre-#57 migration review via `phases_migration_report.py`). |
| 2026-04-15 | app/docs/docs/user-guide.md | Ticket #57: Dashboard legend clarifies groups = organisational metadata, phases = access. "Requesting Group Membership" admonition: joining a group does not grant phase access. Access-request section explains SU grants phases explicitly as a separate step after approval. |
| 2026-04-15 | app/docs/docs/deployment-guide.md | Ticket #57: First-run checklist gained items for `effective_phases` decoupling verification and access-request approval not auto-granting. |
| 2026-04-16 | app/src/app.py | Ticket #58: `handle_exception` now short-circuits for `werkzeug.exceptions.HTTPException` (returns `e` unchanged), so 404/405/403/etc. keep their native status + response instead of being coerced into 500 by the catch-all handler. Imports `HTTPException` at module top. |
| 2026-04-16 | app/tests/test_frontend.py | Ticket #58: added `test_nonexistent_route_returns_404` and `test_wrong_method_returns_405` to `TestDocsPage`, guarding against any future change that re-routes HTTPException subclasses through the generic 500 branch. |
| 2026-04-16 | app/src/templates/landing.html | Ticket #59: committed the provider-grid rewrite (two sections: "Platform Services" + "Connected Services") that had been sitting as uncommitted drift. Switches service-health probe from `no-cors` (false-green) to `cors` + JSON with `no-cors` fallback; drives each dot from the real `status` / `database` fields. |
| 2026-04-16 | app/tests/test_frontend.py | Ticket #59: `test_landing_renders` now asserts 'Platform Services' and 'Connected Services' landmarks instead of the pre-rewrite 'Registered Services' string. |
| 2026-04-16 | app/src/models/group.py | Ticket #60: renamed `group_type` column → `category`; loosened the 4-value Enum to `String(64)` so SU can invent new category labels without a schema migration. Docstring + `__repr__` updated. |
| 2026-04-16 | app/src/models/group_proposal.py | Ticket #60: same rename + enum→varchar on the proposed-group model. |
| 2026-04-16 | app/src/models/user_phase.py | Ticket #60: PHASE_NAMES comment rewritten — phases live in their own enum here and are decoupled from group categories. |
| 2026-04-16 | app/src/services/auth_service.py | Ticket #60: access-blob group dict key renamed `group_type` → `category`; source attr `group.group_type` → `group.category`. |
| 2026-04-16 | app/src/fhir/schemas.py | Ticket #60: FHIR Group resource uses `urn:pdhc:group-category` as the coding system (was `group-type`); code/display sourced from `group.category`. |
| 2026-04-16 | app/src/routes/admin.py | Ticket #60: `list_user_phases` and phase-revoke handlers read `group.category`; `list_group_proposals` emits `category`; approving a proposal creates `Group(category=proposal.category)`. Docstrings note post-#57/#60 semantics. |
| 2026-04-16 | app/src/routes/groups.py | Ticket #60: `GET /api/groups` list entries emit `category` instead of `group_type`. |
| 2026-04-16 | app/src/routes/public.py | Ticket #60: `GET /api/public/groups` entries emit `category`. |
| 2026-04-16 | app/src/routes/frontend.py | Ticket #60: all `.group_type` reads → `.category`; blob/roster/group dicts emit `category`. Create-group and suggest-group form handlers relaxed — no longer enforce the 4-value whitelist; accept `category` form field with `group_type` fallback for backwards compat. Audit detail fields renamed. |
| 2026-04-16 | app/scripts/phases_migration_report.py | Ticket #60: walks `Group.category` and filters against PHASE_NAMES to preserve pre-#57 semantics on free-form category data. |
| 2026-04-16 | app/scripts/migrations/rename_group_type_to_category.sql | Ticket #60: created — idempotent, transactional migration: ALTER TYPE → varchar + RENAME for both `groups` and `group_proposals`, then DROP TYPE group_type_enum. Includes post-run sanity-check SELECTs. |
| 2026-04-16 | app/src/templates/su_admin.html | Ticket #60: SU group proposals/list tables render `p.category`/`g.category`; create-group form replaced `<select name="group_type">` with `<input name="category">` + datalist of legacy suggestions. |
| 2026-04-16 | app/src/templates/suggest_group.html | Ticket #60: select-enum replaced by free-form `<input name="category">` + datalist; validation message loosened. |
| 2026-04-16 | app/src/templates/request_join.html | Ticket #60: option label reads `g.category` instead of `g.group_type`. |
| 2026-04-16 | app/src/templates/group_admin.html | Ticket #60: per-group header badge reads `mg.category`. |
| 2026-04-16 | app/src/templates/dashboard.html | Ticket #60: groups table "Type" column renamed to "Category"; cell reads `g.category`. |
| 2026-04-16 | app/tests/test_models.py | Ticket #60: `test_create_group` + `test_create_proposal` use `category=` kwarg; new `test_category_is_free_form` asserts free-form varchar behaviour. |
| 2026-04-16 | app/tests/conftest.py, test_admin.py, test_auth.py, test_frontend.py, test_groups.py, test_public.py, test_fhir.py | Ticket #60: sweep — constructors pass `category=` instead of `group_type=`; blob-shape assertions read `['category']`; `test_me_effective_phases_ignores_group_type` renamed to `…ignores_group_category`. |
| 2026-04-16 | app/docs/docs/api-reference.md | Ticket #60: `/api/auth/me` + `/api/groups` example blobs use `category` key. |
| 2026-04-16 | app/docs/docs/architecture.md | Ticket #60: ERD Group.column renamed `enum group_type` → `string category`; GroupProposal likewise; example blob + decoupling paragraph updated. |
| 2026-04-16 | app/docs/docs/subservice-onboarding.md | Ticket #60: §4.2 `groups` field table updated — now lists `category` as a free-form string (with #60 back-reference). |
| 2026-04-16 | plan.pdhc/planp/tests/conftest.py | Ticket #60: sample SSO blobs updated — groups objects emit `category` instead of `group_type` so plan.pdhc's blob assertions match the new SSO contract. |
| 2026-04-16 | plan.pdhc/planp/docs/sso_technical_manual.md | Ticket #60: example blob in onboarding doc uses `category` key. |
| 2026-04-16 | sso.pdhc/SSO_Service_Functions_SV.md | Ticket #61: top-level Swedish policy doc rewritten to reflect post-#57/#60 model. "Fas-behörighet via gruppmedlemskap" replaced with "Fas-behörighet (direkta grants)" — phases come only from UserPhase grants via `POST /api/admin/users/<guid>/phases`. New "Grupper (organisatorisk metadata)" bullet makes groups/phases orthogonality explicit. Gruppadmin rewritten as within-group admin (not phase-scoped). Blob field list + pseudocode gate updated to `phase in blob["effective_phases"]`. Example JSON blob expanded to real shape (user_guid, must_change_password, professional/patient field split, groups[*].category, effective_phases). Access-request prose notes SU must grant phases as a separate step. Membership-request prose clarifies joining a group does not grant phase access. |
| 2026-04-16 | app/src/templates/su_admin.html | Ticket #62: removed phase-name datalist suggestions from the "Create Group" category field — the four options (`planning`, `request`, `provider`, `analysis`) kept priming SU admins to categorise groups with phase names and perpetuated the mental coupling that #57 and #60 broke at the data layer. Placeholder replaced with neutral organisational examples (`oncology`, `regional`, `research`). Help text below the form explicitly warns against using phase names as categories. |
| 2026-04-16 | app/src/templates/suggest_group.html | Ticket #62: same datalist removal on the public "Suggest Group" form; placeholder now shows neutral organisational examples. |
- 2026-04-16: app/src/app.py — ticket #70 adds CORS on /api/health (Access-Control-Allow-Origin https://www.pdhc.se + Methods GET + Vary: Origin + Cache-Control: no-store). Restarted via SIGHUP on master pid (no service interruption). Note: local had a ticket-#58 undeployed fix (HTTPException handler pass-through) that is NOT in this deploy — synced server→local first. Operator should decide separately whether to deploy the HTTPException fix.

| 2026-04-29 | app/src/models/external_partner.py | NEW — `ExternalPartner` + `ExternalPartnerAudit` ORM models per `plans/external_partners_plan.md` §3. Two tables added to Base.metadata: `external_partner` (current state, with auth/credential hashes, allowed_scopes/services, status enum, lifecycle timestamps, FK to users.guid for created_by) and `external_partner_audit` (append-only, every state change with before/after JSON and actor user). `public_dict()` / `admin_dict()` projections enforce the leak boundary (no hashes, no contact info on public). |
| 2026-04-29 | app/src/models/__init__.py | Re-exported `ExternalPartner` + `ExternalPartnerAudit` so `init_db.create_all()` picks them up. |
| 2026-04-29 | app/src/routes/partners.py | NEW — three route groups on a single blueprint: public (`GET /api/public/partner/<guid>`), internal service-to-service (`POST /api/internal/partner/<guid>/validate`), and SU admin CRUD (`/api/admin/partners[/<guid>][/rotate|/suspend|/reactivate|/revoke|/audit]` + `_meta/catalogue`). Closed-set scope catalogue (`SCOPE_CATALOGUE`) and known-services list (`KNOWN_SERVICES`) gate what the SU can register. Credentials minted server-side via `secrets.token_urlsafe(32)` and hashed via the same `hash_password` used for users; cleartext returned exactly once in the response body of POST /partners and POST /partners/<guid>/rotate. Plan §4.1, §5, §6.2. |
| 2026-04-29 | app/src/app.py | Registered `partners_bp` blueprint and added it to the CSRF-exempt list (it uses Bearer tokens, not cookies). |
| 2026-04-29 | app/src/templates/su_admin.html | Replaced the broken Service Key Management block (the one in the screenshot perpetually showing "No keyed services configured. Set KEYAUTH_SERVICE_*_URL and KEYAUTH_SERVICE_*_KEY in .env.") with a working External Partners panel: register form (display_name / country / org_number / contact / auth_kind / expires / description / allowed services + scopes from the catalogue), table of existing partners with status badges + per-row Rotate / Suspend / Reactivate / Revoke buttons, secret-shown-once banner on register/rotate. Plan §5.2. The legacy KEYAUTH_SERVICE_* env-pair scheme + the `KEYED_SERVICES` config block in `src/config.py` are left in place for now; deferred cleanup tracked as plan §7 step 6 (operator confirms no env vars in prod first). |
| 2026-04-29 | app/tests/test_partners.py | NEW — 22 tests covering create→returns secret once + persists hash only, public lookup leaks nothing sensitive, internal validate accepts good / rejects bad / rejects suspended-revoked-expired / requires service key, edit allows mutable / blocks immutable, rotate replaces credential and invalidates old, suspend→reactivate cycle, revoke is irreversible, audit log captures every state change with actor, scope/service catalogues round-trip. All 22 pass; full suite 253/253. |
| 2026-04-29 | app/tests/test_models.py | EXPECTED_TABLES extended with `external_partner` and `external_partner_audit` so `test_table_count` stays accurate. |
| 2026-04-29 | plans/external_partners_plan.md, plans/external_partners_plan.docx | NEW — design doc for the External Partners feature: scope/non-goals, current-state diagnosis (what's wrong with Service Key Management today), schema, auth integration via the existing service-key path with `partner:<guid>` source prefix, admin UX, contract.pdhc reference convention (`https://sso.pdhc.se/Partner/<guid>` URL in `Contract.signer.party.reference`), 7-step rollout, 5 open questions answered, references. The .docx is a render of the .md preserving headings, tables, code blocks. |

| 2026-04-29 | app/src/models/organisation.py, app/src/routes/partners.py, app/tests/* | Ticket #96 — folded `external_partner` and `external_partner_audit` into a single `organisations` table with an `is_external` boolean and the partner-specific columns nullable. New `organisation_audit` table replaces `external_partner_audit`. Drops the old `https://sso.pdhc.se/Partner/<guid>` Contract.signer.party reference convention in favour of FHIR-canonical `Organisation/<guid>` so contracts uniformly reference Organisation regardless of internal/external. API surface kept stable (`/api/admin/partners/*`), responses carry both `partner_guid` (legacy alias) and `guid` (canonical) for SU-page JS continuity. Migration applied on miserver: 18 new columns on `organisations`, FK to `users.guid` for `created_by_user_guid`, `external_partner*` tables and their enums dropped. 22/22 partner tests + 253/253 full sso suite green. Closed ticket #96 via /api/tickets/96/respond. |

## 2026-07-03 — SSO reform S1 (#397): CareOrganisation / CareUnit views

  - app/src/models/organisation.py: added CareOrganisation/CareUnit views on
    the existing self-referential organisations table (is_care_organisation,
    is_care_unit, care_organisation_guid properties + care_unit_dict /
    care_organisation_dict projections). NO physical table split — the 2-level
    hierarchy already exists via parent_caregiver_guid (#187), and #96 keeps
    external partners in the same table for FHIR reference integrity. Decision
    2026-07-03: formalise the existing hierarchy, not split.
  - app/src/services/care_hierarchy.py (NEW): query helpers
    (list_care_organisations, list_care_units, care_units_for_organisation),
    name resolution (care_unit_name, care_organisation_name,
    resolve_care_organisation_guid) for S3/S6 to build on, and the 2-level
    integrity guard validate_care_hierarchy (rejects self-parent, missing
    parent, external parent, unit-under-unit) + scan_violations.
  - app/scripts/verify_care_hierarchy.py (NEW): read-only hygiene scan — reports
    any care unit that doesn't resolve to a valid top-level care organisation.
    For the operator to run on the server (verification, not migration —
    #189 already backfilled parent_caregiver_guid).
  - app/tests/test_care_hierarchy.py (NEW): 17 tests (accessors, queries,
    resolution, validation, scan). Full suite 284 pass, no regressions.

## 2026-07-03 — SSO reform S2/S3/S4/S5/S6 (#398/#399/#400/#401/#402)

  - app/src/models/role.py (NEW, S2): Role registry (RoleDB). 7 seed roles with
    permitted_phases (Doctor+Nurse also hold analysis, Item 3). LEGACY_ROLE_MAP
    (doctor/nurse/other -> doctor/nurse/other_care) for the S3 backfill.
    Phase names use the code-canonical set (planning/request/provider/analysis).
  - app/src/models/research_project.py (NEW, S4): ResearchProject registry
    (ResDB), home = sso.pdhc.
  - app/src/models/affiliation.py (NEW, S3): person↔CareUnit↔Role binding
    replacing the flat UserOrganisation. guid, person_guid, care_unit_guid,
    role_guid, research_project_guids[], is_admin, status. Unique per
    (person, unit, role).
  - app/src/models/__init__.py: register Role, ResearchProject, Affiliation.
  - app/src/services/affiliation_service.py (NEW): resolve_session_phases (S5
    Option C — granted ∩ (role permitted ∪ orthogonal{planning})),
    build_affiliations_for_blob (S6), and
    backfill_affiliations_from_user_organisations (S3, legacy-role seeded,
    idempotent, flags rows needing SU role assignment).
  - app/src/services/auth_service.py (S6): build_access_blob now also emits
    affiliations[], active_affiliation_guid, session_phases — ALONGSIDE the
    legacy organization_ids/professional_role/groups (dual-emit; legacy removed
    in M0 #409). effective_phases unchanged (raw grant).
  - app/scripts/backfill_affiliations.py (NEW): deploy step — create_all makes
    the 3 new tables, seeds roles, backfills affiliations (--dry-run first).
  - app/tests/test_affiliation_model.py (NEW): 30 tests (role registry, Option-C
    intersection, backfill, blob assembly). Full sso suite green, no regressions.

## 2026-07-03 — SSO reform S7 (#403): blob-contract test + first CI

  - app/tests/test_auth.py: added test_me_blob_contract_reform_fields — pins
    the S6 blob shape (affiliations[], active_affiliation_guid, session_phases
    present alongside the legacy dual-emit fields).
  - .github/workflows/test.yml (NEW): first CI for sso.pdhc — pytest on push/PR
    over app/**, Python 3.12.

## 2026-07-03 — Access-model reform D2 (#405): personnummer confinement guard
- app/tests/test_auth.py — added test_blob_never_leaks_personnummer:
  asserts the seeded personnummer appears in no key/value of the /api/auth/me
  blob for professional, patient, or SU-admin, and that no 'personnummer' key
  exists. Audit result: personnummer is confined to (1) ips PatientIndex
  identifier_value (correct home) and (2) sso Patient.personnummer (the
  patient-login identity anchor — cannot be elsewhere). Neither the
  professional nor the patient access blob emits it (verified). Added json
  import.

## 2026-07-03 — Access-model reform S8 (#410): SU-only registry management
- app/src/routes/registry.py — NEW. /api/registry blueprint. Role +
  ResearchProject full CRUD (SU-only writes via @require_su; reads open to any
  authenticated professional). Read projections for CareOrganisation +
  CareUnit dropdowns (care-organisations, care-units?care_organisation_guid=).
  Role delete refuses if any Affiliation references it (409). Audit events
  registry.{role,research_project}.{create,update,delete}.
- app/src/app.py — register registry_bp.
- app/src/routes/admin.py — wire validate_care_hierarchy into
  create_organisation + update_organisation: accept parent_caregiver_guid,
  validate the 2-level care hierarchy before commit, return 400
  invalid_hierarchy on violation.
- app/tests/test_registry.py — NEW, 15 tests: non-SU write→403 for each
  registry, reads open, SU CRUD, phase validation, hierarchy guard rejects
  3-level + unknown parent.
- app/tests/test_models.py — EXPECTED_TABLES += roles, research_projects,
  affiliations (reform tables now part of the schema).
- Full suite: 328/328 pass (was 313 + 15 new).

## 2026-07-04 — Reform deploy runbook
- docs/deploy_reform_S1-S8_runbook.md — NEW. Operator runbook to ship reform
  S1-S8 (13adeb4..3c30cac) + ips D1 ALTER to macmini. Key correctness point:
  build image + run backfill (create tables/seed/backfill) from a throwaway
  `docker compose run --rm app` container while OLD sso_app still serves, THEN
  `up -d app` — because active_affiliations has no missing-table guard and prod
  boot doesn't create_all, so swapping code before the tables exist would 500
  every professional /api/auth/me and break auth platform-wide.

## 2026-08-05 — docs reform-sync (admin page audit follow-up, phase B)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md
  (fixed wrong access-request-approval text; added Affiliations & Guided
  Activation S9, Care Hierarchy S8, Role/Research-Project registries, External
  Partners; corrected stale group-type enum; audit-trail additions)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/SSO_Service_Functions_SV.md
  (added "Åtkomstmodell-reformen S1–S9" section; updated professional-attribute
  list + SU-functions list to cover affiliations/activation/registries/partners)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/mkdocs.yml
  (added External Partners to nav)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/site/**
  (regenerated via `mkdocs build` — includes external-partners page)

## 2026-08-05 — SU admin-page reform-sync (phase A)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py
  (admin_page: care-hierarchy fields on org list; admin_create_org: accept +
  validate parent_caregiver_guid; NEW admin_set_org_parent re-parent handler;
  ALLOWED_DOCS += external-partners.md)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html
  (Organisations: Kind/Parent column + inline re-parent + parent selector on
  create; RESTORED Service Key Management card matching the km-* JS; NEW
  Registries card (Roles + Research Projects CRUD) + JS; docs card += External
  Partners row)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_frontend.py
  (added test_admin_create_care_unit_under_caregiver + test_admin_set_org_parent_reparents)
- app/src/routes/auth.py — /me/service service-credential compare now hmac.compare_digest (was !=, timing side-channel on the SSO client secret; the endpoint every service calls). Deployed + live-verified (200/403/403).

## 2026-09-29 — #709 require_organisation removed (#704 triage, item 2)
| 2026-09-29 | app/src/middleware/auth_middleware.py | `require_organisation` removed; reasoning left in its place |
| 2026-09-29 | app/tests/test_groups.py | `TestOrgLessProfessionalKeepsTheRoute` — 4 tests that fail if it returns |
| 2026-09-29 | progress.md | this entry |

## 2026-09-29 — #704 item 1: revoked_tokens was never pruned
| 2026-09-29 | app/src/services/jwt_service.py | `prune_expired_tokens` returns a count; `count_expired_tokens` added |
| 2026-09-29 | app/scripts/prune_tokens.py | NEW — the caller, with `--dry-run` |
| 2026-09-29 | app/tests/test_core.py | `TestPruningRevokedTokens` — 5 tests |
| 2026-09-29 | progress.md | this entry |

## 2026-10-07 — #784 SSO reform: landing page, person registry, org hierarchy
| 2026-10-07 | app/src/templates/base.html | platform-standard nav ribbon (PDHC / sso.pdhc), on every page |
| 2026-10-07 | app/src/templates/landing.html | service inventory + health probe removed; two cards retitled |
| 2026-10-07 | app/src/templates/su_admin.html | packed Person column; org by name; CSV template panel; org hierarchy; Documentation + Service Registry panes removed; registries explained |
| 2026-10-07 | app/src/routes/frontend.py | `USER_CSV_COLUMNS` contract; session-auth `/admin/export-users`; `/admin/users-csv-template`; import forces password change; `org_names` + `org_tree`; dead `oath_overview.csv` reads removed |
| 2026-10-07 | app/tests/test_frontend.py | landing assertions inverted — the two sections must now be ABSENT |
| 2026-10-07 | app/tests/test_sso_reform_784.py | NEW — 24 tests; 22 fail without the fix |
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md

## 2026-11-02 — EPS C3a (#890): relative identity decision
- plans/eps_relative_identity.md (new) — answers #890's four questions.
  Measured: user_type is a 2-member enum (user.py:18) while the blob already
  carries 'partner' (partners.py:282) synthetically. Decision: 'relative'
  becomes a third ENUM member, because a human login needs five columns that
  live only on `users`. Schema sketch for the operator (Rule 12/19); no
  migration applied, no code changed.
- Incidental finding filed as #904 (patient self-registration unauthenticated,
  promised config gate absent). Not fixed here.
- plans/eps_relative_identity.md — CORRECTED while implementing #889: the
  grant lives in ips (beside patient_consents, as #889 requires), not in sso.
  sso holds identity only, so the blob carries no patient_guid and needs no
  new field; ips's AuditLog already separates actor from subject.

## 2026-11-02 — #904: patient self-enrolment, measured and corrected
- app/src/routes/patient.py — the dead `config = current_app.config` deleted
  (assigned, never read) and the docstring's promise of a "Dev-mode only flag
  checked via config" removed: no such flag existed anywhere in app/src. It now
  states that the route is unauthenticated BY DESIGN, and that personnummer is
  deliberately not checksum-validated (#405 confinement).
- app/src/routes/frontend.py — `register_patient` had NO decorator at all, not
  even a rate limit, while the JSON route had one. Given the same
  `@rate_limit(10/60s)`; `rate_limit` imported.
- app/tests/test_self_registration_904.py (new) — 12 checks. 370 -> 382.
- Filed #910: the duplicate enrolment paths and the anonymous organisation
  listing.

#930 — bare `postgresql://` DSN converted to `+psycopg2` (2026-11-05)
---------------------------------------------------------------------
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docker-compose.yml:30
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example:15

THE ONLY SERVICE OF THE SEVEN THAT WAS ACTUALLY AT RISK. `SQLAlchemy==2.1.3` — already on the
release #711 is about, so a `--build` from this compose would have
crash-looped sso, the platform's auth service, and #711's own note says that
exact scenario would have dropped platform authentication with no obvious
cause. It was found by accident on analyse instead.

Repo edit only. sso's deploy and its `.env` are outside Claude's
authorization envelope (CLAUDE.md §15, sso's Rule 12/19) — operator-only.

WHY. SQLAlchemy 2.1 resolves a bare `postgresql://` to psycopg **v3** (#711).
This service installs `psycopg2-binary` and not psycopg v3, so a bare scheme
lets the INSTALLED SQLAlchemy pick a driver that is absent and the app
crash-loops on the next `--build`. Verified it passes nothing to a raw
`psycopg2.connect()` (which cannot parse a `+driver` scheme) — the DSN goes to
SQLAlchemy only.

NOT DEPLOYED and nothing regresses without it: a config-only compose change
needs `docker-compose up -d` WITHOUT `--build`. The deployed compose still has
to be compared (#940) — gateway's deployed copy already said `+psycopg2` while its
repo copy did not, which is how this drift was found at all.

Guarded by `tools/audit_dsn_drivers.py` (exit 1 on any bare DSN, 20 paired
tests). The claim "all 21 services now use +psycopg2 explicitly (#711)" was
false for 11 files; a hand survey cannot be the gate here.

## 2026-11-13 — employment model: EMPLOYED by vårdgivare, AFFILIATED to units

Operator main rule 2026-11-13: a professional is employed by one or more
vårdgivare and may only be affiliated to a vårdenhet under one of them. The
vårdenhet is the basis for seeing patients (request, gateway, cdr1, dashboard).

- app/src/models/employment.py (NEW) — `employments` table (person × vårdgivare)
- app/src/models/__init__.py — registers Employment
- app/src/services/employment_service.py (NEW) — caregiver_of, employer_guids,
  affiliation_outside_employment, employments_for_blob, add/remove_employment
  (shared by API and SU forms), backfill_employments
- app/src/routes/admin.py — GET/POST/DELETE /api/admin/users/<g>/employments;
  POST affiliations refused 409 `affiliation_outside_employment`
- app/src/routes/frontend.py — SU page carries employments + affiliations;
  /admin/assign-employment, /admin/remove-employment
- app/src/templates/su_admin.html — "+ Org" → "+ Anställning" (vårdgivare only);
  affiliations shown as unit · role; memberships shown as legacy; S9 unit
  picker filtered to units under the person's employers, grouped
- app/src/services/auth_service.py — blob carries `employments`
- app/src/services/activation_service.py — completeness: `no_employment`,
  `affiliation_outside_employment`
- app/scripts/backfill_employments.py (NEW) — DEPLOY STEP, dry run by default
- app/tests/test_employment_rule.py, test_employment_ui.py,
  test_employment_backfill.py (NEW); test_models.py, test_s9_signon.py,
  test_sso_reform_784.py adjusted. Full suite 410 passed.

NOT DEPLOYED (operator). After deploy: backfill dry run → --apply; then the sim
users get an employment at Sim_klinik + an affiliation to Sim_vårdgivare.

## 2026-11-14 — #997: audit log on a host volume, one append-only file per day
- app/src/services/audit_log.py — DailyAppendHandler (audit-YYYY-MM-DD.log, O_APPEND, 0600, 90-day prune) replaces TimedRotatingFileHandler, whose midnight rename collides across gunicorn workers
- app/docker-compose.yml — app mounts ../shared/logs:/app/logs; ports bound to 127.0.0.1 to match production (the repo bound all interfaces)
- app/tests/test_audit_log_997.py (NEW); app/tests/test_core.py — reads the dated file
- .gitignore — shared/
Survey: sso_app is the only service with a FILE audit log; the rest keep audit in Postgres on a volume.

## 2026-11-16 — #863: the organisation controls that changed nothing are gone
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/employment_service.py — employ_for_access_request(): approval employs by the requested org's vårdgivare
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/admin.py — API approval employs (note in audit + response); POST /users/<g>/organisations -> 410
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — UI approval employs; /admin/assign-org and /group-admin/assign-org removed
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/group_admin.html — inert "+ Org" form and "No org" hint removed
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md — membership API documented as legacy, POST 410
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_access_request_employs_863.py (NEW); tests/test_frontend.py — user helpers COMMIT (GC-timing flake)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — 2026-11-16: UI approval creates the person PENDING (operator: both pending); audit carries created_user_guid + employment
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_access_request_employs_863.py — pending asserted on both paths

## 2026-11-16 — #910: one patient enrolment for both routes, offering only care units
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_enrolment.py (NEW) — enrol_patient + enrollable_choices; the one implementation
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/care_hierarchy.py — enrollable_care_units(): units + vårdgivare without units
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient.py — JSON register calls the service (response shape unchanged)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — /register-patient calls the service; list = care units only
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md — which organisations are accepted
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_enrolment_910.py (NEW)

## 2026-11-19 — external read grants
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/read_grant.py (NEW) — ReadGrant; MAX_HOURS 48; targets cdr1/2/3 + ips; PURPOSES
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py — registers ReadGrant
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/read_grants.py (NEW) — issue/list/revoke (SU), POST /api/internal/read-grants/validate (service pair)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py — registers + CSRF-exempts read_grants_bp
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — research projects rendered for the purpose picker
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html — External Partners → Read access panel
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_read_grants.py (NEW), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py (read_grants table)

## 2026-11-19 — S9 panel works under the SU session; change role in place
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/middleware/auth_middleware.py — session accepted ONLY with a valid X-CSRFToken header
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/admin.py — PATCH /api/admin/users/<g>/affiliations/<a> (role + projects); shared _role_projects_refusal
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — POST /admin/set-professional-role
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html — fetch headers carry the CSRF token; "Byt roll" per affiliation; role select per professional
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_s9_session_ui.py (NEW)

## 2026-11-22 — #1040: second factor for patient accounts + patient link (#1039, manuals #1046)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/second_factor.py (NEW) — WebAuthnCredential, TotpSecret
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/patient_link.py (NEW) — PatientLink, PatientLinkHistory, PatientInvite, PatientLinkCode
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py — registers the six models
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/secret_store.py (NEW) — keyed hash + Fernet, keys derived from SECRET_KEY
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/second_factor.py (NEW) — passkey + TOTP policy, blob object
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_link.py (NEW) — invite, link code, redeem, SU relink/unlink
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/jwt_service.py — issue_token(second_factor=) writes sfm/sfa
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/auth_service.py — blob: patient_link, second_factor (token_payload)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/auth.py — /me and /me/service pass the token payload
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py (NEW) — Bearer API
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/second_factor_ui.py (NEW) — session pages: step-up, enrolment, invite page, linking forms
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — /login: patient branch; allowlist on the GET auto-redirect branch; dashboard context
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py — registers both blueprints (API one CSRF-exempt), config keys
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/config.py — WEBAUTHN_RP_ID / WEBAUTHN_ORIGIN / WEBAUTHN_RP_NAME / PATIENTAPP_URL
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/static/js/second_factor.js (NEW) — passkey ceremony in the browser
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/second_factor.html, second_factor_login.html, patient_invite.html, patient_invite_created.html, patient_link_code.html (NEW)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/dashboard.html — patient-app card (patient), linking forms (care)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/requirements.txt — webauthn==2.7.1, pyotp==2.9.0, cryptography==50.0.2
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example — the four new variables, no secrets
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/scripts/test_endpoints.sh — five no-auth probes
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_app_1040.py (NEW); /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py (table list)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md — second factor; "Så kommer du som patient in i patientappen"; care staff linking
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md — patient login, patient link, blob, tables, endpoint map
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md, admin-manual.md, deployment-guide.md (operator steps), integration-guide.md, subservice-onboarding.md
- /Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md, /Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md, /Users/martiningvar/T7_sidewinder/sso.pdhc/newtask.txt (NEW)
- /Users/martiningvar/T7_sidewinder/plans/patient_app_contract.md — Deviations, `[sso]` lines (outside this repo, as the contract instructs)

## 2026-11-22 — #1040: eps check on patient links
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/eps_client.py (NEW) — the one outbound call to eps; named refusals; dev opt-out guard
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_link.py — _eps_check at invite, redeem, SU relink (after the gate); su_relink(care_unit_guid=)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py — relink passes care_unit_guid
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/config.py, /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py — EPS_BASE_URL, EPS_API_KEY, EPS_LINK_CHECK_DISABLED; startup refusal
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example — the variable names, no values
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_app_1040.py — fake eps, 44 more tests
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md, api-reference.md, admin-manual.md, deployment-guide.md, user-guide.md
- /Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md, changed_files.md, newtask.txt
- /Users/martiningvar/T7_sidewinder/plans/patient_app_contract.md — two more `[sso]` deviation lines

## 2026-11-22 — #1040: login rate limit + password lockout
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/login_lockout.py (NEW), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/login_lockout.py (NEW) — 5 failures / 15 minutes, injected clock, unlock
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/auth_service.py — authenticate_user: lockout, bcrypt for unknown email and locked account
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — POST /login split into _login_post with @rate_limit(20/60s)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/admin.py — GET /api/admin/login-locks, POST /api/admin/users/<guid>/unlock-login
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/scripts/unlock_login.py (NEW)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_login_lockout_1040.py (NEW), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md, admin-manual.md, api-reference.md, architecture.md, deployment-guide.md
- /Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md, changed_files.md

## 2026-11-22 — #1049: patient self-registration (patient app v2, contract s7.1)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_enrolment.py — register_patient (both doors): fields, eps self-register, link in one transaction, uniform outcome, timing floor; enrol_patient kept for invites
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/personnummer.py (NEW) — 10/12 digits, real date, synthetic/real_format classification
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/eps_client.py — self_register (POST /api/v1/patients/self-register), _http_post
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_link.py — blob patient_link.care_unit_guid
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/auth_service.py — patient blob display_name
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/patient_profile.py (NEW), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py, /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/patient_link.py (docstring)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient.py — JSON door, uniform 202
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py — HTML door, ?next= via _is_allowed_callback, uniform page
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/auth.py — POST /api/auth/login: no handshake token for a patient
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py — care_unit_guid in link JSON
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/config.py, /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py — PATIENT_REGISTRATION_UNITS / _SYNTHETIC_ONLY / _MIN_SECONDS
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example — the three keys, no values
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/register_patient.html (Swedish), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/register_patient_done.html (NEW)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_registration_1049.py (NEW), /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/eps_register_fake.py (NEW)
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_enrolment_910.py, test_patient.py, test_self_registration_904.py, test_frontend.py, test_patient_app_1040.py, test_models.py — updated to v2 semantics
- /Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md, api-reference.md, architecture.md, admin-manual.md, deployment-guide.md
- /Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md, /Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md
- /Users/martiningvar/T7_sidewinder/plans/patient_app_contract.md — seven `[v2 sso]` Deviations lines (outside this repo)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/config.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_enrolment.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/base.html  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/landing.html  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/login.html  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/register_patient_closed.html  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_registration_closed_1050.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_self_registration_904.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/conftest.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_frontend.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example  (#1050)

## 2026-11-22 — #1050 step 2 (invitation with name and personnummer check)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/patient_invite_detail.py  (#1050, NEW)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/eps_client.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_link.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_enrolment.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/second_factor_ui.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/patient_invite.html  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_invite_1050.py  (#1050, NEW)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_app_1040.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md  (#1050)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_link.py  (#1045 invite pnr counter: atomic increment)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_invite_pnr_counter_1045.py  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/second_factor.py  (#1045 TOTP failure counter: atomic increment)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_totp_lockout_race_1045.py  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/second_factor_reenrolment.py  (#1045 new table: one-time re-enrolment code after SU reset)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/second_factor.py  (#1045 re-enrolment code: issue/redeem/complete, su_reset)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/secret_store.py  (#1045 docstring)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py  (#1045 reset returns the code once)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/second_factor_ui.py  (#1045 gate + /login/reenrol-code)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/auth.py  (#1045 JSON login refuses a reset account)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py  (#1045 SU page /admin/second-factor-reset)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/second_factor_reenrol.html  (#1045 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_second_factor_reset.html  (#1045 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html  (#1045 Återställ 2FA button)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_reenrolment_code_1045.py  (#1045 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_app_1040.py  (#1045 reset now leads to the code page)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py  (#1045 new table)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/deployment-guide.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md  (#1045)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/professional_qualification.py  (#1054 new table: HSA-id + legitimation)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/professional.py  (#1054 relationship to the new table, cascade)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/models/__init__.py  (#1054)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/professional_qualification.py  (#1054 new: format, synthetic rule, 22 legitimationsyrken, SU setter, blob fields)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/auth_service.py  (#1054 blob emits hsa_id / hsa_id_synthetic / legitimation / legitimation_verified)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/admin.py  (#1054 PUT /api/admin/users/<guid>/qualification; list_users shows the fields)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py  (#1054 SU page form /admin/set-professional-qualification)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html  (#1054 HSA-id / legitimation form)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/config.py  (#1054 HSA_ID_SYNTHETIC_ONLY, HSA_ID_SYNTHETIC_PREFIX)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/app.py  (#1054 config wiring)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/.env.example  (#1054 the two keys, with defaults)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_professional_qualification_1054.py  (#1054 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_models.py  (#1054 new table)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/eps_client.py  (#1059 listed_units; verify_patient shares _fetch_clinics)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/patient_extract.py  (#1059 new: gate, sections, SECRET_COLUMNS)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py  (#1059 GET /api/v1/patient-extract/<guid>)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_extract_1059.py  (#1059 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md  (#1054 #1059)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md  (#1054 #1059, EN + SV)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md  (#1054, EN + SV)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md  (#1054 #1059)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/deployment-guide.md  (#1054 #1059)
/Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md  (#1054 #1059)
/Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md  (#1054 #1059)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/second_factor_ui.py  (#1055 professional_needs_step; factor pages for any account; reenrol code ends a professional's reset; is_patient to templates)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/frontend.py  (#1055 /login step-up + handshake for enrolled professionals; dashboard factor state; SU page reset for professionals)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/auth.py  (#1055 POST /api/auth/login: enrolled/reset professional handled like a patient)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/routes/patient_access.py  (#1055 reset message per account type)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/auth_service.py  (#1055 blob second_factor for professionals)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/services/second_factor.py  (#1055 reenrol_shown_once_text; docstrings)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/second_factor.html  (#1055 "Säkerhet / andra faktor" for professionals)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/second_factor_login.html  (#1055 professional text)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/second_factor_reenrol.html  (#1055 professional text)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_second_factor_reset.html  (#1055 Personen/Patienten)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/su_admin.html  (#1055 Återställ 2FA on professional rows)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/src/templates/dashboard.html  (#1055 Säkerhet / andra faktor card)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_professional_second_factor_1055.py  (#1055 new)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_patient_app_1040.py  (#1055 professional blob now has second_factor)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/tests/test_reenrolment_code_1045.py  (#1055 SU page now resets professionals)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/architecture.md  (#1055)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/api-reference.md  (#1055)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/admin-manual.md  (#1055)
/Users/martiningvar/T7_sidewinder/sso.pdhc/app/docs/docs/user-guide.md  (#1055)
/Users/martiningvar/T7_sidewinder/sso.pdhc/progress.md  (#1055)
/Users/martiningvar/T7_sidewinder/sso.pdhc/changed_files.md  (#1055)

## 2026-12-15 — EPS C3a (#890): relative user_type + identity
- app/src/models/relative.py (new) — Relative profile model (FHIR RelatedPerson), mirrors patient/professional.
- app/src/models/user.py — user_type_enum gains 'relative'; User.relative relationship (cascade delete).
- app/src/models/__init__.py — import/register Relative.
- app/src/services/auth_service.py — build_access_blob 'relative' branch (identity ONLY: relative_guid/display_name/fhir_resource_type; OMITS organization_ids; NEVER calls build_affiliations_for_blob; is_su_admin stays False). Imports Relative.
- app/src/routes/relative.py (new) — POST /api/relative/register (email+password+display_name), weak-baseline account per plan §2.
- app/src/app.py — register relative_bp; add to CSRF-exempt API list.
- app/scripts/migrations/890_add_relative_user_type.sql (new) — operator migration: ALTER TYPE ADD VALUE (non-transactional) + CREATE TABLE relatives IF NOT EXISTS.
- app/tests/test_eps_relative_identity_890.py (new) — 13 tests (model, blob §1/§3, register §2).

## 2026-12-15 — EPS C3b (#1101) sso part: relative redemption page
- app/src/services/eps_client.py — redeem_proxy_invite(config, bearer, token): POST eps /api/v1/patient/proxy-grants/redeem as the relative; 201 grant, 404 INVITE_INVALID (eps own body), 409 REDEEM_CONFLICT, else UNAVAILABLE.
- app/src/routes/relative_web.py (new) — GET/POST /relative/redeem/<token>: login or register a relative, issue bearer, redeem in eps. Names no patient (privacy).
- app/src/templates/relative_redeem.html (new) — login/register tabs + done state.
- app/src/app.py — register relative_web_bp (NOT CSRF-exempt; HTML form).
- app/tests/test_relative_redeem_1101.py (new) — 9 tests (page, register, login, wrong-pw, invalid/409/500 eps).

## 2026-12-15 — EPS C3b cease (#1101) sso side: cascade + inactivity sweep
- app/src/models/user.py — add last_login_at column.
- app/src/services/auth_service.py — set last_login_at on successful auth; import datetime.
- app/src/services/eps_client.py — system_revoke_proxy(config, patient_guid, reason): POST eps /patient-channel... no: /patient/proxy-grants/system-revoke (ApiKey, scope patients:proxy-admin); 200->summary, else UNAVAILABLE/NOT_CONFIGURED.
- app/src/services/patient_link.py — su_unlink cascades eps system_revoke_proxy for the unlinked patient (best-effort; failure logged, never breaks unlink).
- app/src/services/proxy_inactivity.py (new) — sweep: revoke delegations for linked patient accounts inactive > N days (activity = last_login_at or created_at). Dry run by default.
- app/src/app.py — flask CLI `revoke-inactive-proxies [--days N] [--apply]`.
- app/scripts/migrations/1101_add_last_login_at.sql (new) — operator migration.
- app/tests/test_proxy_cease_1101.py (new) — 7 tests (eps_client, unlink cascade incl fail-soft, sweep incl dry-run).
- app/src/services/auth_service.py — #1101 fix: build_access_blob sets patient_guid = patient_link.ips_patient_guid when linked (was the sso-internal patients.guid → every patient-app↔eps call 404'd).
- app/tests/test_patient_guid_from_link_1101.py (new) — 2 tests, proven to fail without the fix.
- app/tests/test_models.py — add #890 'relatives' table to EXPECTED_TABLES (pre-existing count drift).
- app/src/models/relative.py — #1103: personnummer VARCHAR(13) column (the relative's own pnr, BankID anchor; nullable).
- app/scripts/migrations/1103_add_relative_personnummer.sql (new) — operator migration (additive, nullable).
- app/src/routes/relative_web.py — #1103: normalise_personnummer (shape+date, strips dash); register requires + stores it.
- app/src/templates/relative_redeem.html — #1103: personnummer field (register-only, 12-digit lay UX, strip non-digits).
- app/tests/test_relative_redeem_1101.py — #1103: 4 new pnr tests; updated 2 existing (field now present/required).

QC Batch #3 hardening (2026-12-29, branch fix/qc-batch3-sso-hardening):
- (merge) origin/fix-blob-patient-guid-1101 — DEBT-46, #1101/#1103 live code.
- .dockerignore (new), app/.dockerignore (new), .gitignore — DEBT-45: keep .env*, *.bak*, *.pre*, tests/ out of images and git.
- app/src/routes/public.py — DEBT-47: /members without email; /group-leaders without is_su_admin; /access-request non-enumerating (202 always).
- app/src/routes/partners.py — DEBT-48: cookie-signed writes need X-CSRFToken (also covers read_grants, which imports _require_su).
- app/src/middleware/cors.py — DEBT-48: credentialed CORS only on /api/*.
- app/src/services/jwt_service.py — DEBT-48: flush_sessions_and_reissue().
- app/src/routes/auth.py, app/src/routes/frontend.py — DEBT-48: password change ends other sessions, re-issues the caller's token.
- app/src/middleware/auth_middleware.py — DEBT-48: require_service_key compares bytes.
- app/src/app.py — DEBT-48: generic 500 message.
- app/.env.example — INTERNAL_SERVICE_KEY, KEYAUTH_SERVICE_*, HEALTH_CHECK_INTERVAL.
- app/src/static/css/pdhc.css, app/src/templates/base.html, su_admin.html, group_admin.html — 0.8rem floor, focus rings, |tojson confirm() messages.
- app/tests/test_qc_sso_hardening.py (new), app/tests/test_public.py, app/tests/test_read_grants.py — tests.
- progress.md, changed_files.md — this entry.
