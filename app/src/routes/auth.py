"""Authentication API routes — login, me, me/service, logout, change-password."""
import hmac
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse

from flask import Blueprint, request, jsonify, redirect, g

from src.db import get_db
from src.services.jwt_service import (
    issue_token, decode_token, revoke_token, flush_sessions_and_reissue,
)
from src.services.auth_service import authenticate_user, build_access_blob, verify_password, hash_password
from src.services.audit_log import audit
from src.middleware.auth_middleware import require_auth
from src.middleware.rate_limit import rate_limit

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def _is_allowed_callback(url, app_config):
    """Check if a callback URL is in the allowlist."""
    allowed_urls = app_config.get('ALLOWED_CALLBACK_URLS', [])
    allowed_origins = app_config.get('ALLOWED_ORIGINS', [])

    # Exact URL match
    if url in allowed_urls:
        return True

    # Origin match
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin in allowed_origins:
        return True

    return False


@auth_bp.route('/login', methods=['POST'])
@rate_limit(max_requests=20, window_seconds=60)
def login():
    """POST /api/auth/login — email + password → JWT.

    Supports SSO handshake: if 'next' param provided, redirects with token.
    Auto-redirect: if user already has valid session and 'next' is provided,
    skip login and redirect immediately.
    """
    from flask import current_app
    session = get_db()
    config = current_app.config

    # Check for JSON body or form data
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form.to_dict()

    email = data.get('email', '').strip()
    password = data.get('password', '')
    next_url = data.get('next', '') or request.args.get('next', '')
    state = data.get('state', '') or request.args.get('state', '')

    if not email or not password:
        audit('login_fail', detail={'reason': 'missing_credentials'}, ip=request.remote_addr)
        if next_url and _is_allowed_callback(next_url, config):
            params = {'error': 'invalid_request', 'error_description': 'Missing email or password'}
            if state:
                params['state'] = state
            return redirect(f"{next_url}?{urlencode(params)}")
        return jsonify({"error": "invalid_request", "message": "Email and password required"}), 400

    user = authenticate_user(email, password, session)
    if user is None:
        audit('login_fail', detail={'reason': 'invalid_credentials', 'email': email}, ip=request.remote_addr)
        if next_url and _is_allowed_callback(next_url, config):
            params = {'error': 'authentication_failed', 'error_description': 'Invalid email or password'}
            if state:
                params['state'] = state
            return redirect(f"{next_url}?{urlencode(params)}")
        return jsonify({"error": "authentication_failed", "message": "Invalid email or password"}), 401

    # #1049: a PATIENT never gets a token for a service from this route. The
    # handshake (`next`) used to mint one here with the password alone, which
    # walked round the second factor that /login enforces (#1040). The browser
    # is sent to /login with the same next/state instead, and NO token is
    # issued: there the factor is asked for (or enrolled) before the service
    # gets one. Without `next` the JSON token below is unchanged: it says
    # `second_factor.verified: false`, and consumers refuse it (contract s2.2).
    # #1055: the same for a PROFESSIONAL who has enrolled a factor (or whose
    # factor an SU reset): the password alone must not hand a service a token.
    # A professional WITHOUT a factor is not affected (`professional_needs_step`).
    from src.routes.second_factor_ui import professional_needs_step
    needs_step = user.user_type == 'patient' or professional_needs_step(user)
    if next_url and needs_step:
        audit('login_patient_sent_to_second_factor' if user.user_type == 'patient'
              else 'login_sent_to_second_factor', user_guid=user.guid,
              ip=request.remote_addr)
        params = {'next': next_url}
        if state:
            params['state'] = state
        return redirect('/login?' + urlencode(params))

    # #1045: a patient (#1055: or a professional) whose second factor an SU
    # reset gets NO token from the password alone until the one-time
    # re-enrolment code has been typed (in the browser, /login ->
    # /login/reenrol-code). Fail closed here too.
    if needs_step:
        from src.services import second_factor as _sf
        if (not _sf.is_enrolled(session, user.guid)
                and _sf.reenrolment_required(session, user.guid)):
            audit('login_refused', user_guid=user.guid,
                  detail={'reason': 'reenrolment_code_required'}, ip=request.remote_addr)
            return jsonify({"error": "reenrolment_code_required",
                            "message": "Logga in i webbläsaren och ange engångskoden "
                                       "från din vårdenhet."}), 403

    # Issue JWT
    secret_key = config.get('SECRET_KEY', '')
    expiry_hours = config.get('SESSION_EXPIRY_HOURS', 24)
    token = issue_token(user.guid, secret_key, expiry_hours=expiry_hours)

    audit('login_success', user_guid=user.guid, detail={'email': email}, ip=request.remote_addr)

    # Ticket #43: signal that SU has forced a password change.
    # Clients must still treat the token as valid for /api/auth/change-password,
    # but must redirect the user through the change-password flow before any
    # other action. We do not down-scope the token here — clients honour the
    # flag and re-validate on each navigation via /api/auth/me (which also
    # exposes it, see below).
    must_change = bool(getattr(user, 'force_change_on_next_login', False))

    # SSO handshake redirect
    if next_url:
        if not _is_allowed_callback(next_url, config):
            return jsonify({"error": "invalid_redirect", "message": "Callback URL not in allowlist"}), 400
        params = {'token': token}
        if state:
            params['state'] = state
        if must_change:
            params['must_change_password'] = '1'
        return redirect(f"{next_url}?{urlencode(params)}")

    return jsonify({
        "token": token,
        "user_guid": user.guid,
        "must_change_password": must_change,
    }), 200


