"""#1101 — the blob's clinical patient_guid is the LINKED eps/ips patient.

Root cause of the patient-app "Patient record not found in IPS" 404 (found
2026-12-16 with the first real patient, Elias): care created the ips patient
FIRST, so the ips PatientIndex.guid and the sso `patients.guid` differ. The
access blob advertised the sso-internal `patients.guid`, which ips resolves
directly against PatientIndex.guid — a miss, so every eps call from the patient
app 404'd (Anhöriga, #1072 forms, the extract).

The fix: once care has LINKED the account, build_access_blob must set
`patient_guid` to `patient_link.ips_patient_guid`. These tests prove the linked
value wins, that it genuinely differs from the sso patients.guid, and that an
UNLINKED patient still falls back to the sso guid (behaviour unchanged).
"""
import uuid

from src.db import get_session
from src.models.user import User
from src.models.patient import Patient
from src.models.patient_link import PatientLink
from src.services.auth_service import build_access_blob


def _blob_for_user_guid(app, user_guid):
    with app.app_context():
        s = get_session()
        user = s.query(User).filter_by(guid=user_guid).one()
        blob = build_access_blob(user, s)
        s.close()
        return blob


def test_linked_patient_guid_is_the_ips_guid_not_the_sso_guid(app, seeded_app):
    """The seeded patient has an sso Patient row (its own random guid). Add a
    link whose ips_patient_guid differs, and the blob must advertise the ips
    one. Without the fix the blob carried the sso patients.guid and ips 404'd.
    """
    ips_guid = str(uuid.uuid4())
    with app.app_context():
        s = get_session()
        pat = s.query(User).filter_by(guid=seeded_app['pat_guid']).one()
        sso_patient_guid = s.query(Patient).filter_by(user_id=pat.id).one().guid
        # care linked this account to an ips patient created earlier
        s.add(PatientLink(guid=str(uuid.uuid4()), user_guid=pat.guid,
                          ips_patient_guid=ips_guid,
                          care_unit_guid=str(uuid.uuid4()),
                          linked_by_user_guid=pat.guid, method='invite'))
        s.commit()
        s.close()

    # the scenario is only meaningful when the two guids really differ
    assert ips_guid != sso_patient_guid

    blob = _blob_for_user_guid(app, seeded_app['pat_guid'])
    assert blob['user_type'] == 'patient'
    # THE FIX: clinical identity == the linked ips patient
    assert blob['patient_guid'] == ips_guid
    assert blob['patient_guid'] != sso_patient_guid
    # the link sub-object agrees
    assert blob['patient_link']['ips_patient_guid'] == ips_guid


def test_unlinked_patient_falls_back_to_sso_patient_guid(app, seeded_app):
    """No link yet: the blob still carries the sso patients.guid, and
    patient_link is None. Proves the fix only overrides when a link exists."""
    with app.app_context():
        s = get_session()
        pat = s.query(User).filter_by(guid=seeded_app['pat_guid']).one()
        sso_patient_guid = s.query(Patient).filter_by(user_id=pat.id).one().guid
        s.close()

    blob = _blob_for_user_guid(app, seeded_app['pat_guid'])
    assert blob['patient_guid'] == sso_patient_guid
    assert blob['patient_link'] is None
