-- #1101: users.last_login_at, feeding the proxy-invite inactivity sweep.
--
-- "When the patient app ceases to be used, the delegation is withdrawn." The
-- cascade (patient-link removed / account closed) covers the EVENT; the sweep
-- covers ABANDONMENT, and needs a last-activity stamp. Set on every successful
-- password auth (services/auth_service.authenticate_user).
--
-- OPERATOR-APPLIED (sso.pdhc Rule 12/19). A FRESH sso DB gets the column from
-- db.create_all(); this is for an existing DB.
--
-- Usage:
--   docker cp app/scripts/migrations/1101_add_last_login_at.sql sso_db:/tmp/
--   docker exec sso_db sh -lc \
--     'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/1101_add_last_login_at.sql'

BEGIN;

ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP;

COMMIT;
