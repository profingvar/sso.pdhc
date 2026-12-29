"""EPS C3b (#1101) — the relative redemption web flow (/relative/redeem/<token>).

The QR/OCR landing page: the relative logs in or creates a 'relative' account,
and sso redeems the invite in eps AS the relative. eps is mocked at its single
outbound seam (eps_client._http_post), so these tests pin sso's behaviour, not
eps's.
"""
import re
import uuid

import pytest

from src.app import create_app
from src.db import get_session
from src.services import eps_client
from src.services.auth_service import hash_password
from src.models.user import User
from src.models.relative import Relative

SECRET = 'test-secret-key-not-for-production'
TOKEN = 'inv_tok_abc123'


@pytest.fixture
def app():
    from src.middleware.rate_limit import reset_rate_limits
    reset_rate_limits()
    return create_app({
        'TESTING': True,
        'SECRET_KEY': SECRET,
        'WTF_CSRF_ENABLED': False,
        'SESSION_EXPIRY_HOURS': 1,
        'ALLOWED_ORIGINS': ['http://localhost:9000'],
        'ALLOWED_CALLBACK_URLS': ['http://localhost:9000/callback'],
        'SERVICE_CREDENTIALS': {'test-client': 'test-secret'},
        'EPS_BASE_URL': 'http://eps.test',
        'EPS_API_KEY': 'k',
    })


@pytest.fixture
def client(app):
    return app.test_client()


class _Resp:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.headers = {}

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


@pytest.fixture
def eps_ok(monkeypatch):
    """eps redeem answers 201 with a grant."""
    calls = {}

    def fake(url, headers, body, timeout):
        calls['url'] = url
        calls['headers'] = headers
        calls['body'] = body
        return _Resp(201, {"guid": str(uuid.uuid4()),
                           "proxy_user_guid": str(uuid.uuid4()),
                           "is_active": True})
    monkeypatch.setattr(eps_client, "_http_post", fake)
    return calls


def _seed_relative(app, email='mutter@test.com', pw='relpass12'):
    with app.app_context():
        s = get_session()
        u = User(guid=str(uuid.uuid4()), email=email,
                 password_hash=hash_password(pw), user_type='relative',
                 is_su_admin=False)
        s.add(u)
        s.flush()
        s.add(Relative(user_id=u.id, display_name='Mutter'))
        s.commit()
        s.close()


# --- GET page -------------------------------------------------------------

def test_page_renders_and_names_no_patient(client):
    r = client.get(f'/relative/redeem/{TOKEN}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'hjälpa en patient' in html.lower()
    # #1103: the page asks for the RELATIVE's OWN personnummer (an empty field),
    # and still reveals nothing about the patient — no personnummer VALUE is
    # embedded anywhere on the page.
    assert 'name="personnummer"' in html
    assert not re.search(r'value="\d{6,}', html)


# --- register path --------------------------------------------------------

def test_register_creates_relative_and_redeems(client, app, eps_ok):
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'register', 'email': 'papi@test.com',
        'password': 'papipass12', 'display_name': 'Papi',
        'personnummer': '199210101719'})
    assert r.status_code == 200
    assert 'klart' in r.get_data(as_text=True).lower()
    # the account now exists as a relative, with its own personnummer stored
    # normalised to YYYYMMDD-NNNN (#1103)
    with app.app_context():
        s = get_session()
        u = s.query(User).filter_by(email='papi@test.com').first()
        assert u is not None and u.user_type == 'relative'
        rel = s.query(Relative).filter_by(user_id=u.id).first()
        assert rel.personnummer == '19921010-1719'
    # and eps was called as the relative, carrying the token
    assert eps_ok['body'] == {'token': TOKEN}
    assert eps_ok['headers']['Authorization'].startswith('Bearer ')
    assert eps_ok['url'].endswith('/api/v1/patient/proxy-grants/redeem')