@auth_bp.route('/me', methods=['GET'])
@require_auth
def me():
    """GET /api/auth/me — Bearer token → access blob."""
    session = get_db()
    user = g.current_user
    sid = (g.token_payload or {}).get('sid')
    blob = build_access_blob(user, session, session_id=sid,
                             token_payload=g.token_payload)
    return jsonify(blob), 200


@auth_bp.route('/me/service', methods=['GET'])
@require_auth
def me_service():
    """GET /api/auth/me/service — same as /me but requires service credentials."""
    from flask import current_app
    config = current_app.config

    client_id = request.headers.get('X-SSO-Client-Id', '')
    client_secret = request.headers.get('X-SSO-Client-Secret', '')

    service_creds = config.get('SERVICE_CREDENTIALS', {})
    # Constant-time secret compare (this endpoint gates every service's token
    # validation; `!=` leaks the client secret via timing — matches the
    # hmac.compare_digest pattern in auth_middleware). Encode to bytes so a
    # non-ASCII header 403s rather than raising.
    expected = service_creds.get(client_id) if client_id else None
    if not expected or not hmac.compare_digest(client_secret.encode(), expected.encode()):
        audit('service_auth_fail', detail={'client_id': client_id}, ip=request.remote_addr)
        return jsonify({"error": "invalid_service_credentials",
                        "message": "Valid X-SSO-Client-Id and X-SSO-Client-Secret required"}), 403

    session = get_db()
    user = g.current_user
    sid = (g.token_payload or {}).get('sid')
    blob = build_access_blob(user, session, session_id=sid,
                             token_payload=g.token_payload)

    audit('service_auth_success', user_guid=user.guid,
          detail={'client_id': client_id}, ip=request.remote_addr)

    return jsonify(blob), 200


@auth_bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """POST /api/auth/logout — adds token GUID to revoked_tokens."""
    session = get_db()
    payload = g.token_payload

    token_guid = payload.get('jti')
    exp_timestamp = payload.get('exp')
    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc) if exp_timestamp else None

    if token_guid and expires_at:
        revoke_token(token_guid, expires_at, session)

    # #862: revoking this token alone does not end the user's other sessions.
    # The SSO handshake mints a SEPARATE token per service and does not store
    # it, so there are live tokens with other `jti`s that nothing here can
    # name. Bumping the user's revocation epoch reaches all of them --
    # `validate_token` has enforced it on every path since #44.
    from src.models.user import User
    _u = session.query(User).filter_by(guid=g.current_user.guid).first()
    if _u is not None:
        # Floored to the second — see _flush_user_sessions in frontend.py.
        _u.token_revocation_epoch = datetime.now(timezone.utc).replace(microsecond=0)
    session.commit()

    audit('logout', user_guid=g.current_user.guid, ip=request.remote_addr)
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.route('/change-password', methods=['POST'])
@require_auth
def change_password():
    """POST /api/auth/change-password — change own password."""
    session = get_db()
    user = g.current_user

    data = request.get_json() if request.is_json else request.form.to_dict()
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')

    if not current_password or not new_password:
        return jsonify({"error": "invalid_request",
                        "message": "current_password and new_password required"}), 400

    if len(new_password) < 8:
        return jsonify({"error": "invalid_request",
                        "message": "New password must be at least 8 characters"}), 400

    if not verify_password(current_password, user.password_hash):
        audit('change_password_fail', user_guid=user.guid,
              detail={'reason': 'wrong_current_password'}, ip=request.remote_addr)
        return jsonify({"error": "authentication_failed",
                        "message": "Current password is incorrect"}), 401

    user.password_hash = hash_password(new_password)
    # Ticket #43: clear the SU-set force-change flag on successful self-service
    # change, and stamp password_changed_at for audit purposes.
    user.force_change_on_next_login = False
    user.password_changed_at = datetime.now(timezone.utc)
    # DEBT-48: end every other session/service token for this user. The
    # caller's own token is ended too, so a fresh one is returned (additive
    # field; clients that ignore it simply log in again).
    from flask import current_app
    new_token = flush_sessions_and_reissue(
        user, current_app.config.get('SECRET_KEY', ''),
        expiry_hours=current_app.config.get('SESSION_EXPIRY_HOURS', 24),
        current_payload=getattr(g, 'token_payload', None))
    if getattr(g, 'auth_via', None) == 'session':
        from flask import session as flask_session
        flask_session['token'] = new_token
    session.commit()
    audit('change_password_success', user_guid=user.guid, ip=request.remote_addr)
    return jsonify({"message": "Password changed successfully",
                    "token": new_token}), 200
