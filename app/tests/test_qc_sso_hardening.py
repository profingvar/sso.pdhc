"""QC Batch #3 hardening (DEBT-45..48), 2026-12-29.

- DEBT-47: public catalogue endpoints leak no email / SU list, and
  /api/public/access-request does not reveal whether an email has an account.
- DEBT-48: partner/read-grant writes on a session cookie need X-CSRFToken;
  credentialed CORS only on /api/*; password change ends other sessions;
  non-ASCII service key is a 401 (not 500); 500s do not echo the exception.
- DEBT-45: the image build context (app/) ignores .env backups and *.pre*.
"""
import os
import re
import uuid

import pytest

from src.db import get_session
from src.services.auth_service import hash_password
from src.services.jwt_service import issue_token
from tests.conftest import SECRET

APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REPO_DIR = os.path.dirname(APP_DIR)


def _bearer(token):
    return {'Authorization': f'Bearer {token}'}


def _session_with_csrf(client, token):
    """Sign the test client in by cookie and lift the page's CSRF token."""
    with client.session_transaction() as s:
        s['token'] = token
    html = client.get('/admin').get_data(as_text=True)
    m = re.search(r"'X-CSRFToken': '([^']+)'", html)
    assert m, 'the SU page must hand its fetches a CSRF token'
    return {'X-CSRFToken': m.group(1)}


# ---------------------------------------------------------------------------
# DEBT-47 — public PII
# ---------------------------------------------------------------------------

class TestPublicMembers:
    def test_members_carry_no_email(self, client, seeded_app):
        r = client.get(f"/api/public/organisations/{seeded_app['org_guid']}/members")
        assert r.status_code == 200
        members = r.get_json()
        assert members, 'the seeded professional and SU belong to the org'
        for m in members:
            assert 'email' not in m
            # contract-web's recipient picker needs exactly these.
            assert {'user_guid', 'first_name', 'last_name', 'professional_role'} <= set(m)
        body = r.get_data(as_text=True)
        assert seeded_app['pro_email'] not in body
        assert seeded_app['su_email'] not in body

    def test_member_without_a_name_is_never_blank(self, app, client, seeded_app):
        """contract-web falls back to `m.email` for a blank name; with no
        email returned, the name must never be blank."""
        from src.models.user import User
        from src.models.user_organisation import UserOrganisation
        with app.app_context():
            s = get_session()
            u = User(email='noname@test.com', password_hash=hash_password('x' * 10),
                     user_type='professional')
            s.add(u)
            s.flush()
            s.add(UserOrganisation(user_guid=u.guid, organisation_guid=seeded_app['org_guid']))
            s.commit()
            guid = u.guid
        r = client.get(f"/api/public/organisations/{seeded_app['org_guid']}/members")
        row = next(m for m in r.get_json() if m['user_guid'] == guid)
        assert (row['first_name'] + row['last_name']).strip()
        assert 'noname@test.com' not in r.get_data(as_text=True)


class TestPublicGroupLeaders:
    def test_no_su_admin_flag(self, client, seeded_app):
        r = client.get('/api/public/group-leaders')
        assert r.status_code == 200
        data = r.get_json()
        assert data
        for leader in data:
            assert 'is_su_admin' not in leader
            assert 'email' not in leader


class TestAccessRequestNoEnumeration:
    def _body(self, seeded_app, email):
        return {
            'email': email, 'password': 'securepass1', 'first_name': 'A',
            'last_name': 'B', 'professional_role': 'nurse',
            'organisation_guid': seeded_app['org_guid'],
            'requested_phases': [], 'chosen_leader_guid': seeded_app['su_guid'],
        }

    def test_existing_and_new_email_get_the_same_answer(self, app, client, seeded_app):
        from src.models.access_request import AccessRequest
        known = client.post('/api/public/access-request',
                            json=self._body(seeded_app, seeded_app['pro_email']))
        new = client.post('/api/public/access-request',
                          json=self._body(seeded_app, 'brand-new@test.com'))
        assert known.status_code == new.status_code == 202
        assert known.get_json() == new.get_json()
        assert 'already' not in known.get_data(as_text=True).lower()
        with app.app_context():
            s = get_session()
            # The known email stores nothing; the new one is queued.
            assert s.query(AccessRequest).filter_by(email=seeded_app['pro_email']).count() == 0
            assert s.query(AccessRequest).filter_by(email='brand-new@test.com').count() == 1


