"""Relative API routes — account registration (EPS C3a, #890).

A relative is a private individual who may act for a patient once the PATIENT
grants them a PatientProxyGrant in ips.pdhc (#889). This endpoint creates only
the ACCOUNT. The grant — and the invite-token binding of
plans/eps_relative_identity.md §2, by which a patient names a specific person out
of band rather than by a typed email — lives on the ips side and is not built
here.

The account is deliberately "exactly as weak as a patient's, and that is the
honest baseline" (plan §2): email + password + an optional display name, no
personnummer, no organisation, no default access. A relative gets nothing until
a patient grants it.
"""
import re

from flask import Blueprint, request, jsonify

from src.db import get_db
from src.services.auth_service import hash_password
from src.services.audit_log import audit
from src.middleware.rate_limit import rate_limit

relative_bp = Blueprint('relative', __name__, url_prefix='/api/relative')

_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_MIN_PASSWORD = 8


@relative_bp.route('/register', methods=['POST'])
@rate_limit(max_requests=10, window_seconds=60)
def register():
    """POST /api/relative/register — create a relative account.

    Body: email, password, display_name (optional).

    201 {"status": "created", "user_guid", "relative_guid"} on success.
    400 validation_error {messages} on bad email/password.
    409 email_taken when the email already belongs to any account.

    UNAUTHENTICATED BY DESIGN, and rate-limited exactly like
    POST /api/patient/register — the account is the weak half; the trust is the
    grant (plan §2). The user_guid returned here is what the patient references
    when creating the PatientProxyGrant in ips.pdhc.
    """
    from src.models.user import User
    from src.models.relative import Relative

    data = (request.get_json(silent=True) if request.is_json
            else request.form.to_dict()) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    display_name = (data.get('display_name') or '').strip() or None

    messages = []
    if not _EMAIL_RE.match(email):
        messages.append('A valid email is required.')
    if len(password) < _MIN_PASSWORD:
        messages.append(
            f'Password must be at least {_MIN_PASSWORD} characters.')
    if messages:
        return jsonify({'error': 'validation_error', 'messages': messages}), 400

    session = get_db()
    if session.query(User).filter_by(email=email).first() is not None:
        # One answer whether the existing account is a patient, professional or
        # relative — the response says nothing about who holds an account.
        audit('relative_register_email_taken', ip=request.remote_addr)
        return jsonify({'error': 'email_taken',
                        'message': 'An account with that email already exists.'
                        }), 409

    user = User(email=email, password_hash=hash_password(password),
                user_type='relative', is_su_admin=False)
    session.add(user)
    session.flush()
    relative = Relative(user_id=user.id, display_name=display_name)
    session.add(relative)
    session.flush()
    audit('relative_registered', user_guid=user.guid, ip=request.remote_addr,
          detail={'relative_guid': relative.guid})
    session.commit()
    return jsonify({'status': 'created', 'user_guid': user.guid,
                    'relative_guid': relative.guid}), 201
