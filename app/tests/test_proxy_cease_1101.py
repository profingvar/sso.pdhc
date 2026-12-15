"""EPS C3b (#1101) sso side — delegation withdrawn when the patient app ceases.

Two triggers (operator): the EVENT (patient-link removed / account closed) →
immediate cascade to eps; and ABANDONMENT (no login for N days) → the sweep.
Both call eps system-revoke, which is mocked here at eps_client's HTTP seam or
at system_revoke_proxy, so these tests pin sso's behaviour.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.app import create_app
from src.db import get_session
from src.services.auth_service import hash_password
from src.services import eps_client, proxy_inactivity
from src.services import patient_link as pl
from src.models.user import User
from src.models.patient_link import PatientLink

SECRET = 'test-secret-key-not-for-production'


@pytest.fixture
def app():
    from src.middleware.rate_limit import reset_rate_limits
    reset_rate_limits()
    return create_app({
        'TESTING': True, 'SECRET_KEY': SECRET, 'WTF_CSRF_ENABLED': False,
        'ALLOWED_ORIGINS': [], 'ALLOWED_CALLBACK_URLS': [],
        'SERVICE_CREDENTIALS': {},
        'EPS_BASE_URL': 'http://eps.test', 'EPS_API_KEY': 'k',
    })


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body, self.headers = status, body, {}

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


def _mk_patient(s, email, *, last_login=None, created=None):
    u = User(guid=str(uuid.uuid4()), email=email,
             password_hash=hash_password('pw12pw12'), user_type='patient',
             is_su_admin=False)
    if created is not None:
        u.created_at = created
    if last_login is not None:
        u.last_login_at = last_login
    s.add(u)
    s.flush()
    ipg = str(uuid.uuid4())
    s.add(PatientLink(guid=str(uuid.uuid4()), user_guid=u.guid,
                      ips_patient_guid=ipg,
                      care_unit_guid=str(uuid.uuid4()),
                      linked_by_user_guid=u.guid, method='test'))
    s.commit()
    return u, ipg


# --- eps_client.system_revoke_proxy ---------------------------------------

class TestEpsClient:
    def test_200_returns_summary(self, app, monkeypatch):
        monkeypatch.setattr(eps_client, "_http_post",
                            lambda *a, **k: _Resp(200, {"grants_revoked": 2,
                                                        "invites_revoked": 1}))
        with app.app_context():
            r = eps_client.system_revoke_proxy(app.config, str(uuid.uuid4()), "x")
            assert r["grants_revoked"] == 2

    def test_500_is_unavailable(self, app, monkeypatch):
        monkeypatch.setattr(eps_client, "_http_post",
                            lambda *a, **k: _Resp(500, None))
        with app.app_context():
            with pytest.raises(eps_client.EpsRefusal) as e:
                eps_client.system_revoke_proxy(app.config, str(uuid.uuid4()), "x")
            assert e.value.code == eps_client.UNAVAILABLE

    def test_not_configured(self, app, monkeypatch):
        with app.app_context():
            app.config['EPS_BASE_URL'] = ''
            with pytest.raises(eps_client.EpsRefusal) as e:
                eps_client.system_revoke_proxy(app.config, str(uuid.uuid4()), "x")
            assert e.value.code == eps_client.NOT_CONFIGURED


# --- event cascade: su_unlink → eps system-revoke -------------------------

class TestUnlinkCascade:
    def test_unlink_cascades_revoke_for_that_patient(self, app, monkeypatch):
        calls = []
        monkeypatch.setattr(eps_client, "system_revoke_proxy",
                            lambda config, g, reason: calls.append((str(g), reason)))
        with app.app_context():
            s = get_session()
            su = User(guid=str(uuid.uuid4()), email='su@test.com',
                      password_hash=hash_password('pw12pw12'),
                      user_type='professional', is_su_admin=True)
            s.add(su)
            patient, ipg = _mk_patient(s, 'pat@test.com')
            pl.su_unlink(s, su, user_guid=patient.guid, reason='test unlink')
            s.commit()
            # the link is gone...
            assert pl.current_link(s, patient.guid) is None
            # ...and eps was told to revoke that patient's delegations
            assert calls == [(ipg, 'patient_unlinked')]

    def test_cascade_failure_does_not_break_unlink(self, app, monkeypatch):
        def boom(*a, **k):
            raise eps_client.EpsRefusal(eps_client.UNAVAILABLE, 'down')
        monkeypatch.setattr(eps_client, "system_revoke_proxy", boom)
        with app.app_context():
            s = get_session()
            su = User(guid=str(uuid.uuid4()), email='su2@test.com',
                      password_hash=hash_password('pw12pw12'),
                      user_type='professional', is_su_admin=True)
            s.add(su)
            patient, ipg = _mk_patient(s, 'pat2@test.com')
            # must NOT raise despite eps being down
            pl.su_unlink(s, su, user_guid=patient.guid, reason='test')
            s.commit()
            assert pl.current_link(s, patient.guid) is None


# --- abandonment sweep -----------------------------------------------------

class TestInactivitySweep:
    def test_only_inactive_linked_patients_are_swept(self, app, monkeypatch):
        revoked = []
        monkeypatch.setattr(eps_client, "system_revoke_proxy",
                            lambda config, g, reason: revoked.append(str(g))
                            or {"grants_revoked": 1, "invites_revoked": 0})
        now = datetime.now(timezone.utc)
        with app.app_context():
            s = get_session()
            # inactive: last login 400 days ago
            _old, old_ipg = _mk_patient(s, 'old@test.com',
                                        last_login=now - timedelta(days=400))
            # active: last login 10 days ago
            _new, new_ipg = _mk_patient(s, 'new@test.com',
                                        last_login=now - timedelta(days=10))
            # never logged in but created recently -> treated as active
            _fresh, fresh_ipg = _mk_patient(s, 'fresh@test.com',
                                            created=now - timedelta(days=5))
            res = proxy_inactivity.sweep(s, app.config, days=365, dry_run=False)
            s.commit()
        assert res['candidates'] == 1 and res['revoked'] == 1
        assert revoked == [old_ipg]
        assert new_ipg not in revoked and fresh_ipg not in revoked

    def test_dry_run_changes_nothing(self, app, monkeypatch):
        called = []
        monkeypatch.setattr(eps_client, "system_revoke_proxy",
                            lambda *a, **k: called.append(1))
        now = datetime.now(timezone.utc)
        with app.app_context():
            s = get_session()
            _mk_patient(s, 'old2@test.com', last_login=now - timedelta(days=400))
            res = proxy_inactivity.sweep(s, app.config, days=365, dry_run=True)
        assert res['candidates'] == 1 and res['revoked'] == 0 and res['dry_run']
        assert called == []