# ---------------------------------------------------------------------------
# DEBT-48 — partner / read-grant CSRF on cookie auth
# ---------------------------------------------------------------------------

PARTNER_BODY = {'display_name': 'QC Partner AB', 'country_code': 'SE',
                'contact_email': 'x@example.org', 'auth_kind': 'none',
                'allowed_services': ['cdr.pdhc']}


class TestPartnerCsrf:
    def test_cookie_write_without_csrf_is_refused(self, client, seeded_app):
        with client.session_transaction() as s:
            s['token'] = seeded_app['su_token']
        r = client.post('/api/admin/partners', json=PARTNER_BODY)
        assert r.status_code == 401

    def test_cookie_write_with_forged_csrf_is_refused(self, client, seeded_app):
        with client.session_transaction() as s:
            s['token'] = seeded_app['su_token']
        r = client.post('/api/admin/partners', json=PARTNER_BODY,
                        headers={'X-CSRFToken': 'forged'})
        assert r.status_code == 401

    def test_cookie_write_with_page_csrf_succeeds(self, client, seeded_app):
        h = _session_with_csrf(client, seeded_app['su_token'])
        r = client.post('/api/admin/partners', json=PARTNER_BODY, headers=h)
        assert r.status_code == 201, r.get_data(as_text=True)

    def test_cookie_read_needs_no_csrf(self, client, seeded_app):
        with client.session_transaction() as s:
            s['token'] = seeded_app['su_token']
        assert client.get('/api/admin/partners').status_code == 200

    def test_bearer_write_needs_no_csrf(self, client, seeded_app):
        r = client.post('/api/admin/partners', json=PARTNER_BODY,
                        headers=_bearer(seeded_app['su_token']))
        assert r.status_code == 201

    def test_read_grant_issue_on_cookie_needs_csrf(self, client, seeded_app):
        p = client.post('/api/admin/partners', json=PARTNER_BODY,
                        headers=_bearer(seeded_app['su_token'])).get_json()['partner_guid']
        body = {'org_guids': [seeded_app['org_guid']], 'cdrs': ['cdr2'], 'hours': 1,
                'purpose_code': 'statistics'}
        with client.session_transaction() as s:
            s['token'] = seeded_app['su_token']
        assert client.post(f'/api/admin/partners/{p}/read-grants', json=body).status_code == 401
        h = _session_with_csrf(client, seeded_app['su_token'])
        r = client.post(f'/api/admin/partners/{p}/read-grants', json=body, headers=h)
        assert r.status_code == 201, r.get_data(as_text=True)
        grant = r.get_json()['guid']
        # Revoke is a write too.
        client2 = client.application.test_client()
        with client2.session_transaction() as s:
            s['token'] = seeded_app['su_token']
        assert client2.post(f'/api/admin/read-grants/{grant}/revoke').status_code == 401


# ---------------------------------------------------------------------------
# DEBT-48 — CORS credentials only on /api/*
# ---------------------------------------------------------------------------

class TestCorsScope:
    ORIGIN = {'Origin': 'http://localhost:9000'}

    def test_api_is_credentialed(self, client, seeded_app):
        r = client.get('/api/public/organisations', headers=self.ORIGIN)
        assert r.headers.get('Access-Control-Allow-Origin') == 'http://localhost:9000'
        assert r.headers.get('Access-Control-Allow-Credentials') == 'true'

    def test_html_pages_get_no_cors(self, client):
        r = client.get('/login', headers=self.ORIGIN)
        assert 'Access-Control-Allow-Origin' not in r.headers
        assert 'Access-Control-Allow-Credentials' not in r.headers


# ---------------------------------------------------------------------------
# DEBT-48 — password change ends the other sessions
# ---------------------------------------------------------------------------

