"""Auth service — login, password verification, access blob assembly."""
import bcrypt
import os
from datetime import datetime, timezone

from src.db import get_db
from src.models.user import User
from src.models.patient import Patient
from src.models.professional import Professional
from src.models.relative import Relative
from src.models.membership import Membership
from src.models.organisation import Organisation
from src.models.user_organisation import UserOrganisation


def verify_password(plain_password, password_hash):
    """Verify a plain password against a bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        password_hash.encode('utf-8'),
    )


def hash_password(plain_password):
    """Hash a password with bcrypt."""
    return bcrypt.hashpw(
        plain_password.encode('utf-8'),
        bcrypt.gensalt(),
    ).decode('utf-8')


_DUMMY_HASH = None


def _dummy_hash():
    """A real bcrypt hash of nothing in particular, made once per process. An
    unknown email is checked against it so that "no such account" costs the
    same time as "wrong password"."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password('no-such-account')
    return _DUMMY_HASH


def _audit_login(event, user, detail):
    from flask import has_request_context, request
    from src.services.audit_log import audit
    audit(event, user_guid=user.guid, detail=dict(detail, email=user.email),
          ip=request.remote_addr if has_request_context() else None)


def authenticate_user(email, password, session):
    """Authenticate by email + password. Returns User or None.

    THE one place a password login is decided (#1040): the HTML form at
    /login and POST /api/auth/login both call this, so the lockout below
    cannot differ between them.

    None means "not let in" and deliberately says no more. An unknown email, a
    wrong password and a locked account all return None, and all three do the
    bcrypt work, so a caller cannot tell them apart by answer or by timing.
    WHY it was None is in the audit log (`login_locked`,
    `login_refused_locked`) and visible to an SU; see services/login_lockout.
    """
    from src.services import login_lockout
    user = session.query(User).filter_by(email=email).first()
    if user is None:
        verify_password(password, _dummy_hash())
        return None
    until = login_lockout.locked_until(session, user.guid)
    password_ok = verify_password(password, user.password_hash)
    if until is not None:
        # Locked: refused even with the right password. Not counted and not
        # extended — the lock ends when it was set to end.
        _audit_login('login_refused_locked', user,
                     {'locked_until': until.isoformat()})
        return None
    if not password_ok:
        new_lock = login_lockout.record_failure(session, user.guid)
        if new_lock is not None:
            _audit_login('login_locked', user,
                         {'locked_until': new_lock.isoformat(),
                          'after_failures': login_lockout.MAX_FAILURES})
        return None
    login_lockout.record_success(session, user.guid)
    # #1101: stamp last activity, so the proxy-invite inactivity sweep can tell
    # an abandoned patient-app account from an active one. The caller commits
    # (the login flow already does, to persist the lockout reset).
    user.last_login_at = datetime.now(timezone.utc)
    return user


# M0 #409 (the old #196 final act): the pre-reform blob fields, dual-emitted
# since S6 so un-migrated consumers kept working. Every consumer now reads
# the reform fields first (survey re-verified 2026-07-10; the last hard
# readers — contract JWT claims, request map_role/organisation_warning —
# were fixed the same day). Flip SSO_EMIT_LEGACY_BLOB_FIELDS=false after a
# soak period to stop emitting them; flip back to re-emit instantly.
LEGACY_BLOB_FIELDS = (
    'organization_ids', 'organisation_warning', 'organization_caregivers',
    'professional_role', 'groups', 'effective_phases',
)


def _emit_legacy_fields() -> bool:
    return os.environ.get(
        'SSO_EMIT_LEGACY_BLOB_FIELDS', 'true').lower() in ('1', 'true', 'yes')


def _finalize_blob(blob):
    if blob.get('user_type') == 'professional' and not _emit_legacy_fields():
        for key in LEGACY_BLOB_FIELDS:
            blob.pop(key, None)
    return blob


