"""Frontend routes — serves HTML templates for the web UI.

Uses Flask session (cookie) to store JWT token for authenticated views.
All form actions call the existing service layer directly (not HTTP API).
"""
import csv
import io
import os
import re

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, session, g, current_app, send_from_directory, abort,
    jsonify, Response,
)

from src.db import get_db
from src.services.jwt_service import issue_token, validate_token, revoke_token
from src.services.jwt_service import TokenExpiredError, TokenInvalidError, TokenRevokedError
from src.services.auth_service import authenticate_user, hash_password, verify_password
from src.services.audit_log import audit
from src.middleware.rate_limit import rate_limit

frontend_bp = Blueprint('frontend', __name__, template_folder='../templates')


# ---------------------------------------------------------------------------
# #784 B1/B3 — the person-registry CSV contract, in ONE place.
#
# Export writes these columns, the importer reads them, and the "Show template"
# panel in su_admin.html documents them. Before this the three disagreed: the
# API export emitted `user_guid` first and `professional_role` seventh, while
# the importer keyed on names and silently ignored anything it did not
# recognise -- so a round-trip looked like it worked and quietly dropped
# fields. Keeping the contract here means a column cannot be added to one half
# of the feature without the other half and the help text following.
#
# `required` is what the importer insists on; `ignored_on_import` marks the
# columns that exist so an export can be read by a human, not fed back.
# ---------------------------------------------------------------------------

USER_CSV_COLUMNS = [
    {'name': 'email', 'required': True,
     'help': 'Unique. A row whose email already exists is skipped, not updated.'},
    {'name': 'user_type', 'required': False,
     'help': "professional or patient. Defaults to professional when blank."},
    {'name': 'is_su_admin', 'required': False,
     'help': "true grants super-admin. Anything else, including blank, is false."},
    {'name': 'professional_role', 'required': False,
     'help': 'Only read for professionals. Defaults to "other".'},
    {'name': 'first_name', 'required': False, 'help': 'Professionals only.'},
    {'name': 'last_name', 'required': False, 'help': 'Professionals only.'},
    {'name': 'user_guid', 'required': False, 'ignored_on_import': True,
     'help': 'Written by export for reference. IGNORED on import — the server '
             'always assigns a fresh guid.'},
    {'name': 'created_at', 'required': False, 'ignored_on_import': True,
     'help': 'Written by export for reference. IGNORED on import.'},
]

EXPORT_COLUMNS = [c['name'] for c in USER_CSV_COLUMNS]

# Every imported account gets this password and must change it at first login.
# Stated in the UI because an SU importing 200 people needs to know that they
# all share a password until they log in.
IMPORT_DEFAULT_PASSWORD = 'changeme01'



# ---------------------------------------------------------------------------
# Context processor: inject current_user + is_group_admin into all templates
# ---------------------------------------------------------------------------

@frontend_bp.before_app_request
def _force_password_change_gate():
    """Ticket #43: block protected frontend paths until pending SU-reset is
    resolved.

    Allows: /login, /logout, /change-password, /static/*, /api/*, /fhir/*,
    /docs/*. Everything else redirects to /change-password when the logged-in
    user has force_change_on_next_login=True.
    """
    from flask import request as _req
    path = _req.path
    # Never touch API / FHIR / static / asset / auth paths.
    if (path.startswith('/api/') or path.startswith('/fhir/')
            or path.startswith('/static/') or path.startswith('/docs/')
            or path in ('/change-password', '/login', '/logout', '/favicon.ico')
            or path.startswith('/login/')):
        return None
    try:
        user = _get_session_user()
    except Exception:
        return None
    if user is not None and getattr(user, 'force_change_on_next_login', False):
        flash('An administrator reset your password. Please choose a new one.', 'warning')
        return redirect(url_for('frontend.change_password'))
    return None


@frontend_bp.app_context_processor
def inject_user():
    """Make current_user and is_group_admin available in all templates.

    Only performs DB lookups for frontend routes (not /api/) to avoid
    interfering with API request DB sessions.
    """
    from flask import request as current_request
    try:
        path = current_request.path
    except RuntimeError:
        return dict(current_user=None, is_group_admin=False)

    # Skip DB lookups for API routes
    if path.startswith('/api/') or path.startswith('/fhir/'):
        return dict(current_user=None, is_group_admin=False)

    try:
        user = _get_session_user()
    except Exception:
        return dict(current_user=None, is_group_admin=False)
    is_ga = False
    if user and user.user_type == 'professional':
        try:
            from src.models.membership import Membership
            db = get_db()
            is_ga = db.query(Membership).filter_by(
                user_guid=user.guid, status='approved', is_admin=True
            ).first() is not None
        except Exception:
            pass
    if user and user.is_su_admin:
        is_ga = True
    return dict(current_user=user, is_group_admin=is_ga)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_session_user():
    """Load user from JWT stored in Flask session. Returns User or None."""
    token = session.get('token')
    if not token:
        return None
    secret = current_app.config.get('SECRET_KEY', '')
    db = get_db()
    try:
        payload = validate_token(token, secret, db)
    except (TokenExpiredError, TokenInvalidError, TokenRevokedError):
        session.pop('token', None)
        return None
    from src.models.user import User
    return db.query(User).filter_by(guid=payload['sub']).first()


def _require_login(f):
    """Decorator: redirect to /login if not authenticated."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if _get_session_user() is None:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('frontend.login_page'))
        return f(*args, **kwargs)
    return decorated


def _require_su_login(f):
    """Decorator: require SU admin."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        user = _get_session_user()
        if user is None:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('frontend.login_page'))
        if not user.is_su_admin:
            flash('SU admin access required.', 'error')
            return redirect(url_for('frontend.dashboard'))
        return f(*args, **kwargs)
    return decorated


