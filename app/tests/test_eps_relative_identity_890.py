"""EPS C3a (#890) — the 'relative' user_type, its profile, and its blob.

A relative is a private individual who acts for a patient via a grant the PATIENT
creates in ips.pdhc (#889). sso holds IDENTITY ONLY. These tests pin the three
load-bearing properties of plans/eps_relative_identity.md:

  §1  the blob carries identity only — user_type='relative' + the actor's guid;
  §3  it OMITS organization_ids (not []) and NEVER carries affiliations, so Rule
      24 scoping reads "see nothing" and no institutional authority can leak in;
      is_su_admin stays False.
  §2  the account is "exactly as weak as a patient's": a simple register door.

Each assertion that a field is ABSENT is a control for a specific way the branch
could go wrong (an affiliation making the relative a de-facto professional, an
empty org list widening Rule 24, an SU flag). A blob that merely "has a
relative_guid" would pass a weaker test and still be unsafe.
"""
import uuid

import pytest

from src.db import get_session
from src.services.auth_service import hash_password, build_access_blob
from src.models.user import User
from src.models.relative import Relative


REL_PW = 'relpass12'


@pytest.fixture
def relative_user(app):
    """A seeded relative account. Returns its guids/email."""
    with app.app_context():
        s = get_session()
        u = User(guid=str(uuid.uuid4()), email='mutter@test.com',
                 password_hash=hash_password(REL_PW), user_type='relative',
                 is_su_admin=False)
        s.add(u)
        s.flush()
        r = Relative(user_id=u.id, display_name='Mutter Eliasson')
        s.add(r)
        s.commit()
        out = {'user_guid': u.guid, 'relative_guid': r.guid,
               'email': u.email}
        s.close()
        return out


def _login(client, email, password):
    return client.post('/api/auth/login',
                       json={'email': email, 'password': password})


def _auth(token):
    return {'Authorization': f'Bearer {token}'}


# --- The model -------------------------------------------------------------

class TestRelativeModel:
    def test_fhir_resource_type_is_relatedperson(self):
        assert Relative.FHIR_RESOURCE_TYPE == 'RelatedPerson'

    def test_user_back_populates_relative(self, app, relative_user):
        with app.app_context():
            s = get_session()
            u = s.query(User).filter_by(guid=relative_user['user_guid']).first()
            assert u.user_type == 'relative'
            assert u.relative is not None
            assert u.relative.display_name == 'Mutter Eliasson'

    def test_deleting_user_cascades_to_relative(self, app, relative_user):
        with app.app_context():
            s = get_session()
            u = s.query(User).filter_by(guid=relative_user['user_guid']).first()
            s.delete(u)
            s.commit()
            assert s.query(Relative).filter_by(
                guid=relative_user['relative_guid']).first() is None


# --- The blob (§1, §3) -----------------------------------------------------

class TestRelativeBlob:
    def _blob(self, app, user_guid):
        with app.app_context():
            s = get_session()
            u = s.query(User).filter_by(guid=user_guid).first()
            return build_access_blob(u, s)

    def test_identity_only_fields_present(self, app, relative_user):
        blob = self._blob(app, relative_user['user_guid'])
        assert blob['user_type'] == 'relative'
        assert blob['user_guid'] == relative_user['user_guid']
        assert blob['relative_guid'] == relative_user['relative_guid']
        assert blob['display_name'] == 'Mutter Eliasson'
        assert blob['fhir_resource_type'] == 'RelatedPerson'
        assert blob['is_su_admin'] is False

    def test_organization_ids_is_OMITTED_not_empty(self, app, relative_user):
        # §3: sending [] would be new behaviour that could widen Rule 24;
        # omitting it matches the patient branch, which consumers tolerate.
        blob = self._blob(app, relative_user['user_guid'])
        assert 'organization_ids' not in blob
        assert 'organization_caregivers' not in blob

    def test_no_affiliations_ever(self, app, relative_user):
        # §3 "the dangerous corollary": a relative with an affiliation would be
        # a professional wearing the wrong user_type. The relative branch must
        # not call build_affiliations_for_blob at all.
        blob = self._blob(app, relative_user['user_guid'])
        assert 'affiliations' not in blob
        assert 'employments' not in blob
        assert 'active_affiliation_guid' not in blob
        assert 'session_phases' not in blob
        assert 'effective_phases' not in blob

    def test_not_confused_with_other_types(self, app, relative_user):
        blob = self._blob(app, relative_user['user_guid'])
        assert 'professional_guid' not in blob
        assert 'patient_guid' not in blob

    def test_me_endpoint_returns_relative_blob(self, client, relative_user):
        # The eps consumer side (require_patient_or_proxy) admits a proxy ONLY
        # when the blob says user_type == 'relative'. Prove /api/auth/me emits
        # exactly that over the real login path.
        token = _login(client, relative_user['email'], REL_PW).get_json()['token']
        data = client.get('/api/auth/me', headers=_auth(token)).get_json()
        assert data['user_type'] == 'relative'
        assert data['user_guid'] == relative_user['user_guid']
        assert 'organization_ids' not in data
        assert 'affiliations' not in data


# --- The register door (§2) ------------------------------------------------

class TestRelativeRegister:
    def test_creates_account_and_profile(self, client, app):
        r = client.post('/api/relative/register',
                        json={'email': 'papi@test.com', 'password': 'papipass12',
                              'display_name': 'Papi Eliasson'})
        assert r.status_code == 201
        body = r.get_json()
        assert body['status'] == 'created'
        assert body['user_guid'] and body['relative_guid']
        with app.app_context():
            s = get_session()
            u = s.query(User).filter_by(email='papi@test.com').first()
            assert u is not None and u.user_type == 'relative'
            assert u.is_su_admin is False
            assert u.relative.display_name == 'Papi Eliasson'

    def test_registered_account_can_log_in_as_relative(self, client):
        client.post('/api/relative/register',
                    json={'email': 'papi2@test.com', 'password': 'papipass12'})
        token = _login(client, 'papi2@test.com', 'papipass12').get_json()['token']
        data = client.get('/api/auth/me', headers=_auth(token)).get_json()
        assert data['user_type'] == 'relative'

    def test_bad_email_is_400(self, client):
        r = client.post('/api/relative/register',
                        json={'email': 'not-an-email', 'password': 'papipass12'})
        assert r.status_code == 400
        assert r.get_json()['error'] == 'validation_error'

    def test_short_password_is_400(self, client):
        r = client.post('/api/relative/register',
                        json={'email': 'x@test.com', 'password': 'short'})
        assert r.status_code == 400

    def test_duplicate_email_is_409(self, client, relative_user):
        r = client.post('/api/relative/register',
                        json={'email': relative_user['email'],
                              'password': 'whatever12'})
        assert r.status_code == 409
        assert r.get_json()['error'] == 'email_taken'
