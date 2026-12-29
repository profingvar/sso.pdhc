"""Relative redemption web flow — the QR/OCR landing page (EPS C3b / #1101).

A patient generates an invite in the patient app; it becomes a scannable code
that points at GET /relative/redeem/<token> here. The relative logs in (or
creates a 'relative' account, #890), and sso redeems the invite in eps AS the
relative — minting the PatientProxyGrant (#889) bound to their account.

PRIVACY: no patient identity is shown before redemption. The token is a bearer
secret; whoever holds the QR must not learn whose record it is for until they
are the authenticated relative who has accepted. After a successful redeem we
confirm only in general terms.
"""
import re
from datetime import date

from flask import (Blueprint, render_template, request, current_app)

from src.db import get_db
from src.services.auth_service import authenticate_user, hash_password
from src.services.audit_log import audit
from src.services.jwt_service import issue_token
from src.services import eps_client
from src.middleware.rate_limit import rate_limit

relative_web_bp = Blueprint('relative_web', __name__)

_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_MIN_PASSWORD = 8


def normalise_personnummer(raw):
    """#1103: accept 12 digits (ÅÅÅÅMMDDNNNN, a bindestreck or spaces stripped)
    with a real calendar date, and return the canonical ``YYYYMMDD-NNNN``; else
    None.

    This validates SHAPE and DATE only — deliberately NOT the Luhn check digit,
    which ips owns (``personnummer.py``) and which the platform's synthetic data
    (a wrong-by-5 digit, #990) would fail. The relative's number is the anchor a
    later BankID binding verifies; here we only ensure it is well-formed, so both
    a synthetic (sim) and a real (production) number are accepted, a malformed
    one refused.
    """
    digits = re.sub(r'\D', '', raw or '')
    if len(digits) != 12:
        return None
    try:
        date(int(digits[0:4]), int(digits[4:6]), int(digits[6:8]))
    except ValueError:
        return None
    return f'{digits[:8]}-{digits[8:]}'


@relative_web_bp.route('/relative/redeem/<token>', methods=['GET'])
def redeem_page(token):
    # The token stays in the URL (the onboard precedent); the page never names
    # the patient.
    return render_template('relative_redeem.html', done=False, mode='login')


@relative_web_bp.route('/relative/redeem/<token>', methods=['POST'])
@rate_limit(max_requests=10, window_seconds=60)
def redeem_submit(token):
    from src.models.user import User
    from src.models.relative import Relative

    db = get_db()
    mode = request.form.get('mode', 'login')
    email = (request.form.get('email') or '').strip().lower()
    password = request.form.get('password') or ''
    display_name = (request.form.get('display_name') or '').strip() or None

    def _again(msg, **extra):
        from flask import flash
        flash(msg, 'error')
        return render_template('relative_redeem.html', done=False, mode=mode,
                               email=email, **extra)

    if mode == 'register':
        if not _EMAIL_RE.match(email):
            return _again('Ange en giltig e-postadress.')
        if len(password) < _MIN_PASSWORD:
            return _again(f'Lösenordet måste vara minst {_MIN_PASSWORD} tecken.')
        if db.query(User).filter_by(email=email).first() is not None:
            return _again('Ett konto med den e-postadressen finns redan — '
                          'logga in i stället.')
        # #1103: the relative's own personnummer, the anchor BankID binds to.
        personnummer = normalise_personnummer(request.form.get('personnummer'))
        if personnummer is None:
            return _again('Ange ditt personnummer som 12 siffror '
                          '(ÅÅÅÅMMDD och fyra siffror), utan bindestreck.')
        user = User(email=email, password_hash=hash_password(password),
                    user_type='relative', is_su_admin=False)
        db.add(user)
        db.flush()
        db.add(Relative(user_id=user.id, display_name=display_name,
                        personnummer=personnummer))
        audit('relative_registered', user_guid=user.guid,
              ip=request.remote_addr, detail={'via': 'redeem'})
        db.commit()
    else:
        user = authenticate_user(email, password, db)
        if user is None or user.user_type != 'relative':
            return _again('Fel e-post eller lösenord.')

    secret = current_app.config.get('SECRET_KEY', '')
    expiry = current_app.config.get('SESSION_EXPIRY_HOURS', 24)
    bearer = issue_token(user.guid, secret, expiry_hours=expiry)

    try:
        eps_client.redeem_proxy_invite(current_app.config, bearer, token)
    except eps_client.EpsRefusal as e:
        if e.code == eps_client.REDEEM_CONFLICT:
            # They already have active access — a benign outcome, not an error.
            audit('relative_redeem_conflict', user_guid=user.guid,
                  ip=request.remote_addr)
            return render_template('relative_redeem.html', done=True,
                                   already=True)
        if e.code == eps_client.INVITE_INVALID:
            return _again('Inbjudan är ogiltig eller har löpt ut. Be patienten '
                          'skapa en ny.')
        audit('relative_redeem_unavailable', user_guid=user.guid,
              detail={'code': e.code}, ip=request.remote_addr)
        return _again('Tjänsten är inte tillgänglig just nu. Försök igen senare.')

    audit('relative_redeem_ok', user_guid=user.guid, ip=request.remote_addr)
    return render_template('relative_redeem.html', done=True)