def _require_group_admin_login(f):
    """Decorator: require group admin or SU."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        user = _get_session_user()
        if user is None:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('frontend.login_page'))
        if user.is_su_admin:
            return f(*args, **kwargs)
        from src.models.membership import Membership
        db = get_db()
        admin_m = db.query(Membership).filter_by(
            user_guid=user.guid, status='approved', is_admin=True
        ).first()
        if admin_m is None:
            flash('Group admin access required.', 'error')
            return redirect(url_for('frontend.dashboard'))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# 9.h — Landing page / service list
# ---------------------------------------------------------------------------

@frontend_bp.route('/')
def landing():
    """Landing page: login, patient registration, professional access request.

    #784 A3: this used to read oath_overview.csv and pass a `services` list to
    the template, which rendered a platform service inventory with live health
    dots. Both the table and the card grid were removed -- a service inventory
    belongs to www.pdhc.se/services.html, which the PDHC button in the nav
    ribbon now reaches. The CSV read goes with them rather than being left to
    load a file nothing renders.
    """
    return render_template('landing.html')


# ---------------------------------------------------------------------------
# 9.b — Login / Logout
# ---------------------------------------------------------------------------

@frontend_bp.route('/login', methods=['GET', 'POST'])
def login_page():
    """Login page with SSO handshake support."""
    next_url = request.args.get('next', '')
    state = request.args.get('state', '')

    # Auto-redirect: if already logged in and next is provided
    if next_url and _get_session_user() is not None:
        from urllib.parse import urlencode
        from src.routes.second_factor_ui import (callback_allowed, patient_handshake,
                                                 professional_needs_step)
        # #1040: this branch minted a token and redirected to ANY `next`,
        # with no allowlist check — only the POST branch below had one. A
        # link to /login?next=<anywhere> opened by a logged-in user handed a
        # valid token to that address. Same rule on both branches now.
        if not callback_allowed(next_url):
            audit('login_redirect_refused', detail={'reason': 'callback_not_allowlisted'},
                  ip=request.remote_addr)
            flash('Callback URL not in allowlist.', 'warning')
            return redirect(url_for('frontend.dashboard'))
        secret = current_app.config.get('SECRET_KEY', '')
        expiry_hours = current_app.config.get('SESSION_EXPIRY_HOURS', 24)
        user = _get_session_user()
        if user.user_type == 'patient':
            # #1040: a patient's token reaches a service only after a second
            # factor, and carries the claim that says so.
            return patient_handshake(user, next_url, state)
        if professional_needs_step(user):
            # #1055: a professional WITH a factor (or an SU reset pending) is
            # handled like a patient: the service token carries the session's
            # claim, or the session steps up first. Without a factor: below,
            # unchanged.
            return patient_handshake(user, next_url, state)
        token = issue_token(user.guid, secret, expiry_hours=expiry_hours)
        params = {'token': token}
        if state:
            params['state'] = state
        return redirect(f"{next_url}?{urlencode(params)}")

    if _get_session_user() is not None and not next_url:
        return redirect(url_for('frontend.dashboard'))

    if request.method == 'POST':
        return _login_post(next_url, state)

    return render_template('login.html', next_url=next_url, state=state)


# #1040: the HTML login had NO rate limit while POST /api/auth/login had
# 20/min — the door with a UI was the less protected one (the #904 shape).
# Same decorator, same numbers. Only the POST is counted: loading the page
# must not use up a person's attempts.
#
# What the number means, measured in src/middleware/rate_limit.py and app.py:
#   * the client is `request.remote_addr`. In production ProxyFix(x_for=1)
#     sets it from the LAST X-Forwarded-For entry, i.e. what the reverse proxy
#     saw. If something else sits in front of that proxy, every client behind
#     it shares one address and one allowance.
#   * the log is in memory, PER gunicorn worker. With `--workers 2` the
#     enforced limit is about 40/min, not 20, and it resets on restart.
#   * it is one allowance per address across ALL rate-limited routes, not per
#     route.
# So this slows guessing from one address. The control that survives two
# workers and many addresses is the account lockout in authenticate_user.
@rate_limit(max_requests=20, window_seconds=60)
def _login_post(next_url, state):
    """The POST half of /login."""
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    next_url = request.form.get('next', '') or next_url
    state = request.form.get('state', '') or state

    db = get_db()
    user = authenticate_user(email, password, db)
    if user is None:
        audit('login_fail', detail={'reason': 'invalid_credentials', 'email': email},
              ip=request.remote_addr)
        flash('Invalid email or password.', 'error')
        return render_template('login.html', next_url=next_url, state=state)

    if user.user_type == 'patient':
        # #1040: the password is only the first factor for a patient. No
        # token is issued here when a second factor is enrolled; see
        # routes/second_factor_ui.py for the rule.
        from src.routes.second_factor_ui import begin_patient_login
        return begin_patient_login(user, next_url, state, email=email)

    from src.routes.second_factor_ui import begin_patient_login, professional_needs_step
    if professional_needs_step(user):
        # #1055: a professional who has ENROLLED a factor (or whose factor an
        # SU reset) gets no token for the password alone. One without a factor
        # carries on below exactly as before: enrolment is never forced.
        return begin_patient_login(user, next_url, state, email=email)

    secret = current_app.config.get('SECRET_KEY', '')
    expiry_hours = current_app.config.get('SESSION_EXPIRY_HOURS', 24)
    token = issue_token(user.guid, secret, expiry_hours=expiry_hours)
    session['token'] = token

    audit('login_success', user_guid=user.guid, detail={'email': email},
          ip=request.remote_addr)

    # SSO handshake redirect
    if next_url:
        allowed_urls = current_app.config.get('ALLOWED_CALLBACK_URLS', [])
        allowed_origins = current_app.config.get('ALLOWED_ORIGINS', [])
        from urllib.parse import urlparse, urlencode
        parsed = urlparse(next_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if next_url in allowed_urls or origin in allowed_origins:
            params = {'token': token}
            if state:
                params['state'] = state
            return redirect(f"{next_url}?{urlencode(params)}")
        else:
            flash('Callback URL not in allowlist.', 'warning')

    return redirect(url_for('frontend.dashboard'))


def _flush_user_sessions(db, user_guid):
    """Invalidate every outstanding token for this user (#862).

    `validate_token` rejects any token whose `iat` precedes
    `User.token_revocation_epoch`, so this reaches tokens sso never recorded —
    including the one the SSO handshake mints for a service and forgets.

    Returns True when an epoch was set, so a caller can assert it happened.
    """
    if not user_guid:
        return False
    from datetime import datetime, timezone
    from src.models.user import User
    u = db.query(User).filter_by(guid=user_guid).first()
    if u is None:
        return False
    # TRUNCATED TO THE SECOND, deliberately. pyjwt stores `iat` in whole
    # seconds, so an epoch carrying microseconds sits AFTER a token issued in
    # the same second — and a user who logs out and straight back in would have
    # the fresh token rejected. `test_relogin_issues_fresh_session_id` caught
    # exactly that.
    #
    # Flooring trades that away for a sub-second hole: a token issued in the
    # same second as the logout survives. Reaching it would mean opening a
    # service and logging out inside one second, whereas breaking re-login is
    # ordinary use. The session token is revoked by `jti` regardless.
    u.token_revocation_epoch = datetime.now(timezone.utc).replace(microsecond=0)
    return True


@frontend_bp.route('/logout', methods=['POST'])
def logout_page():
    """Logout — flush EVERY session for this user, not just this token.

    #862: revoking `session['token']` alone did not log the user out of any
    service. The handshake above mints a SEPARATE token for the service and
    does not store it, so after opening one service there are two live tokens
    with different `jti`s and logout revoked one of them. The service went on
    working for up to SESSION_EXPIRY_HOURS (24), on whatever machine it was
    left open.

    Bumping `token_revocation_epoch` is the fix, and the machinery already
    existed: `validate_token` has checked it on every path since #44's bulk
    session flush, so one line here closes it for all 16 services at once
    without touching the handshake, the services, or the token format.

    The per-jti revoke is KEPT as well. It costs nothing and it is the right
    record of "this specific token was deliberately ended".

    One truncation detail, deliberately left: pyjwt stores `iat` in whole
    seconds, so a token issued later in the SAME second as the logout is also
    flushed. That errs towards logging out, which is the correct direction for
    a logout, and one retry fixes it.
    """
    token = session.get('token')
    if token:
        secret = current_app.config.get('SECRET_KEY', '')
        db = get_db()
        try:
            payload = validate_token(token, secret, db)
            from datetime import datetime, timezone
            exp = payload.get('exp')
            expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else None
            if payload.get('jti') and expires_at:
                revoke_token(payload['jti'], expires_at, db)
            _flush_user_sessions(db, payload.get('sub'))
            db.commit()
            audit('logout', user_guid=payload.get('sub'), ip=request.remote_addr)
        except (TokenExpiredError, TokenInvalidError, TokenRevokedError):
            pass
    session.pop('token', None)
    flash('Logged out successfully.', 'success')
    return redirect(url_for('frontend.login_page'))


# ---------------------------------------------------------------------------
# 9.c — Dashboard
# ---------------------------------------------------------------------------

@frontend_bp.route('/dashboard')
@_require_login
def dashboard():
    """Dashboard — shows user profile, groups, registry status."""
    user = _get_session_user()
    db = get_db()

    professional = None
    patient = None
    groups = []
    org_names = []

    if user.user_type == 'professional':
        from src.models.professional import Professional
        professional = db.query(Professional).filter_by(user_id=user.id).first()

        from src.models.membership import Membership
        from src.models.group import Group
        memberships = db.query(Membership).filter_by(user_guid=user.guid).all()
        for m in memberships:
            grp = db.query(Group).filter_by(guid=m.group_guid).first()
            if grp:
                groups.append({
                    'group_name': grp.name,
                    'category': grp.category,
                    'status': m.status,
                    'is_admin': m.is_admin,
                })

        from src.models.user_organisation import UserOrganisation
        from src.models.organisation import Organisation
        user_orgs = db.query(UserOrganisation).filter_by(user_guid=user.guid).all()
        for uo in user_orgs:
            org = db.query(Organisation).filter_by(guid=uo.organisation_guid).first()
            if org:
                org_names.append(org.name)

    elif user.user_type == 'patient':
        from src.models.patient import Patient
        patient = db.query(Patient).filter_by(user_id=user.id).first()

    # #1040: patient-app state (patient) and the linking forms (care).
    from src.services import patient_link as _pl
    from src.services import second_factor as _sf
    patient_app = None
    link_units = []
    # #1055: every account sees its own factor state; the link is the
    # "Säkerhet / andra faktor" page.
    second_factor_enrolled = _sf.is_enrolled(db, user.guid)
    if user.user_type == 'patient':
        patient_app = {
            'linked': _pl.current_link(db, user.guid) is not None,
            'second_factor_enrolled': _sf.is_enrolled(db, user.guid),
            'url': current_app.config.get('PATIENTAPP_URL') or '',
        }
    else:
        from src.services.care_hierarchy import enrollable_care_units
        allowed = None if user.is_su_admin else _pl.actor_units(db, user)
        link_units = [{'guid': o.guid, 'name': o.name}
                      for o in enrollable_care_units(db)
                      if allowed is None or o.guid in allowed]

    return render_template('dashboard.html',
                           professional=professional, patient=patient,
                           groups=groups, org_names=org_names,
                           patient_app=patient_app, link_units=link_units,
                           second_factor_enrolled=second_factor_enrolled)


# ---------------------------------------------------------------------------
# 9.d — SU Admin page
# ---------------------------------------------------------------------------

@frontend_bp.route('/admin')
@_require_su_login
def admin_page():
    """SU admin panel — users, orgs, requests, groups, oath overview."""
    db = get_db()

    from src.models.user import User
    from src.models.professional import Professional
    from src.models.patient import Patient
    from src.models.organisation import Organisation
    from src.models.access_request import AccessRequest
    from src.models.group_proposal import GroupProposal
    from src.models.leader_request import LeaderRequest
    from src.models.group import Group

    from src.models.user_organisation import UserOrganisation
    from src.models.membership import Membership
    # Ticket #46: direct phase grants. Wrapped in try/except because legacy
    # envs may not have the user_phases table yet — admin page must still
    # render; phases just show as empty.
    try:
        from src.models.user_phase import UserPhase, PHASE_NAMES
        _user_phase_available = True
    except Exception:
        UserPhase = None
        PHASE_NAMES = ('planning', 'request', 'provider', 'analysis')
        _user_phase_available = False

    # Users
    all_users = db.query(User).all()
    users = []
    for u in all_users:
        entry = {
            'user_guid': u.guid, 'email': u.email, 'user_type': u.user_type,
            'is_su_admin': u.is_su_admin,
            'created_at': u.created_at.isoformat() if u.created_at else '',
            'first_name': '', 'last_name': '', 'professional_role': '',
            'personnummer': '', 'organization_ids': [],
            'hsa_id': None, 'legitimation': None,          # #1054
            'legitimation_verified': False,
            'employments': [],         # list[{employment_guid, caregiver_guid}]
            'affiliations': [],        # list[{care_unit_guid, role, status}]
            'direct_phases': [],       # list[str]
            'group_phases': [],        # list[{'phase': str, 'group_name': str}]
        }
        if u.user_type == 'professional':
            prof = db.query(Professional).filter_by(user_id=u.id).first()
            if prof:
                entry['first_name'] = prof.first_name or ''
                entry['last_name'] = prof.last_name or ''
                entry['professional_role'] = prof.professional_role or ''
                # #1054: HSA-id and legitimation
                from src.services.professional_qualification import for_blob as _qual
                entry.update(_qual(db, prof, current_app.config))
            # Load org assignments
            user_orgs = db.query(UserOrganisation).filter_by(user_guid=u.guid).all()
            entry['organization_ids'] = [uo.organisation_guid for uo in user_orgs]
            # The main rule (2026-11-13): EMPLOYED by vårdgivare, AFFILIATED to
            # vårdenheter. Only affiliations grant patient access; the
            # memberships above are legacy and shown as such.
            from src.models.employment import Employment
            from src.models.affiliation import Affiliation
            from src.models.role import Role
            entry['employments'] = [
                {'employment_guid': e.guid, 'caregiver_guid': e.caregiver_guid}
                for e in db.query(Employment).filter_by(person_guid=u.guid).all()]
            for a in db.query(Affiliation).filter_by(person_guid=u.guid).all():
                role = db.query(Role).filter_by(guid=a.role_guid).first()
                entry['affiliations'].append({
                    'care_unit_guid': a.care_unit_guid, 'status': a.status,
                    'role': (role.display_name or role.code) if role else '?'})

            # Ticket #46: direct phase grants
            if _user_phase_available:
                try:
                    direct = db.query(UserPhase).filter_by(user_guid=u.guid).all()
                    entry['direct_phases'] = sorted({up.phase for up in direct})
                except Exception:
                    entry['direct_phases'] = []

            # Group-derived phases (legacy display-only after #57; `category`
            # is free-form after #60 so only legacy phase-shaped labels match).
            memberships = db.query(Membership).filter_by(
                user_guid=u.guid, status='approved').all()
            for m in memberships:
                grp = db.query(Group).filter_by(guid=m.group_guid).first()
                if grp and grp.category in PHASE_NAMES:
                    entry['group_phases'].append({
                        'phase': grp.category,
                        'group_name': grp.name,
                    })
        elif u.user_type == 'patient':
            pat = db.query(Patient).filter_by(user_id=u.id).first()
            if pat:
                entry['personnummer'] = pat.personnummer or ''
        users.append(entry)

    # Organisations — with dependent counts for the ticket #45 Delete modal,
    # plus S8 (#410) care-hierarchy fields: kind (vårdgivare / vårdenhet /
    # external) and the parent caregiver's name, so the panel can surface and
    # edit the hierarchy the affiliation model depends on.
    orgs = db.query(Organisation).all()
    _org_name = {o.guid: o.name for o in orgs}
    organisations = []
    for o in orgs:
        if o.is_external:
            kind = 'external'
        elif o.parent_caregiver_guid:
            kind = 'care_unit'
        else:
            kind = 'care_organisation'
        organisations.append({
            'organisation_guid': o.guid,
            'name': o.name,
            'is_external': o.is_external,
            'kind': kind,
            'parent_caregiver_guid': o.parent_caregiver_guid,
            'parent_caregiver_name': _org_name.get(o.parent_caregiver_guid),
            'patient_count': db.query(Patient).filter_by(organisation_guid=o.guid).count(),
            'user_assignment_count': db.query(UserOrganisation).filter_by(
                organisation_guid=o.guid).count(),
            'access_request_count': db.query(AccessRequest).filter_by(
                organisation_guid=o.guid).count(),
        })

    # Access requests
    ar_list = db.query(AccessRequest).filter(
        AccessRequest.status.in_(['pending', 'endorsed'])
    ).all()
    access_requests = [{
        'access_request_guid': ar.guid, 'email': ar.email,
        'first_name': ar.first_name, 'last_name': ar.last_name,
        'professional_role': ar.professional_role, 'status': ar.status,
        # #57: surface for SU review — advisory only, not auto-granted.
        'requested_phases': list(ar.requested_phases or []),
    } for ar in ar_list]

    # Group proposals
    gp_list = db.query(GroupProposal).filter_by(status='pending').all()
    group_proposals = [{
        'proposal_guid': p.guid, 'proposed_name': p.proposed_name,
        'category': p.category,
    } for p in gp_list]

    # Leader requests
    lr_list = db.query(LeaderRequest).filter_by(status='pending').all()
    leader_requests = [{
        'leader_request_guid': lr.guid,
        'user_guid': lr.user_guid, 'group_guid': lr.group_guid,
    } for lr in lr_list]

    # #784 C1: the Organisations panel was a flat list whose hierarchy survived
    # only as a "↳ parent" annotation in a shared "Kind / Parent" column, which
    # is what made it hard to read. Group it here instead: each vårdgivare
    # (care organisation) carries its own vårdenheter (care units), and
    # externals -- which are deliberately NOT part of the care hierarchy --
    # stand apart.
    #
    # The distinction matters beyond layout: a vårdenhet is the spärrgräns, the
    # boundary a patient's block applies across, so "which unit" is a legal
    # question and not an organisational nicety.
    _by_guid = {o['organisation_guid']: o for o in organisations}
    _units_of = {}
    for o in organisations:
        if o['kind'] == 'care_unit':
            _units_of.setdefault(o['parent_caregiver_guid'], []).append(o)
    org_tree = {
        'caregivers': [
            {**o, 'units': sorted(_units_of.get(o['organisation_guid'], []),
                                  key=lambda u: (u['name'] or '').lower())}
            for o in sorted(organisations, key=lambda x: (x['name'] or '').lower())
            if o['kind'] == 'care_organisation'
        ],
        'external': [o for o in sorted(organisations,
                                       key=lambda x: (x['name'] or '').lower())
                     if o['kind'] == 'external'],
        # A unit whose parent guid resolves to nothing would otherwise vanish
        # from a grouped view entirely. Surface it rather than hide it.
        'orphaned_units': [o for o in organisations
                           if o['kind'] == 'care_unit'
                           and o['parent_caregiver_guid'] not in _by_guid],
    }

    # Groups
    all_groups = db.query(Group).all()
    groups_list = [{'guid': g.guid, 'name': g.name, 'category': g.category} for g in all_groups]

    # #784 D2: the Service Registry card that consumed oath_overview.csv was
    # removed from su_admin.html, together with the health-dot CSS and the
    # poller that hit /api/service-health on load and every 30 minutes. The CSV
    # read is removed here for the same reason.

    # 2026-11-19: research projects for the read-grant purpose picker. Rendered
    # into the page (it is session-signed; the registry API wants a Bearer).
    from src.models.research_project import ResearchProject
    rg_research_projects = [{'guid': p.guid, 'name': p.name}
                            for p in db.query(ResearchProject).order_by(ResearchProject.name)]

    from src.services.professional_qualification import LEGITIMATIONSYRKEN
    return render_template('su_admin.html',
                           legitimationsyrken=LEGITIMATIONSYRKEN,
                           rg_research_projects=rg_research_projects,
                           users=users, organisations=organisations,
                           access_requests=access_requests,
                           group_proposals=group_proposals,
                           leader_requests=leader_requests,
                           groups=groups_list,
                           # #784 B5: guid -> name, so the Person Registry can
                           # show the organisation by name. The template used
                           # to resolve this with `{% set %}` inside a nested
                           # `{% for %}`; Jinja2 scopes such an assignment to
                           # the loop iteration, so the variable was ALWAYS
                           # empty on the way out and the cell always fell back
                           # to the truncated guid. Verified against jinja2
                           # 3.1.6 before changing it. A dict also replaces an
                           # O(users x orgs) scan with a lookup.
                           org_names=_org_name,
                           org_tree=org_tree,
                           user_csv_columns=USER_CSV_COLUMNS,
                           import_default_password=IMPORT_DEFAULT_PASSWORD,
                           phase_names=list(PHASE_NAMES))


# --- SU Admin form actions ---

@frontend_bp.route('/admin/promote-su', methods=['POST'])
@_require_su_login
def admin_promote_su():
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    password = request.form.get('password', '')

    if not verify_password(password, user.password_hash):
        flash('Password confirmation failed.', 'error')
        return redirect(url_for('frontend.admin_page'))

    from src.models.user import User
    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
    elif target.user_type != 'professional':
        flash('Only professionals can be promoted to SU.', 'error')
    elif target.is_su_admin:
        flash('User is already SU admin.', 'warning')
    else:
        target.is_su_admin = True
        audit('promote_su', user_guid=user.guid,
              detail={'target_guid': target_guid}, ip=request.remote_addr)
        flash(f'{target.email} promoted to SU admin.', 'success')

    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/delete-user', methods=['POST'])
@_require_su_login
def admin_delete_user():
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()

    from src.models.user import User
    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
    elif target.guid == user.guid:
        flash('Cannot delete yourself.', 'error')
    else:
        from src.models.membership import Membership
        from src.models.group_proposal import GroupProposal
        from src.models.leader_request import LeaderRequest
        from src.models.access_request import AccessRequest

        db.query(Membership).filter_by(decided_by_guid=target_guid).update(
            {'decided_by_guid': None}, synchronize_session='fetch')
        db.query(GroupProposal).filter_by(decided_by_guid=target_guid).update(
            {'decided_by_guid': None}, synchronize_session='fetch')
        db.query(LeaderRequest).filter_by(decided_by_guid=target_guid).update(
            {'decided_by_guid': None}, synchronize_session='fetch')
        db.query(AccessRequest).filter_by(decided_by_guid=target_guid).update(
            {'decided_by_guid': None}, synchronize_session='fetch')
        db.query(Membership).filter_by(user_guid=target_guid).delete(synchronize_session='fetch')
        db.delete(target)

        audit('delete_user', user_guid=user.guid,
              detail={'deleted_guid': target_guid, 'email': target.email},
              ip=request.remote_addr)
        flash(f'User {target.email} deleted.', 'success')

    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/reset-password', methods=['POST'])
@_require_su_login
def admin_reset_password():
    """SU-triggered password reset. Generates temp password, flashes it once.

    Ticket #43: temp password is shown in a success flash so the SU can copy
    it and hand it to the user out-of-band. force_change_on_next_login is set
    so the user must change it on next login.
    """
    from datetime import datetime, timezone
    from src.routes.admin import _generate_temp_password

    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()

    from src.models.user import User
    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    temp_password = _generate_temp_password()
    target.password_hash = hash_password(temp_password)
    target.force_change_on_next_login = True
    target.password_changed_at = datetime.now(timezone.utc)

    audit('reset_password', user_guid=user.guid,
          detail={'target_guid': target_guid, 'email': target.email,
                  'generated': True},
          ip=request.remote_addr)

    # Plaintext password shown once in a flash — not persisted. The SU must
    # copy it now; refreshing the page will lose it.
    flash(f'Temp password for {target.email}: {temp_password} '
          f'(copy now — not stored; user must change on next login)', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/second-factor-reset', methods=['POST'])
@_require_su_login
def admin_second_factor_reset():
    """#1045: the SU page for a lost second factor (a patient's, and since
    #1055 a professional's). Same service
    call as POST /api/admin/users/<guid>/second-factor/reset. The one-time
    re-enrolment code is RENDERED on the response page (no-store), never put
    in a flash (the flash travels in the session cookie) and never audited."""
    from src.services import second_factor as sf
    from src.services.patient_link import _iso
    user = _get_session_user()
    db = get_db()
    from src.models.user import User
    target = db.query(User).filter_by(
        guid=request.form.get('user_guid', '').strip()).first()
    if target is None or target.user_type not in ('patient', 'professional'):
        flash('Account not found.', 'error')
        return redirect(url_for('frontend.admin_page'))
    removed, code, row = sf.su_reset(db, target, user.guid,
                                     current_app.config.get('SECRET_KEY', ''))
    audit('second_factor_reset', user_guid=user.guid,
          detail={'target_guid': target.guid, 'removed': removed,
                  'reenrolment_guid': row.guid,
                  'reenrolment_expires_at': _iso(row.expires_at)},
          ip=request.remote_addr)
    resp = current_app.make_response(render_template(
        'su_second_factor_reset.html', code=code, email=target.email,
        removed=removed, expires_at=sf._aware(row.expires_at),
        shown_once=sf.reenrol_shown_once_text(target),
        is_patient=(target.user_type == 'patient')))
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@frontend_bp.route('/admin/delete-organisation', methods=['POST'])
@_require_su_login
def admin_delete_org():
    """Ticket #45: SU deletes an organisation.

    Hard-blocks on patient references (medical-data integrity). UI sends
    the expected dependent counts in hidden inputs so the confirm already
    listed them — we re-check on the server anyway (never trust the form).
    """
    user = _get_session_user()
    db = get_db()
    org_guid = request.form.get('organisation_guid', '').strip()

    from src.models.organisation import Organisation
    from src.models.patient import Patient
    from src.models.user_organisation import UserOrganisation
    from src.models.access_request import AccessRequest

    org = db.query(Organisation).filter_by(guid=org_guid).first()
    if org is None:
        flash('Organisation not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    patient_count = db.query(Patient).filter_by(organisation_guid=org_guid).count()
    if patient_count > 0:
        flash(f'Cannot delete "{org.name}" — {patient_count} patient(s) still '
              f'reference this organisation. Reassign or remove them first.',
              'error')
        return redirect(url_for('frontend.admin_page'))

    org_name = org.name
    uo_deleted = db.query(UserOrganisation).filter_by(
        organisation_guid=org_guid).delete(synchronize_session='fetch')
    ar_deleted = db.query(AccessRequest).filter_by(
        organisation_guid=org_guid).delete(synchronize_session='fetch')
    db.delete(org)

    audit('delete_organisation', user_guid=user.guid,
          detail={'org_guid': org_guid, 'name': org_name,
                  'user_assignments_removed': uo_deleted,
                  'access_requests_removed': ar_deleted},
          ip=request.remote_addr)

    flash(f'Organisation "{org_name}" deleted '
          f'({uo_deleted} user assignment(s), {ar_deleted} access request(s) removed).',
          'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/grant-phase', methods=['POST'])
@_require_su_login
def admin_grant_phase():
    """Ticket #46: SU grants a direct phase to a user (independent of groups)."""
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    phase = request.form.get('phase', '').strip()

    from src.models.user import User
    from src.models.user_phase import UserPhase, PHASE_NAMES

    if phase not in PHASE_NAMES:
        flash(f'Phase must be one of {", ".join(PHASE_NAMES)}.', 'error')
        return redirect(url_for('frontend.admin_page'))

    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    existing = db.query(UserPhase).filter_by(
        user_guid=target_guid, phase=phase).first()
    if existing:
        flash(f'{target.email} already has direct phase "{phase}".', 'warning')
        return redirect(url_for('frontend.admin_page'))

    up = UserPhase(user_guid=target_guid, phase=phase,
                   granted_by_guid=user.guid)
    db.add(up)

    audit('grant_user_phase', user_guid=user.guid,
          detail={'target_guid': target_guid, 'phase': phase},
          ip=request.remote_addr)

    flash(f'Granted direct phase "{phase}" to {target.email}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/set-professional-role', methods=['POST'])
@_require_su_login
def admin_set_professional_role():
    """2026-11-19: SU sets a professional's own role label (doctor / nurse /
    other). It is a label; patient access comes from affiliations."""
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    new_role = request.form.get('professional_role', '').strip()
    from src.models.user import User
    from src.models.professional import Professional
    if new_role not in ('doctor', 'nurse', 'other'):
        flash('Professional role must be doctor, nurse or other.', 'error')
        return redirect(url_for('frontend.admin_page'))
    target = db.query(User).filter_by(guid=target_guid).first()
    prof = db.query(Professional).filter_by(user_id=target.id).first() if target else None
    if prof is None:
        flash('Professional not found.', 'error')
        return redirect(url_for('frontend.admin_page'))
    old = prof.professional_role
    prof.professional_role = new_role
    audit('set_professional_role', user_guid=user.guid,
          detail={'target_guid': target_guid, 'from': old, 'to': new_role},
          ip=request.remote_addr)
    flash(f'{target.email}: role {old or "—"} → {new_role}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/set-professional-qualification', methods=['POST'])
@_require_su_login
def admin_set_professional_qualification():
    """#1054: SU sets a professional's HSA-id and legitimation (record.pdhc).
    Both fields are always sent by the form; blank clears."""
    from src.services import professional_qualification as pq
    user = _get_session_user()
    target_guid = request.form.get('user_guid', '').strip()
    data = {'hsa_id': request.form.get('hsa_id', ''),
            'legitimation': request.form.get('legitimation', '')}
    try:
        out = pq.set_qualification(get_db(), user, target_guid, data,
                                   current_app.config, ip=request.remote_addr)
    except pq.QualificationRefused as e:
        flash(e.message, 'error')
        return redirect(url_for('frontend.admin_page'))
    flash(f"HSA-id {out['hsa_id'] or '—'}, legitimation "
          f"{pq.LEGITIMATIONSYRKEN.get(out['legitimation'], '—')} saved.", 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/revoke-phase', methods=['POST'])
@_require_su_login
def admin_revoke_phase():
    """Ticket #46: SU revokes a direct phase grant.

    Leaves implicit (group-derived) access intact. A warning flash surfaces
    when the user still has the phase via a group membership, so the SU
    understands the revoke didn't actually cut access.
    """
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    phase = request.form.get('phase', '').strip()

    from src.models.user import User
    from src.models.user_phase import UserPhase, PHASE_NAMES
    from src.models.membership import Membership
    from src.models.group import Group

    if phase not in PHASE_NAMES:
        flash(f'Phase must be one of {", ".join(PHASE_NAMES)}.', 'error')
        return redirect(url_for('frontend.admin_page'))

    target = db.query(User).filter_by(guid=target_guid).first()
    up = db.query(UserPhase).filter_by(
        user_guid=target_guid, phase=phase).first()
    if up is None:
        flash(f'No direct grant of phase "{phase}" to remove.', 'error')
        return redirect(url_for('frontend.admin_page'))

    db.delete(up)

    # Diagnostic-only after #57: group membership no longer grants phases,
    # but if the user is in a group whose (free-form) category happens to
    # match the phase name, surface that in the audit log and the UI.
    still_implicit = False
    for m in db.query(Membership).filter_by(
            user_guid=target_guid, status='approved').all():
        grp = db.query(Group).filter_by(guid=m.group_guid).first()
        if grp and grp.category == phase:
            still_implicit = True
            break

    audit('revoke_user_phase', user_guid=user.guid,
          detail={'target_guid': target_guid, 'phase': phase,
                  'still_implicit_via_group': still_implicit},
          ip=request.remote_addr)

    if still_implicit:
        flash(f'Direct "{phase}" revoked from {target.email if target else target_guid}, '
              f'but they still have it via a group membership.',
              'warning')
    else:
        flash(f'Revoked phase "{phase}" from {target.email if target else target_guid}.',
              'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/flush-sessions', methods=['POST'])
@_require_su_login
def admin_flush_sessions():
    """Ticket #44: bulk session flush by bumping token_revocation_epoch.

    Immediately invalidates every outstanding JWT for the target user — next
    request from any existing session will be rejected and they'll have to
    log in again. SU cannot flush themselves (avoids locking ourselves out
    mid-session).
    """
    from datetime import datetime, timezone

    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()

    from src.models.user import User
    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
        return redirect(url_for('frontend.admin_page'))
    if target.guid == user.guid:
        flash('Refusing to flush your own sessions (that would log you out).', 'error')
        return redirect(url_for('frontend.admin_page'))

    new_epoch = datetime.now(timezone.utc)
    target.token_revocation_epoch = new_epoch

    audit('flush_sessions', user_guid=user.guid,
          detail={'target_guid': target_guid, 'email': target.email,
                  'epoch': new_epoch.isoformat()},
          ip=request.remote_addr)

    flash(f'All sessions flushed for {target.email}. '
          f'They will need to log in again.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/create-organisation', methods=['POST'])
@_require_su_login
def admin_create_org():
    user = _get_session_user()
    db = get_db()
    name = request.form.get('name', '').strip()

    if not name:
        flash('Organisation name required.', 'error')
        return redirect(url_for('frontend.admin_page'))

    from src.models.organisation import Organisation
    if db.query(Organisation).filter_by(name=name).first():
        flash('Organisation name already exists.', 'error')
        return redirect(url_for('frontend.admin_page'))

    # S8 (#410): an optional parent caregiver makes this a vårdenhet (CareUnit)
    # under that vårdgivare. Validate the 2-level hierarchy before committing.
    parent_guid = (request.form.get('parent_caregiver_guid') or '').strip() or None

    org = Organisation(name=name)
    if parent_guid:
        org.parent_caregiver_guid = parent_guid
    db.add(org)
    db.flush()

    from src.services.care_hierarchy import validate_care_hierarchy, HierarchyError
    try:
        validate_care_hierarchy(db, org)
    except HierarchyError as e:
        db.rollback()
        flash(f'Invalid care hierarchy: {e}', 'error')
        return redirect(url_for('frontend.admin_page'))

    audit('create_organisation', user_guid=user.guid,
          detail={'org_guid': org.guid, 'name': name,
                  'parent_caregiver_guid': parent_guid}, ip=request.remote_addr)
    flash(f'Organisation "{name}" created.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/set-org-parent', methods=['POST'])
@_require_su_login
def admin_set_org_parent():
    """S8 (#410): re-parent an internal org — set/clear its vårdgivare. A blank
    parent promotes the org to a top-level vårdgivare; a set parent makes it a
    vårdenhet. The 2-level hierarchy is validated server-side."""
    user = _get_session_user()
    db = get_db()
    org_guid = request.form.get('organisation_guid', '').strip()
    parent_guid = (request.form.get('parent_caregiver_guid') or '').strip() or None

    from src.models.organisation import Organisation
    org = db.query(Organisation).filter_by(guid=org_guid).first()
    if org is None:
        flash('Organisation not found.', 'error')
        return redirect(url_for('frontend.admin_page'))
    if org.is_external:
        flash('External partners are not part of the care hierarchy.', 'error')
        return redirect(url_for('frontend.admin_page'))

    org.parent_caregiver_guid = parent_guid
    db.flush()

    from src.services.care_hierarchy import validate_care_hierarchy, HierarchyError
    try:
        validate_care_hierarchy(db, org)
    except HierarchyError as e:
        db.rollback()
        flash(f'Invalid care hierarchy: {e}', 'error')
        return redirect(url_for('frontend.admin_page'))

    audit('update_organisation', user_guid=user.guid,
          detail={'org_guid': org_guid, 'parent_caregiver_guid': parent_guid},
          ip=request.remote_addr)
    flash(f'Updated hierarchy for "{org.name}".', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/assign-employment', methods=['POST'])
@_require_su_login
def admin_assign_employment():
    """Employ a professional by a vårdgivare. Same rule as the JSON API
    (employment_service.add_employment)."""
    from src.services.employment_service import add_employment, EmploymentRefused
    user = _get_session_user()
    db = get_db()
    user_guid = request.form.get('user_guid', '').strip()
    caregiver_guid = request.form.get('caregiver_guid', '').strip()
    try:
        emp, org = add_employment(db, user_guid, caregiver_guid, user.guid)
    except EmploymentRefused as e:
        flash(e.message, 'error')
        return redirect(url_for('frontend.admin_page'))
    audit('employment_create', user_guid=user.guid,
          detail={'person_guid': user_guid, 'employment_guid': emp.guid,
                  'caregiver_guid': caregiver_guid}, ip=request.remote_addr)
    flash(f'Employed by {org.name}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/remove-employment', methods=['POST'])
@_require_su_login
def admin_remove_employment():
    """Refused while an active affiliation under that vårdgivare remains."""
    from src.services.employment_service import remove_employment, EmploymentRefused
    user = _get_session_user()
    db = get_db()
    user_guid = request.form.get('user_guid', '').strip()
    employment_guid = request.form.get('employment_guid', '').strip()
    try:
        caregiver_guid = remove_employment(db, user_guid, employment_guid)
    except EmploymentRefused as e:
        n = len(e.extra.get('affiliation_guids') or [])
        flash(e.message + (f' ({n} affiliation(s))' if n else ''), 'error')
        return redirect(url_for('frontend.admin_page'))
    audit('employment_delete', user_guid=user.guid,
          detail={'person_guid': user_guid, 'employment_guid': employment_guid,
                  'caregiver_guid': caregiver_guid}, ip=request.remote_addr)
    flash('Employment removed.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/remove-org', methods=['POST'])
@_require_su_login
def admin_remove_org():
    user = _get_session_user()
    db = get_db()
    user_guid = request.form.get('user_guid', '').strip()
    org_guid = request.form.get('organisation_guid', '').strip()

    if not user_guid or not org_guid:
        flash('User and organisation required.', 'error')
        return redirect(url_for('frontend.admin_page'))

    from src.models.user_organisation import UserOrganisation

    uo = db.query(UserOrganisation).filter_by(
        user_guid=user_guid, organisation_guid=org_guid
    ).first()
    if not uo:
        flash('Assignment not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    db.delete(uo)
    audit('remove_user_organisation', user_guid=user.guid,
          detail={'target_guid': user_guid, 'org_guid': org_guid},
          ip=request.remote_addr)
    flash('Organisation assignment removed.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/create-group', methods=['POST'])
@_require_su_login
def admin_create_group():
    user = _get_session_user()
    db = get_db()
    name = request.form.get('name', '').strip()
    # #60: category is a free-form varchar — accept legacy `group_type`
    # param name as a fallback so older clients/templates still work while
    # the form rollouts propagate.
    category = (request.form.get('category') or
                request.form.get('group_type') or '').strip()

    if not name or not category:
        flash('Group name and category required.', 'error')
        return redirect(url_for('frontend.admin_page'))

    from src.models.group import Group
    if db.query(Group).filter_by(name=name).first():
        flash('Group name already exists.', 'error')
        return redirect(url_for('frontend.admin_page'))

    grp = Group(name=name, category=category)
    db.add(grp)
    db.flush()
    audit('create_group', user_guid=user.guid,
          detail={'group_guid': grp.guid, 'name': name, 'category': category},
          ip=request.remote_addr)
    flash(f'Group "{name}" ({category}) created.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/decide-access-request', methods=['POST'])
@_require_su_login
def admin_decide_access_request():
    user = _get_session_user()
    db = get_db()
    ar_guid = request.form.get('access_request_guid', '').strip()
    decision = request.form.get('decision', '').strip().lower()

    if decision not in ('endorsed', 'approved', 'rejected'):
        flash('Invalid decision.', 'error')
        return redirect(url_for('frontend.admin_page'))

    from src.models.access_request import AccessRequest
    ar = db.query(AccessRequest).filter_by(guid=ar_guid).first()
    if ar is None:
        flash('Access request not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    ar.status = decision
    ar.decided_by_guid = user.guid

    employment_note = None
    created_guid = None
    if decision == 'approved':
        # #57: groups and phases are independent criteria. Approval
        # creates the user + professional + organisation link. The SU
        # grants phases and group memberships separately afterwards —
        # `ar.requested_phases` is now advisory metadata only.
        from src.models.user import User
        from src.models.professional import Professional
        from src.models.user_organisation import UserOrganisation

        # S9 (#411): PENDING with zero access, exactly as the API approval.
        # This path created the person ACTIVE until 2026-11-16 (operator:
        # both pending); activation is the SU's completeness-checked step.
        new_user = User(email=ar.email, password_hash=ar.password_hash,
                        user_type='professional', is_su_admin=False,
                        status='pending')
        db.add(new_user)
        db.flush()
        prof = Professional(user_id=new_user.id, professional_role=ar.professional_role,
                            first_name=ar.first_name, last_name=ar.last_name)
        db.add(prof)
        # #863 (decision A): an employment, not an inert legacy membership.
        db.flush()
        from src.services.employment_service import employ_for_access_request
        _emp, employment_note = employ_for_access_request(
            db, new_user.guid, ar.organisation_guid, user.guid)
        db.flush()
        created_guid = new_user.guid
        flash(f'{ar.email}: {employment_note}. Assign affiliation (unit + role) '
              f'and activate in S9.', 'info')

    audit('access_request_decide', user_guid=user.guid,
          detail={'access_request_guid': ar_guid, 'decision': decision,
                  'created_user_guid': created_guid,
                  'employment': employment_note,   # #863
                  # #57: surfaced for audit; SU must grant these explicitly.
                  'requested_phases_pending_su_grant':
                      list(ar.requested_phases or [])},
          ip=request.remote_addr)
    if decision == 'approved' and (ar.requested_phases or []):
        phases = ', '.join(ar.requested_phases)
        flash(
            f'Access request approved. User requested phases [{phases}] — '
            'grant explicitly via the Users table when ready.',
            'success',
        )
    else:
        flash(f'Access request {decision}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/decide-group-proposal', methods=['POST'])
@_require_su_login
def admin_decide_group_proposal():
    user = _get_session_user()
    db = get_db()
    proposal_guid = request.form.get('proposal_guid', '').strip()
    decision = request.form.get('decision', '').strip().lower()

    from src.models.group_proposal import GroupProposal
    proposal = db.query(GroupProposal).filter_by(guid=proposal_guid).first()
    if proposal is None:
        flash('Proposal not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    proposal.status = decision
    proposal.decided_by_guid = user.guid
    if decision == 'approved':
        from src.models.group import Group
        grp = Group(name=proposal.proposed_name, category=proposal.category)
        db.add(grp)
        db.flush()

    audit('group_proposal_decide', user_guid=user.guid,
          detail={'proposal_guid': proposal_guid, 'decision': decision},
          ip=request.remote_addr)
    flash(f'Group proposal {decision}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/decide-leader-request', methods=['POST'])
@_require_su_login
def admin_decide_leader_request():
    user = _get_session_user()
    db = get_db()
    lr_guid = request.form.get('leader_request_guid', '').strip()
    decision = request.form.get('decision', '').strip().lower()

    from src.models.leader_request import LeaderRequest
    lr = db.query(LeaderRequest).filter_by(guid=lr_guid).first()
    if lr is None:
        flash('Leader request not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    lr.status = decision
    lr.decided_by_guid = user.guid
    if decision == 'approved':
        from src.models.membership import Membership
        mem = db.query(Membership).filter_by(
            user_guid=lr.user_guid, group_guid=lr.group_guid
        ).first()
        if mem:
            mem.is_admin = True

    audit('leader_request_decide', user_guid=user.guid,
          detail={'leader_request_guid': lr_guid, 'decision': decision},
          ip=request.remote_addr)
    flash(f'Leader request {decision}.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/delete-group', methods=['POST'])
@_require_su_login
def admin_delete_group():
    user = _get_session_user()
    db = get_db()
    group_guid = request.form.get('group_guid', '').strip()

    from src.models.group import Group
    from src.models.membership import Membership
    from src.models.invite import Invite

    grp = db.query(Group).filter_by(guid=group_guid).first()
    if grp is None:
        flash('Group not found.', 'error')
        return redirect(url_for('frontend.admin_page'))

    db.query(Membership).filter_by(group_guid=group_guid).delete(synchronize_session='fetch')
    db.query(Invite).filter_by(group_guid=group_guid).delete(synchronize_session='fetch')
    db.delete(grp)

    audit('delete_group', user_guid=user.guid,
          detail={'group_guid': group_guid, 'group_name': grp.name},
          ip=request.remote_addr)
    flash(f'Group "{grp.name}" deleted.', 'success')
    return redirect(url_for('frontend.admin_page'))


@frontend_bp.route('/admin/export-users', methods=['GET'])
@_require_su_login
def admin_export_users():
    """GET /admin/export-users — CSV export of users, for a browser click.

    #784 B1. An API twin of this already existed at
    /api/admin/export-users, and the admin page linked straight to it with
    <a href=... target="_blank">. That route is @require_auth, and
    require_auth accepts ONLY an `Authorization: Bearer` header
    (middleware/auth_middleware.py::_get_current_user). A browser following a
    link sends the session cookie and no bearer token, so the new tab showed
    `401 authentication_required` -- which is what "Export CSV does not work"
    was.

    Import never had this problem because it already had a session twin here
    (admin_import_users below). Export simply never got one. Both halves of the
    feature now authenticate the same way, so neither can rot while the other
    works.

    The column order deliberately matches what admin_import_users accepts, so
    an export can be edited and fed straight back in. Two of the columns are
    informational on the way back: `user_guid` and `created_at` are IGNORED by
    the importer, which assigns a fresh guid.
    """
    db = get_db()
    from src.models.user import User
    from src.models.professional import Professional

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(EXPORT_COLUMNS)

    for u in db.query(User).order_by(User.email).all():
        first_name, last_name, role = '', '', ''
        if u.user_type == 'professional':
            prof = db.query(Professional).filter_by(user_id=u.id).first()
            if prof:
                first_name = prof.first_name or ''
                last_name = prof.last_name or ''
                role = prof.professional_role or ''
        writer.writerow([
            u.email, u.user_type, 'true' if u.is_su_admin else 'false',
            role, first_name, last_name,
            u.guid, u.created_at.isoformat() if u.created_at else '',
        ])

    audit('export_users', user_guid=_get_session_user().guid,
          detail={'rows': db.query(User).count()}, ip=request.remote_addr)
    return Response(
        out.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=pdhc_users.csv'},
    )


@frontend_bp.route('/admin/users-csv-template', methods=['GET'])
@_require_su_login
def admin_users_csv_template():
    """GET /admin/users-csv-template — an empty CSV with the right header row.

    #784 B3. "Import CSV must have a template" — this is that template, served
    from the same USER_CSV_COLUMNS contract the importer and the export use, so
    it cannot drift from what the importer actually reads. One example row is
    included and commented out is not an option in CSV, so the example uses an
    obviously-fake address that the importer would accept.
    """
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(EXPORT_COLUMNS)
    writer.writerow(['anna.exempel@example.org', 'professional', 'false',
                     'doctor', 'Anna', 'Exempel', '', ''])
    return Response(
        out.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition':
                 'attachment; filename=pdhc_users_template.csv'},
    )


@frontend_bp.route('/admin/import-users', methods=['POST'])
@_require_su_login
def admin_import_users():
    user = _get_session_user()
    db = get_db()

    if 'file' not in request.files:
        flash('CSV file required.', 'error')
        return redirect(url_for('frontend.admin_page'))

    file = request.files['file']
    content = file.read().decode('utf-8')
    reader = csv.DictReader(io.StringIO(content))

    from src.models.user import User
    from src.models.professional import Professional

    created = 0
    skipped = 0
    for row in reader:
        email = row.get('email', '').strip()
        if not email:
            continue
        if db.query(User).filter_by(email=email).first():
            skipped += 1
            continue
        user_type = row.get('user_type', 'professional')
        # #784 B3: every imported account shares IMPORT_DEFAULT_PASSWORD, which
        # is stated in the Show-template panel. It is only safe to say that
        # because the account is now forced to change it at first login --
        # before this, `force_change_on_next_login` was left False and an
        # imported cohort kept a known shared password indefinitely. The gate
        # that enforces it already existed (_force_password_change_gate);
        # import was simply not setting the flag that triggers it.
        new_user = User(email=email,
                        password_hash=hash_password(IMPORT_DEFAULT_PASSWORD),
                        user_type=user_type,
                        force_change_on_next_login=True,
                        is_su_admin=row.get('is_su_admin', '').lower() == 'true')
        db.add(new_user)
        db.flush()
        if user_type == 'professional':
            prof = Professional(user_id=new_user.id,
                                professional_role=row.get('professional_role', 'other'),
                                first_name=row.get('first_name', ''),
                                last_name=row.get('last_name', ''))
            db.add(prof)
        created += 1

    audit('import_users', user_guid=user.guid,
          detail={'created': created, 'skipped': skipped}, ip=request.remote_addr)
    flash(f'Imported {created} users, skipped {skipped} existing.', 'success')
    return redirect(url_for('frontend.admin_page'))


# ---------------------------------------------------------------------------
# 9.e — Group Admin page
# ---------------------------------------------------------------------------

@frontend_bp.route('/group-admin')
@_require_group_admin_login
def group_admin_page():
    """Group admin panel — pending requests, invite generation."""
    user = _get_session_user()
    db = get_db()

    from src.models.membership import Membership
    from src.models.group import Group
    from src.models.user import User

    # Get admin groups
    if user.is_su_admin:
        all_groups = db.query(Group).all()
        admin_group_guids = [g.guid for g in all_groups]
    else:
        admin_ms = db.query(Membership).filter_by(
            user_guid=user.guid, status='approved', is_admin=True
        ).all()
        admin_group_guids = [m.group_guid for m in admin_ms]

    # Pending memberships
    pending = []
    if admin_group_guids:
        pending_ms = db.query(Membership).filter(
            Membership.group_guid.in_(admin_group_guids),
            Membership.status == 'pending'
        ).all()
        for m in pending_ms:
            grp = db.query(Group).filter_by(guid=m.group_guid).first()
            req_user = db.query(User).filter_by(guid=m.user_guid).first()
            pending.append({
                'membership_guid': m.guid,
                'user_email': req_user.email if req_user else 'unknown',
                'group_name': grp.name if grp else 'unknown',
                'created_at': m.created_at.isoformat() if m.created_at else '',
            })

    # Admin groups for invite dropdown
    admin_groups = []
    for guid in admin_group_guids:
        grp = db.query(Group).filter_by(guid=guid).first()
        if grp:
            admin_groups.append({'group_guid': grp.guid, 'group_name': grp.name})

    # Ticket #47: per-group member rosters with orgs + phases so SU can edit
    # all three criteria from one place. Non-SU group admins see the same
    # roster but read-only (the template hides the edit controls).
    from src.models.user_organisation import UserOrganisation
    from src.models.organisation import Organisation
    try:
        from src.models.user_phase import UserPhase, PHASE_NAMES
        _up_ok = True
    except Exception:
        UserPhase = None
        PHASE_NAMES = ('planning', 'request', 'provider', 'analysis')
        _up_ok = False

    # Global org list for the "+ Org" dropdown.
    all_orgs = db.query(Organisation).all()
    all_organisations = [{'organisation_guid': o.guid, 'name': o.name}
                         for o in all_orgs]
    org_name_by_guid = {o.guid: o.name for o in all_orgs}

    member_groups = []
    for guid in admin_group_guids:
        grp = db.query(Group).filter_by(guid=guid).first()
        if not grp:
            continue
        approved_ms = db.query(Membership).filter_by(
            group_guid=guid, status='approved').all()
        members = []
        for m in approved_ms:
            mu = db.query(User).filter_by(guid=m.user_guid).first()
            if not mu:
                continue
            entry = {
                'user_guid': mu.guid,
                'email': mu.email,
                'is_group_admin': m.is_admin,
                'organization_ids': [],
                'org_labels': [],   # list[{guid,name}] for render
                'direct_phases': [],
                'group_phases': [],
            }
            user_orgs = db.query(UserOrganisation).filter_by(
                user_guid=mu.guid).all()
            entry['organization_ids'] = [uo.organisation_guid for uo in user_orgs]
            entry['org_labels'] = [
                {'guid': uo.organisation_guid,
                 'name': org_name_by_guid.get(uo.organisation_guid, uo.organisation_guid[:8])}
                for uo in user_orgs
            ]
            if _up_ok:
                try:
                    direct = db.query(UserPhase).filter_by(
                        user_guid=mu.guid).all()
                    entry['direct_phases'] = sorted({up.phase for up in direct})
                except Exception:
                    entry['direct_phases'] = []
            mem_other = db.query(Membership).filter_by(
                user_guid=mu.guid, status='approved').all()
            for mm in mem_other:
                og = db.query(Group).filter_by(guid=mm.group_guid).first()
                if og and og.category in PHASE_NAMES:
                    entry['group_phases'].append({
                        'phase': og.category,
                        'group_name': og.name,
                    })
            members.append(entry)
        member_groups.append({
            'group_guid': grp.guid,
            'group_name': grp.name,
            'category': grp.category,
            'members': members,
        })

    return render_template('group_admin.html', pending=pending,
                           admin_groups=admin_groups, invite_result=None,
                           member_groups=member_groups,
                           all_organisations=all_organisations,
                           phase_names=list(PHASE_NAMES))


@frontend_bp.route('/group-admin/decide', methods=['POST'])
@_require_group_admin_login
def group_admin_decide():
    user = _get_session_user()
    db = get_db()
    membership_guid = request.form.get('membership_guid', '').strip()
    decision = request.form.get('decision', '').strip().lower()

    from src.models.membership import Membership
    mem = db.query(Membership).filter_by(guid=membership_guid).first()
    if mem is None:
        flash('Membership not found.', 'error')
    elif mem.status != 'pending':
        flash(f'Already decided ({mem.status}).', 'warning')
    else:
        # Verify admin authority
        if not user.is_su_admin:
            admin_m = db.query(Membership).filter_by(
                user_guid=user.guid, group_guid=mem.group_guid,
                status='approved', is_admin=True
            ).first()
            if admin_m is None:
                flash('Not admin of this group.', 'error')
                return redirect(url_for('frontend.group_admin_page'))

        mem.status = decision
        mem.decided_by_guid = user.guid
        audit('membership_decide', user_guid=user.guid,
              detail={'membership_guid': membership_guid, 'decision': decision},
              ip=request.remote_addr)
        flash(f'Membership {decision}.', 'success')

    return redirect(url_for('frontend.group_admin_page'))


@frontend_bp.route('/group-admin/invite', methods=['POST'])
@_require_group_admin_login
def group_admin_invite():
    import uuid
    from datetime import datetime, timedelta, timezone

    user = _get_session_user()
    db = get_db()
    group_guid = request.form.get('group_guid', '').strip()
    hours_valid = int(request.form.get('hours_valid', 48))

    from src.models.group import Group
    from src.models.invite import Invite

    grp = db.query(Group).filter_by(guid=group_guid).first()
    if grp is None:
        flash('Group not found.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    invite_token = str(uuid.uuid4())
    invite = Invite(
        group_guid=group_guid, token=invite_token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=hours_valid),
        created_by_guid=user.guid,
    )
    db.add(invite)
    db.flush()

    audit('invite_created', user_guid=user.guid,
          detail={'group_guid': group_guid, 'hours_valid': hours_valid},
          ip=request.remote_addr)

    flash(f'Invite created for "{grp.name}". Token: {invite_token} (expires in {hours_valid}h)', 'success')
    return redirect(url_for('frontend.group_admin_page'))


# --- Ticket #47: org + phase editing from /group-admin (SU-only) -------------
# Mirrors the /admin/{assign,remove}-org + /admin/{grant,revoke}-phase logic
# but redirects back to /group-admin so SUs can manage all three access
# criteria (groups / orgs / phases) without leaving this page.

@frontend_bp.route('/group-admin/remove-org', methods=['POST'])
@_require_su_login
def group_admin_remove_org():
    user = _get_session_user()
    db = get_db()
    user_guid = request.form.get('user_guid', '').strip()
    org_guid = request.form.get('organisation_guid', '').strip()

    from src.models.user_organisation import UserOrganisation
    uo = db.query(UserOrganisation).filter_by(
        user_guid=user_guid, organisation_guid=org_guid).first()
    if not uo:
        flash('Assignment not found.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    db.delete(uo)
    audit('remove_user_organisation', user_guid=user.guid,
          detail={'target_guid': user_guid, 'org_guid': org_guid,
                  'from': 'group-admin'},
          ip=request.remote_addr)
    flash('Organisation assignment removed.', 'success')
    return redirect(url_for('frontend.group_admin_page'))


@frontend_bp.route('/group-admin/grant-phase', methods=['POST'])
@_require_su_login
def group_admin_grant_phase():
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    phase = request.form.get('phase', '').strip()

    from src.models.user import User
    from src.models.user_phase import UserPhase, PHASE_NAMES

    if phase not in PHASE_NAMES:
        flash(f'Phase must be one of {", ".join(PHASE_NAMES)}.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    target = db.query(User).filter_by(guid=target_guid).first()
    if target is None:
        flash('User not found.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    if db.query(UserPhase).filter_by(user_guid=target_guid, phase=phase).first():
        flash(f'{target.email} already has direct phase "{phase}".', 'warning')
        return redirect(url_for('frontend.group_admin_page'))

    db.add(UserPhase(user_guid=target_guid, phase=phase,
                     granted_by_guid=user.guid))
    audit('grant_user_phase', user_guid=user.guid,
          detail={'target_guid': target_guid, 'phase': phase,
                  'from': 'group-admin'},
          ip=request.remote_addr)
    flash(f'Granted direct phase "{phase}" to {target.email}.', 'success')
    return redirect(url_for('frontend.group_admin_page'))


@frontend_bp.route('/group-admin/revoke-phase', methods=['POST'])
@_require_su_login
def group_admin_revoke_phase():
    user = _get_session_user()
    db = get_db()
    target_guid = request.form.get('user_guid', '').strip()
    phase = request.form.get('phase', '').strip()

    from src.models.user import User
    from src.models.user_phase import UserPhase, PHASE_NAMES
    from src.models.membership import Membership
    from src.models.group import Group

    if phase not in PHASE_NAMES:
        flash(f'Phase must be one of {", ".join(PHASE_NAMES)}.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    target = db.query(User).filter_by(guid=target_guid).first()
    up = db.query(UserPhase).filter_by(
        user_guid=target_guid, phase=phase).first()
    if up is None:
        flash(f'No direct grant of phase "{phase}" to remove.', 'error')
        return redirect(url_for('frontend.group_admin_page'))

    db.delete(up)

    still_implicit = False
    for m in db.query(Membership).filter_by(
            user_guid=target_guid, status='approved').all():
        grp = db.query(Group).filter_by(guid=m.group_guid).first()
        if grp and grp.category == phase:
            still_implicit = True
            break

    audit('revoke_user_phase', user_guid=user.guid,
          detail={'target_guid': target_guid, 'phase': phase,
                  'still_implicit_via_group': still_implicit,
                  'from': 'group-admin'},
          ip=request.remote_addr)

    if still_implicit:
        flash(f'Direct "{phase}" revoked from {target.email if target else target_guid}, '
              f'but they still have it via a group membership.', 'warning')
    else:
        flash(f'Revoked phase "{phase}" from '
              f'{target.email if target else target_guid}.', 'success')
    return redirect(url_for('frontend.group_admin_page'))


# ---------------------------------------------------------------------------
# 9.f — Onboarding pages
# ---------------------------------------------------------------------------

@frontend_bp.route('/register-patient', methods=['GET', 'POST'])
@rate_limit(max_requests=10, window_seconds=60)
def register_patient():
    """Patient self-registration — UNAUTHENTICATED BY DESIGN.

    #904 measured that this route had NO decorator at all, not even a rate
    limit, while the equivalent JSON route (`routes/patient.py::register`)
    carried `@rate_limit(10/60s)`. The limit is the same on both: a human
    registers once, so ten a minute inconveniences nobody real. It is a rate
    limit and NOT a gate: self-enrolment is intended.

    #910: both doors call ONE service (`services/patient_enrolment.py`) and
    the list offers only care units. #1049 (contract s7.1): the service also
    asks eps to create the patient and links the account when it did; every
    non-error outcome renders the SAME page (`register_patient_done.html`),
    so the page never says whether an account already existed.

    `?next=` is carried to the login link only when `_is_allowed_callback`
    accepts it (the #1048 rule); anything else is dropped silently.
    """
    from src.routes.second_factor_ui import callback_allowed
    from src.services.patient_enrolment import (CLOSED_TEXT, REGISTERED_TEXT, EnrolmentRefused,
                                                register_patient as register,
                                                registration_choices,
                                                self_registration_open)
    if not self_registration_open(current_app.config):
        # #1050: closed. Nothing is read from the form and nothing is created.
        if request.method == 'POST':
            audit('patient_register_closed', ip=request.remote_addr)
        resp = current_app.make_response(
            (render_template('register_patient_closed.html', message=CLOSED_TEXT), 200))
        resp.headers['Cache-Control'] = 'no-store'
        return resp
    db = get_db()
    organisations = [{'organisation_guid': g, 'name': n}
                     for g, n in registration_choices(db, current_app.config)]
    next_url = request.form.get('next', '') if request.method == 'POST' \
        else request.args.get('next', '')
    if not callback_allowed(next_url):
        next_url = ''

    def page(template, status=200, **ctx):
        resp = current_app.make_response(
            (render_template(template, organisations=organisations,
                             next_url=next_url, **ctx), status))
        resp.headers['Cache-Control'] = 'no-store'
        return resp

    if request.method == 'POST':
        form = request.form
        try:
            register(db, given_name=form.get('given_name'),
                     family_name=form.get('family_name'),
                     personnummer=form.get('personnummer'),
                     email=form.get('email'), mobile=form.get('mobile'),
                     organisation_guid=form.get('organisation_guid'),
                     password=form.get('password'), ip=request.remote_addr)
        except EnrolmentRefused as e:
            for m in e.messages:
                flash(m, 'error')
            kept = {k: form.get(k, '') for k in ('given_name', 'family_name',
                                                 'email', 'mobile',
                                                 'organisation_guid')}
            return page('register_patient.html', form=kept)
        login_url = url_for('frontend.login_page')
        if next_url:
            from urllib.parse import urlencode
            login_url += '?' + urlencode({'next': next_url})
        return page('register_patient_done.html', message=REGISTERED_TEXT,
                    login_url=login_url)

    return page('register_patient.html', form={})


@frontend_bp.route('/join', methods=['GET', 'POST'])
@_require_login
def join_by_invite():
    """Join group by invite token."""
    if request.method == 'POST':
        user = _get_session_user()
        db = get_db()
        token_val = request.form.get('token', '').strip()

        from src.models.invite import Invite
        from src.models.membership import Membership
        from datetime import datetime, timezone

        invite = db.query(Invite).filter_by(token=token_val).first()
        if invite is None:
            flash('Invalid invite token.', 'error')
            return render_template('join.html')

        expires = invite.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires < datetime.now(timezone.utc):
            flash('Invite token has expired.', 'error')
            return render_template('join.html')

        existing = db.query(Membership).filter_by(
            user_guid=user.guid, group_guid=invite.group_guid
        ).first()
        if existing:
            flash(f'Membership already exists (status: {existing.status}).', 'warning')
            return render_template('join.html')

        mem = Membership(user_guid=user.guid, group_guid=invite.group_guid,
                         status='pending', is_admin=False)
        db.add(mem)
        db.flush()

        audit('join_by_invite', user_guid=user.guid,
              detail={'group_guid': invite.group_guid}, ip=request.remote_addr)
        flash('Membership request created (pending approval).', 'success')
        return redirect(url_for('frontend.dashboard'))

    return render_template('join.html')


@frontend_bp.route('/request-join', methods=['GET', 'POST'])
@_require_login
def request_join():
    """Request membership in a group."""
    db = get_db()
    from src.models.group import Group
    all_groups = db.query(Group).all()
    available_groups = [{'group_guid': g.guid, 'name': g.name, 'category': g.category}
                        for g in all_groups]

    if request.method == 'POST':
        user = _get_session_user()
        group_guid = request.form.get('group_guid', '').strip()

        grp = db.query(Group).filter_by(guid=group_guid).first()
        if grp is None:
            flash('Group not found.', 'error')
            return render_template('request_join.html', available_groups=available_groups)

        from src.models.membership import Membership
        existing = db.query(Membership).filter_by(
            user_guid=user.guid, group_guid=group_guid
        ).first()
        if existing:
            flash(f'Membership already exists (status: {existing.status}).', 'warning')
            return render_template('request_join.html', available_groups=available_groups)

        mem = Membership(user_guid=user.guid, group_guid=group_guid,
                         status='pending', is_admin=False)
        db.add(mem)
        db.flush()

        audit('membership_request', user_guid=user.guid,
              detail={'group_guid': group_guid, 'group_name': grp.name},
              ip=request.remote_addr)
        flash('Membership request submitted (pending approval).', 'success')
        return redirect(url_for('frontend.dashboard'))

    return render_template('request_join.html', available_groups=available_groups)


@frontend_bp.route('/suggest-group', methods=['GET', 'POST'])
@_require_login
def suggest_group():
    """Suggest a new group (creates proposal)."""
    if request.method == 'POST':
        user = _get_session_user()
        db = get_db()
        proposed_name = request.form.get('proposed_name', '').strip()
        # #60: free-form category; accept legacy `group_type` form field
        # as a fallback while templates roll forward.
        category = (request.form.get('category') or
                    request.form.get('group_type') or '').strip()

        if not proposed_name or not category:
            flash('Group name and category required.', 'error')
            return render_template('suggest_group.html')

        from src.models.group_proposal import GroupProposal
        proposal = GroupProposal(
            proposed_name=proposed_name, category=category,
            requested_by_guid=user.guid, status='pending',
        )
        db.add(proposal)
        db.flush()

        audit('group_proposal_submit', user_guid=user.guid,
              detail={'proposed_name': proposed_name, 'category': category},
              ip=request.remote_addr)
        flash('Group proposal submitted for admin review.', 'success')
        return redirect(url_for('frontend.dashboard'))

    return render_template('suggest_group.html')


@frontend_bp.route('/request-access', methods=['GET', 'POST'])
def request_access():
    """Public professional access request."""
    db = get_db()
    from src.models.organisation import Organisation
    from src.models.user import User
    from src.models.professional import Professional
    from src.models.membership import Membership

    orgs = db.query(Organisation).all()
    organisations = [{'organisation_guid': o.guid, 'name': o.name} for o in orgs]

    # Leaders: group admins + SU admins
    leaders_set = set()
    admin_ms = db.query(Membership).filter_by(status='approved', is_admin=True).all()
    for m in admin_ms:
        leaders_set.add(m.user_guid)
    su_users = db.query(User).filter_by(is_su_admin=True).all()
    for u in su_users:
        leaders_set.add(u.guid)

    leaders = []
    for guid in leaders_set:
        u = db.query(User).filter_by(guid=guid).first()
        if u and u.user_type == 'professional':
            prof = db.query(Professional).filter_by(user_id=u.id).first()
            leaders.append({
                'user_guid': u.guid,
                'first_name': prof.first_name if prof else '',
                'last_name': prof.last_name if prof else '',
                'is_su_admin': u.is_su_admin,
            })

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        professional_role = request.form.get('professional_role', '').strip()
        org_guid = request.form.get('organisation_guid', '').strip()
        requested_phases = request.form.getlist('requested_phases')
        chosen_leader_guid = request.form.get('chosen_leader_guid', '').strip()

        errors = []
        if not email:
            errors.append('Email is required.')
        if not password or len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if not first_name:
            errors.append('First name is required.')
        if not last_name:
            errors.append('Last name is required.')
        if professional_role not in ('doctor', 'nurse', 'other'):
            errors.append('Valid professional role required.')
        if not org_guid:
            errors.append('Organisation is required.')
        if not chosen_leader_guid:
            errors.append('Leader selection is required.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('request_access.html',
                                   organisations=organisations, leaders=leaders)

        # Check org + leader exist
        if not db.query(Organisation).filter_by(guid=org_guid).first():
            flash('Organisation not found.', 'error')
            return render_template('request_access.html',
                                   organisations=organisations, leaders=leaders)
        if not db.query(User).filter_by(guid=chosen_leader_guid).first():
            flash('Leader not found.', 'error')
            return render_template('request_access.html',
                                   organisations=organisations, leaders=leaders)

        if db.query(User).filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('request_access.html',
                                   organisations=organisations, leaders=leaders)

        from src.models.access_request import AccessRequest
        ar = AccessRequest(
            email=email, password_hash=hash_password(password),
            first_name=first_name, last_name=last_name,
            professional_role=professional_role, organisation_guid=org_guid,
            requested_phases=requested_phases, chosen_leader_guid=chosen_leader_guid,
            status='pending',
        )
        db.add(ar)
        db.flush()

        audit('access_request_submit', detail={'email': email, 'organisation_guid': org_guid},
              ip=request.remote_addr)
        flash('Access request submitted. A leader will review your request.', 'success')
        return redirect(url_for('frontend.login_page'))

    return render_template('request_access.html',
                           organisations=organisations, leaders=leaders)


@frontend_bp.route('/change-password', methods=['GET', 'POST'])
@_require_login
def change_password():
    """Change password page."""
    if request.method == 'POST':
        user = _get_session_user()
        db = get_db()
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')

        if not current_pw or not new_pw:
            flash('Both fields are required.', 'error')
            return render_template('change_password.html')

        if len(new_pw) < 8:
            flash('New password must be at least 8 characters.', 'error')
            return render_template('change_password.html')

        if not verify_password(current_pw, user.password_hash):
            flash('Current password is incorrect.', 'error')
            return render_template('change_password.html')

        from datetime import datetime, timezone
        user.password_hash = hash_password(new_pw)
        # Ticket #43: clear SU-set force-change flag on self-service change.
        user.force_change_on_next_login = False
        user.password_changed_at = datetime.now(timezone.utc)
        # DEBT-48: end every other session/service token for this user, and
        # keep THIS browser signed in with a fresh session token.
        from src.services.jwt_service import flush_sessions_and_reissue, decode_token
        secret = current_app.config.get('SECRET_KEY', '')
        try:
            current_payload = decode_token(session.get('token'), secret)
        except (TokenExpiredError, TokenInvalidError):
            current_payload = None
        session['token'] = flush_sessions_and_reissue(
            user, secret,
            expiry_hours=current_app.config.get('SESSION_EXPIRY_HOURS', 24),
            current_payload=current_payload)
        db.commit()
        audit('change_password_success', user_guid=user.guid, ip=request.remote_addr)
        flash('Password changed successfully.', 'success')
        return redirect(url_for('frontend.dashboard'))

    return render_template('change_password.html')


# ---------------------------------------------------------------------------
# 9.g — Docs page (static allowlisted document download)
# ---------------------------------------------------------------------------

# Allowlisted document filenames (path-traversal safe)
ALLOWED_DOCS = {
    'api-reference.md': 'API Reference',
    'architecture.md': 'Architecture Overview',
    'integration-guide.md': 'Integration Guide',
    'subservice-onboarding.md': 'Subservice Onboarding & Acceptance',
    'admin-manual.md': 'Admin Manual',
    'external-partners.md': 'External Partners',
    'deployment-guide.md': 'Deployment Guide',
    'pre-deployment-checklist.md': 'Pre-Deployment Checklist',
    'user-guide.md': 'User Guide',
}


@frontend_bp.route('/docs')
def docs_page():
    """Docs page — list available documents."""
    docs_dir = os.path.join(current_app.root_path, '..', 'docs', 'docs')
    documents = []
    for filename, name in ALLOWED_DOCS.items():
        filepath = os.path.join(docs_dir, filename)
        if os.path.exists(filepath):
            documents.append({'filename': filename, 'name': name})
    return render_template('docs.html', documents=documents)


@frontend_bp.route('/docs/download/<filename>')
def docs_download(filename):
    """Download a specific document (allowlisted, path-traversal safe)."""
    if filename not in ALLOWED_DOCS:
        abort(404)
    docs_dir = os.path.join(current_app.root_path, '..', 'docs', 'docs')
    return send_from_directory(docs_dir, filename, as_attachment=True)


# --------------------------------------------------------------------------
# Service key management — JSON endpoints called by su_admin.html JS
# --------------------------------------------------------------------------

def _require_su_json(f):
    """Like _require_su_login but returns JSON 401/403 instead of redirect."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        user = _get_session_user()
        if user is None:
            return jsonify(error='authentication_required'), 401
        if not user.is_su_admin:
            return jsonify(error='forbidden', message='SU admin access required'), 403
        return f(*args, **kwargs)
    return decorated


def _get_keyed_service(service_name):
    """Look up a keyed service by name. Returns (url, key) or (None, None)."""
    services = current_app.config.get('KEYED_SERVICES', {})
    svc = services.get(service_name)
    if not svc:
        return None, None
    return svc['url'], svc['key']


@frontend_bp.route('/api/admin/service-keys', methods=['GET'])
@_require_su_json
def list_keyed_services():
    """List configured keyed services."""
    services = current_app.config.get('KEYED_SERVICES', {})
    return jsonify(services=list(services.keys())), 200


@frontend_bp.route('/api/admin/service-keys/<service_name>/users', methods=['GET'])
@_require_su_json
def service_key_users(service_name):
    """Proxy: list users+keys on a keyed service."""
    import requests as _requests

    base_url, svc_key = _get_keyed_service(service_name)
    if not base_url:
        return jsonify(error='unknown_service',
                       message=f'Service "{service_name}" not configured'), 404

    try:
        r = _requests.get(
            f'{base_url}/keyauth/api/users',
            headers={'X-Internal-Service-Key': svc_key},
            timeout=10,
        )
        return jsonify(r.json()), r.status_code
    except _requests.exceptions.ConnectionError:
        return jsonify(error='connection_error',
                       message=f'Cannot reach {service_name}'), 502
    except _requests.exceptions.Timeout:
        return jsonify(error='timeout',
                       message=f'{service_name} did not respond in time'), 504


@frontend_bp.route('/api/admin/service-keys/<service_name>/generate', methods=['POST'])
@_require_su_json
def service_key_generate(service_name):
    """Proxy: generate a key on a keyed service."""
    import requests as _requests

    base_url, svc_key = _get_keyed_service(service_name)
    if not base_url:
        return jsonify(error='unknown_service',
                       message=f'Service "{service_name}" not configured'), 404

    user = _get_session_user()
    body = request.get_json(silent=True) or {}

    try:
        r = _requests.post(
            f'{base_url}/keyauth/api/generate-key',
            headers={
                'X-Internal-Service-Key': svc_key,
                'Content-Type': 'application/json',
            },
            json=body,
            timeout=10,
        )
        result = r.json()

        if r.status_code == 201:
            audit('service_key_generated', user_guid=user.guid,
                  detail={
                      'service': service_name,
                      'target_username': body.get('username', ''),
                      'label': body.get('label', ''),
                  }, ip=request.remote_addr)

        return jsonify(result), r.status_code
    except _requests.exceptions.ConnectionError:
        return jsonify(error='connection_error',
                       message=f'Cannot reach {service_name}'), 502
    except _requests.exceptions.Timeout:
        return jsonify(error='timeout',
                       message=f'{service_name} did not respond in time'), 504