def build_access_blob(user, session, session_id=None, token_payload=None):
    """Build the access blob for /api/auth/me response.

    Returns dict with:
    - user_guid, email, user_type, is_su_admin, session_id
    - Patient: patient_guid, organisation_guid, in_registry, registries
    - Professional: professional_guid, professional_role, organization_ids,
      organization_caregivers (#188), groups, effective_phases

    ``session_id`` is the ``sid`` claim from the JWT carrying the
    request — stable across every /me / /me/service call validated
    against the same token (ticket #191). Consumers forward it as
    ``X-Operator-Session-Id`` on onward calls so downstream audit logs
    can correlate "all reads under this operator session" for the
    Lag (2022:913) chain-of-custody requirement.

    ``token_payload`` (#1040) is the decoded JWT that carried the request. For
    a patient it decides ``second_factor.verified``: that field is about THIS
    token, not about the account. A caller that passes no payload gets
    ``verified: false``, which is the safe direction.
    """
    blob = {
        'user_guid': user.guid,
        'email': user.email,
        'user_type': user.user_type,
        'is_su_admin': user.is_su_admin,
        # Ticket #43: so every page load can detect a pending SU-triggered reset
        # (sibling services honour this via /me/service and can redirect too).
        'must_change_password': bool(getattr(user, 'force_change_on_next_login', False)),
        # Ticket #191: stable per-session correlation id. None for legacy
        # tokens issued before #191 landed (no `sid` claim).
        'session_id': session_id,
    }

    if user.user_type == 'patient':
        patient = session.query(Patient).filter_by(user_id=user.id).first()
        if patient:
            blob['patient_guid'] = patient.guid
            blob['organisation_guid'] = patient.organisation_guid
            blob['in_registry'] = patient.in_registry
            blob['registries'] = patient.registries or []
            blob['fhir_resource_type'] = Patient.FHIR_RESOURCE_TYPE
        # #1040 (patient app). Both are ALWAYS present for a patient, so a
        # consumer never has to tell "absent" from "false":
        #   patient_link   null until care has linked the account to a patient
        #   second_factor  enrolled = the account; verified = this token
        from src.services.patient_link import current_link, link_for_blob
        from src.services.second_factor import second_factor_for_blob
        # #1101: the CLINICAL patient identity is the LINKED eps/ips patient,
        # not the sso-internal patients.guid. Every clinical consumer (eps
        # require_patient, patientapp, record) resolves blob['patient_guid']
        # directly against ips PatientIndex.guid, so once care has linked the
        # account the blob MUST advertise link.ips_patient_guid. The two guids
        # differ whenever the ips patient was created by care before the sso
        # patients row (the normal invite path), and without this every eps
        # call from the patient app 404s "Patient record not found in IPS".
        # The sso patients.guid never matched ips; it is kept only for the
        # sso-side registry fields set above.
        link = current_link(session, user.guid)
        if link is not None and link.ips_patient_guid:
            blob['patient_guid'] = link.ips_patient_guid
        blob['patient_link'] = link_for_blob(session, user)
        # #1049: the name a self-registered patient gave (patientapp's /me).
        # Null when SSO has none (invited and older accounts).
        from src.models.patient_profile import PatientProfile
        profile = session.query(PatientProfile).filter_by(user_guid=user.guid).first()
        blob['display_name'] = (f'{profile.given_name} {profile.family_name}'
                                if profile else None)
        blob['second_factor'] = second_factor_for_blob(session, user, token_payload)

    elif user.user_type == 'professional':
        professional = session.query(Professional).filter_by(user_id=user.id).first()
        if professional:
            blob['professional_guid'] = professional.guid
            blob['professional_role'] = professional.professional_role
            blob['fhir_resource_type'] = Professional.FHIR_RESOURCE_TYPE
        # Operator 2026-12-02: the patient card must say WHO set a diagnosis,
        # by name. A professional's blob carried no name, so every consumer
        # (icd11's recorder, the journal) fell back to the email. Identity,
        # not access: emitted before the activation gate, never a legacy
        # field. Null when SSO holds no name, as for a patient.
        _name = ' '.join(x.strip() for x in (
            (professional.first_name if professional else None) or '',
            (professional.last_name if professional else None) or '') if x.strip())
        blob['display_name'] = _name or None
        # #1054 (record.pdhc): HSA-id and legitimation. Identity, not access,
        # so emitted before the activation gate below and NOT in
        # LEGACY_BLOB_FIELDS: the kill-switch never removes them. Always all
        # four keys (null/false when nothing is recorded).
        from flask import current_app
        from src.services.professional_qualification import for_blob as _qual
        blob.update(_qual(session, professional, current_app.config))
        # #1055 (record.pdhc D4): the professional's second factor, the SAME
        # object and semantics as a patient's: enrolled = the account,
        # verified = THIS token. Before the activation gate (identity, not
        # access) and not a legacy field, so always present for a professional.
        from src.services.second_factor import second_factor_for_blob
        blob['second_factor'] = second_factor_for_blob(session, user, token_payload)

        # S9 (#411) activation gate: an unactivated professional gets a
        # NO-ACCESS blob — identity only, every scope/phase field empty —
        # so every consumer's existing phase/org gate denies without any
        # consumer-side change. Replaces the after-the-fact
        # organisation_warning flag (kept dual-emitted below for
        # un-migrated consumers until M0 #409 cleanup).
        from src.services.activation_service import is_activated
        if not is_activated(user):
            blob['activation_pending'] = True
            blob['organization_ids'] = []
            blob['organisation_warning'] = True
            blob['organization_caregivers'] = {}
            blob['groups'] = []
            blob['effective_phases'] = []
            blob['affiliations'] = []
            blob['active_affiliation_guid'] = None
            blob['employments'] = []
            blob['session_phases'] = []
            return _finalize_blob(blob)
        blob['activation_pending'] = False

        # Organisation IDs (many-to-many)
        user_orgs = session.query(UserOrganisation).filter_by(user_guid=user.guid).all()
        blob['organization_ids'] = [uo.organisation_guid for uo in user_orgs]
        blob['organisation_warning'] = len(user_orgs) == 0

        # Caregiver roll-up (#188 / PDL Ch 4 §§2,4). Map every org the
        # user belongs to onto its parent caregiver — or, when
        # parent_caregiver_guid is NULL (the org IS a caregiver), onto
        # the org's own guid. Lets consumers answer "what caregiver
        # does this org belong to?" without a second SSO call.
        org_caregivers = {}
        for uo in user_orgs:
            org = session.query(Organisation).filter_by(
                guid=uo.organisation_guid,
            ).first()
            if org is None:
                # Stale junction row; skip so we don't synthesise a
                # caregiver mapping for an org that no longer exists.
                continue
            org_caregivers[uo.organisation_guid] = (
                org.parent_caregiver_guid or uo.organisation_guid
            )
        blob['organization_caregivers'] = org_caregivers

        # Groups and phases are independent criteria (#57).
        #
        # `groups` reports the user's approved group memberships for
        # services that want to filter by group identity. `category` is
        # a free-form label on each group entry — it does NOT grant phase
        # access. (Field renamed from `group_type` in #60.)
        #
        # `effective_phases` comes exclusively from the `UserPhase` table
        # (SU grants, #46). A user who is an approved member of an
        # "analysis"-category group does NOT get the `analysis` phase for
        # free; SU must grant it explicitly.
        memberships = session.query(Membership).filter_by(
            user_guid=user.guid, status='approved'
        ).all()

        groups = []
        for m in memberships:
            from src.models.group import Group
            group = session.query(Group).filter_by(guid=m.group_guid).first()
            if group:
                groups.append({
                    'group_guid': group.guid,
                    'group_name': group.name,
                    'category': group.category,  # free-form label only (#60)
                    'status': m.status,
                    'is_admin': m.is_admin,
                })

        # Direct UserPhase grants are the sole source of phase access.
        # Wrapped in try/except so a missing user_phases table (e.g.
        # migration skipped on a stale environment) degrades gracefully to
        # "no phases" — never 500s the access blob. After #57 the fallback
        # means the user has NO phases, not group-derived phases.
        effective_phases = set()
        try:
            from src.models.user_phase import UserPhase
            direct_phases = session.query(UserPhase).filter_by(
                user_guid=user.guid).all()
            for up in direct_phases:
                effective_phases.add(up.phase)
        except Exception:
            pass

        blob['groups'] = groups
        blob['effective_phases'] = sorted(effective_phases)

        # --- Access-model reform (S6, #402): affiliations[] + session phases.
        # Emitted ALONGSIDE the legacy organization_ids / professional_role /
        # groups / organization_caregivers (dual-emit) so un-migrated
        # consumers keep working; the legacy fields are removed in the
        # consumer-migration cleanup (M0, #409).
        from src.services.affiliation_service import (
            build_affiliations_for_blob, active_affiliations,
            resolve_session_phases,
        )
        from src.models.role import Role as _Role
        blob['affiliations'] = build_affiliations_for_blob(session, user.guid)
        # Main rule 2026-11-13: who the person is EMPLOYED by (one or more
        # vårdgivare). Informational - patient scope stays affiliations' units.
        from src.services.employment_service import employments_for_blob
        blob['employments'] = employments_for_blob(session, user.guid)
        # Active affiliation: default to the sole one when exactly one exists;
        # otherwise None (the session selects via the acting-as flow, S9).
        actives = active_affiliations(session, user.guid)
        active_guid = actives[0].guid if len(actives) == 1 else None
        blob['active_affiliation_guid'] = active_guid
        active_role = None
        if active_guid:
            active_role = session.query(_Role).filter_by(
                guid=actives[0].role_guid).first()
        # session_phases (S5, Option C): granted ∩ (active role permitted ∪
        # orthogonal). effective_phases stays the raw grant for dual-emit.
        blob['session_phases'] = resolve_session_phases(
            effective_phases, active_role)

    elif user.user_type == 'relative':
        # EPS C3a (#890): a private individual acting for a patient. The blob
        # carries IDENTITY ONLY — plans/eps_relative_identity.md §1. Three
        # rules are load-bearing and each is a deliberate omission, not a gap:
        #
        #  - organization_ids is OMITTED (not []), exactly as the patient
        #    branch omits it, so Rule 24 scoping reads "see nothing" by
        #    default. A relative belongs to no organisation (§3).
        #  - build_affiliations_for_blob is NEVER called here. A relative with
        #    an affiliation would be a professional wearing the wrong
        #    user_type — institutional authority obtained through a personal
        #    grant (§3, "the dangerous corollary").
        #  - is_su_admin stays False (from the base blob above).
        #
        # Authority is not here at all: a PatientProxyGrant the PATIENT creates
        # in ips.pdhc (#889) is resolved by ips from its own table on every
        # request (never baked into the token), which is what makes a revoked
        # grant take effect on the next request (§4). sso does not know which
        # patients a relative may act for, so the blob names only the actor.
        relative = session.query(Relative).filter_by(user_id=user.id).first()
        if relative:
            blob['relative_guid'] = relative.guid
            blob['display_name'] = relative.display_name
            blob['fhir_resource_type'] = Relative.FHIR_RESOURCE_TYPE

    return _finalize_blob(blob)