class TestPasswordChangeRevokes:
    def test_api_change_flushes_other_tokens_and_returns_a_fresh_one(self, client, seeded_app):
        import time
        old = issue_token(seeded_app['pro_guid'], SECRET, expiry_hours=1)
        other = issue_token(seeded_app['pro_guid'], SECRET, expiry_hours=1)
        time.sleep(1.1)  # iat is whole seconds; the epoch is floored to the second
        r = client.post('/api/auth/change-password', headers=_bearer(old), json={
            'current_password': seeded_app['pro_pw'], 'new_password': 'brandnew123'})
        assert r.status_code == 200
        fresh = r.get_json()['token']
        assert client.get('/api/auth/me', headers=_bearer(other)).status_code == 401
        assert client.get('/api/auth/me', headers=_bearer(old)).status_code == 401
        assert client.get('/api/auth/me', headers=_bearer(fresh)).status_code == 200

    def test_epoch_is_bumped(self, app, client, seeded_app):
        from src.models.user import User
        r = client.post('/api/auth/change-password',
                        headers=_bearer(seeded_app['pro_token']),
                        json={'current_password': seeded_app['pro_pw'],
                              'new_password': 'brandnew123'})
        assert r.status_code == 200
        with app.app_context():
            u = get_session().query(User).filter_by(guid=seeded_app['pro_guid']).first()
            assert u.token_revocation_epoch is not None

    def test_web_change_keeps_this_browser_and_ends_others(self, app, seeded_app):
        import time
        other = issue_token(seeded_app['pro_guid'], SECRET, expiry_hours=1)
        time.sleep(1.1)
        c = app.test_client()
        with c.session_transaction() as s:
            s['token'] = issue_token(seeded_app['pro_guid'], SECRET, expiry_hours=1)
        r = c.post('/change-password', data={
            'current_password': seeded_app['pro_pw'], 'new_password': 'brandnew123'})
        assert r.status_code == 302
        assert c.get('/dashboard').status_code == 200  # still signed in
        assert c.get('/api/auth/me', headers=_bearer(other)).status_code == 401


# ---------------------------------------------------------------------------
# DEBT-48 — service key bytes, generic 500
# ---------------------------------------------------------------------------

class TestServiceKeyNonAscii:
    def test_non_ascii_key_is_401_not_500(self, app, seeded_app):
        app.config['INTERNAL_SERVICE_KEY'] = 'real-internal-key'
        c = app.test_client()
        r = c.get(f"/internal/organisations/{seeded_app['org_guid']}/push-config",
                  headers={'X-Service-Key': 'nyckel-åäö'})
        assert r.status_code == 401

    def test_correct_key_still_works(self, app, seeded_app):
        app.config['INTERNAL_SERVICE_KEY'] = 'real-internal-key'
        c = app.test_client()
        r = c.get(f"/internal/organisations/{seeded_app['org_guid']}/push-config",
                  headers={'X-Service-Key': 'real-internal-key'})
        assert r.status_code == 200


class TestGeneric500:
    def test_unexpected_error_hides_the_exception_text(self, app):
        @app.route('/__qc_boom')
        def _boom():
            raise RuntimeError('psycopg2 secret-detail /usr/local/www/sso')

        r = app.test_client().get('/__qc_boom')
        assert r.status_code == 500
        body = r.get_data(as_text=True)
        assert 'secret-detail' not in body
        assert r.get_json() == {'error': 'internal_error', 'message': 'Internal server error'}


# ---------------------------------------------------------------------------
# SU console — confirm() messages are JS-escaped
# ---------------------------------------------------------------------------

class TestConfirmEscaping:
    def test_quote_in_email_cannot_break_out_of_confirm(self, app, seeded_app):
        from src.models.user import User
        evil = "o'neil+x@test.com"
        with app.app_context():
            s = get_session()
            s.add(User(email=evil, password_hash=hash_password('x' * 10),
                       user_type='professional'))
            s.commit()
        c = app.test_client()
        with c.session_transaction() as sess:
            sess['token'] = seeded_app['su_token']
        html = c.get('/admin').get_data(as_text=True)
        assert 'Delete user' in html
        # Every confirm() that names a person is built with |tojson now.
        assert "confirm('Delete user" not in html
        assert 'o\\u0027neil' in html


# ---------------------------------------------------------------------------
# DEBT-45 — image build context ignores secrets and backups
# ---------------------------------------------------------------------------

class TestDockerIgnore:
    def _patterns(self, path):
        with open(path) as f:
            return {ln.strip() for ln in f if ln.strip() and not ln.startswith('#')}

    def test_app_dockerignore_excludes_env_and_backups(self):
        pats = self._patterns(os.path.join(APP_DIR, '.dockerignore'))
        for p in ('.env', '.env.*', '.env.bak*', '*.bak*', '*.pre*', 'tests/'):
            assert p in pats, p
        assert '!.env.example' in pats

    def test_gitignore_excludes_backups(self):
        pats = self._patterns(os.path.join(REPO_DIR, '.gitignore'))
        for p in ('.env.bak*', '*.bak*', '*.pre*'):
            assert p in pats, p
