-- #890 (EPS C3a): a 'relative' user_type and its profile table.
--
-- Companion to #889 (ips.pdhc PatientProxyGrant). A relative is a private
-- individual who acts for a patient via a grant the PATIENT creates in
-- ips.pdhc; sso holds IDENTITY ONLY. Decision + rationale:
-- plans/eps_relative_identity.md.
--
-- OPERATOR-APPLIED (sso.pdhc Rule 12/19). No ssh/scp from the plan.
--
-- Usage (same pattern as the other migrations in this dir):
--   docker cp app/scripts/migrations/890_add_relative_user_type.sql sso_db:/tmp/
--   docker exec sso_db sh -c \
--     'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/890_add_relative_user_type.sql'
--
-- Apply on EVERY sso database that predates this change — production AND any
-- local dev Postgres with an existing volume. A FRESH database built by
-- Base.metadata.create_all() already gets the three-value enum from the model
-- (models/user.py) and the relatives table, so this migration is only for
-- databases whose user_type_enum already exists with two members.

-- ---------------------------------------------------------------------------
-- 1. The enum gains a member.
--
-- NOT wrapped in a transaction: Postgres refuses ALTER TYPE ... ADD VALUE
-- inside an explicit transaction block in older versions (plan §5). Run this
-- statement on its own. IF NOT EXISTS makes a re-run a no-op.
-- Postgres cannot DROP an enum value, so this is a one-way change.
-- ---------------------------------------------------------------------------
ALTER TYPE user_type_enum ADD VALUE IF NOT EXISTS 'relative';


-- ---------------------------------------------------------------------------
-- 2. The profile row, mirroring patients / professionals (plan §5). This part
--    is ordinary DDL and is safe inside a transaction. IF NOT EXISTS so a
--    database where create_all() already made the table is left untouched.
-- ---------------------------------------------------------------------------
BEGIN;

CREATE TABLE IF NOT EXISTS relatives (
    id                  SERIAL PRIMARY KEY,
    guid                VARCHAR(36) UNIQUE NOT NULL,
    user_id             INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    display_name        VARCHAR(255),
    fhir_resource_type  VARCHAR(50) NOT NULL DEFAULT 'RelatedPerson',
    created_at          TIMESTAMP NOT NULL DEFAULT now()
);

COMMIT;

-- The GRANT does NOT live here. #889 requires it beside patient_consents, an
-- ips table (ips.pdhc patient_proxy_grants). sso holds identity only; ips
-- resolves which patient a relative may act for, on every request.