def test_register_requires_personnummer(client, app, eps_ok):
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'register', 'email': 'nopnr@test.com',
        'password': 'papipass12', 'display_name': 'No Pnr'})
    assert r.status_code == 200
    assert 'personnummer' in r.get_data(as_text=True).lower()
    # no account was created without a personnummer
    with app.app_context():
        assert get_session().query(User).filter_by(
            email='nopnr@test.com').first() is None


def test_register_strips_dash_and_spaces_in_personnummer(client, app, eps_ok):
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'register', 'email': 'dash@test.com',
        'password': 'papipass12', 'personnummer': '19901111-2428'})
    assert r.status_code == 200
    assert 'klart' in r.get_data(as_text=True).lower()
    with app.app_context():
        s = get_session()
        u = s.query(User).filter_by(email='dash@test.com').first()
        rel = s.query(Relative).filter_by(user_id=u.id).first()
        assert rel.personnummer == '19901111-2428'


def test_register_rejects_malformed_personnummer(client, app):
    # 11 digits (too short) and an impossible date are both refused, and no
    # account is created.
    for bad in ('1990111124', '19901345-2428'):
        r = client.post(f'/relative/redeem/{TOKEN}', data={
            'mode': 'register', 'email': f'bad{bad[:4]}@test.com',
            'password': 'papipass12', 'personnummer': bad})
        assert r.status_code == 200
        assert 'personnummer' in r.get_data(as_text=True).lower()
    with app.app_context():
        assert get_session().query(User).filter(
            User.email.like('bad%@test.com')).first() is None


def test_register_short_password_is_rejected(client, app):
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'register', 'email': 'x@test.com', 'password': 'short'})
    assert r.status_code == 200
    assert 'minst' in r.get_data(as_text=True).lower()
    with app.app_context():
        assert get_session().query(User).filter_by(
            email='x@test.com').first() is None


def test_register_duplicate_email_tells_to_log_in(client, app, eps_ok):
    _seed_relative(app, email='dup@test.com')
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'register', 'email': 'dup@test.com', 'password': 'whatever12'})
    assert 'logga in' in r.get_data(as_text=True).lower()


# --- login path -----------------------------------------------------------

def test_existing_relative_logs_in_and_redeems(client, app, eps_ok):
    _seed_relative(app)
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'login', 'email': 'mutter@test.com', 'password': 'relpass12'})
    assert r.status_code == 200 and 'klart' in r.get_data(as_text=True).lower()
    assert eps_ok['body'] == {'token': TOKEN}


def test_wrong_password_reshows_form(client, app, eps_ok):
    _seed_relative(app)
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'login', 'email': 'mutter@test.com', 'password': 'WRONG'})
    assert 'fel e-post eller lösenord' in r.get_data(as_text=True).lower()


# --- eps outcomes ---------------------------------------------------------

def test_invalid_invite_is_surfaced(client, app, monkeypatch):
    _seed_relative(app)
    monkeypatch.setattr(eps_client, "_http_post",
                        lambda *a, **k: _Resp(404, {"error": "Invite not found"}))
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'login', 'email': 'mutter@test.com', 'password': 'relpass12'})
    assert 'ogiltig' in r.get_data(as_text=True).lower()


def test_already_active_is_a_benign_done(client, app, monkeypatch):
    _seed_relative(app)
    monkeypatch.setattr(eps_client, "_http_post",
                        lambda *a, **k: _Resp(409, {"error": "already"}))
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'login', 'email': 'mutter@test.com', 'password': 'relpass12'})
    html = r.get_data(as_text=True).lower()
    assert 'klart' in html and 'redan' in html


def test_eps_unavailable_is_surfaced(client, app, monkeypatch):
    _seed_relative(app)
    monkeypatch.setattr(eps_client, "_http_post",
                        lambda *a, **k: _Resp(500, None))
    r = client.post(f'/relative/redeem/{TOKEN}', data={
        'mode': 'login', 'email': 'mutter@test.com', 'password': 'relpass12'})
    assert 'inte tillgänglig' in r.get_data(as_text=True).lower()
