"""JWT service — issue, decode, validate tokens. Checks revocation."""
import uuid
from datetime import datetime, timedelta, timezone

import jwt


class TokenExpiredError(Exception):
    pass


class TokenInvalidError(Exception):
    pass


class TokenRevokedError(Exception):
    pass


def issue_token(user_guid, secret_key, expiry_hours=24, second_factor=None):
    """Issue a JWT with user_guid as subject and a unique token_guid (jti).

    Also embeds a stable per-session id (``sid``) claim — same value
    on every /me / /me/service call validated against this token; new
    login → new token → fresh sid (ticket #191, Lag 2022:913
    chain-of-custody correlation). Logout revokes the token, which
    also retires its sid.

    ``second_factor`` (#1040): ``{'method': 'passkey'|'totp', 'verified_at':
    <epoch seconds>}`` when THIS login presented a second factor. It becomes
    the claims ``sfm`` / ``sfa``, and is the only source of
    ``second_factor.verified`` in the access blob. Omitted (the default), the
    token says nothing about a second factor and the blob reports
    ``verified: false`` — so every caller that does not pass it stays
    password-only, by construction rather than by remembering to.
    """
    now = datetime.now(timezone.utc)
    payload = {
        'sub': user_guid,
        'jti': str(uuid.uuid4()),
        'sid': str(uuid.uuid4()),
        'iat': now,
        'exp': now + timedelta(hours=expiry_hours),
    }
    if second_factor:
        payload['sfm'] = second_factor['method']
        payload['sfa'] = int(second_factor['verified_at'])
    return jwt.encode(payload, secret_key, algorithm='HS256')


def decode_token(token, secret_key):
    """Decode and validate a JWT. Returns payload dict.
    Raises TokenExpiredError or TokenInvalidError."""
    try:
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Token has expired")
    except jwt.InvalidTokenError as e:
        raise TokenInvalidError(f"Invalid token: {e}")


def validate_token(token, secret_key, session):
    """Full validation: decode + check revocation. Returns payload.
    Raises TokenExpiredError, TokenInvalidError, or TokenRevokedError.

    Revocation is checked in two ways:
    1. Per-token: RevokedToken (logout, targeted revoke).
    2. Per-user: User.token_revocation_epoch — any token whose iat precedes
       this epoch is considered flushed (ticket #44 bulk session flush).
    """
    payload = decode_token(token, secret_key)

    from src.models.revoked_token import RevokedToken
    token_guid = payload.get('jti')
    if token_guid:
        revoked = session.query(RevokedToken).filter_by(token_guid=token_guid).first()
        if revoked:
            raise TokenRevokedError("Token has been revoked")

    # Ticket #44: bulk session flush via user-level epoch.
    # We do the user lookup here (one extra SELECT) so every path that calls
    # validate_token (API middleware + frontend session loader) honours the
    # flush uniformly — no risk of one caller forgetting the check.
    user_guid = payload.get('sub')
    token_iat = payload.get('iat')
    if user_guid and token_iat is not None:
        from src.models.user import User
        user = session.query(User).filter_by(guid=user_guid).first()
        if user is not None and getattr(user, 'token_revocation_epoch', None) is not None:
            epoch = user.token_revocation_epoch
            # pyjwt stores iat as Unix seconds on encode.
            token_iat_dt = datetime.fromtimestamp(int(token_iat), tz=timezone.utc)
            # Compare in UTC. DB-stored DateTime may be naive (Postgres
            # `timestamp without time zone`) — assume UTC in that case.
            if epoch.tzinfo is None:
                epoch = epoch.replace(tzinfo=timezone.utc)
            if token_iat_dt < epoch:
                raise TokenRevokedError("Token predates user's revocation epoch")

    return payload


def revoke_token(token_guid, expires_at, session):
    """Add token to revocation list."""
    from src.models.revoked_token import RevokedToken
    revoked = RevokedToken(token_guid=token_guid, expires_at=expires_at)
    session.add(revoked)


def count_expired_tokens(session):
    """How many rows `prune_expired_tokens` would remove. Read-only."""
    from src.models.revoked_token import RevokedToken
    now = datetime.now(timezone.utc)
    return session.query(RevokedToken).filter(
        RevokedToken.expires_at < now).count()


def prune_expired_tokens(session):
    """Remove revoked tokens that have passed their expiry. Returns the count.

    A row here exists to make `validate_token` reject a token before its own
    `exp`. Once that `exp` has passed, `decode_token` raises
    TokenExpiredError before the revocation check is ever reached, so the row
    can no longer change any answer — it is dead weight the moment it expires.
    No grace margin is needed: `expires_at` is written from the token's own
    `exp` and compared against the same process's clock, so no database clock
    is involved and there is nothing to skew.

    That matters more than the row count suggests. Every logout inserts here,
    nothing removed anything until #704, and `validate_token` queries this
    table on every request on every service — CLAUDE.md §11 forbids caching
    the access blob, so each one revalidates. The table is on the platform's
    hot path and had been growing since March.

    Does not commit; the caller owns the transaction, matching `revoke_token`.
    """
    from src.models.revoked_token import RevokedToken
    now = datetime.now(timezone.utc)
    return session.query(RevokedToken).filter(
        RevokedToken.expires_at < now).delete(synchronize_session=False)


def flush_sessions_and_reissue(user, secret_key, expiry_hours=24,
                               current_payload=None):
    """End every OTHER session for ``user`` and return a fresh token for this one.

    DEBT-48: a password change left every other open session (and every
    service token the SSO handshake minted) valid for up to
    SESSION_EXPIRY_HOURS. Bumping ``User.token_revocation_epoch`` reaches all
    of them (see ``_flush_user_sessions`` in routes/frontend.py, #862). It
    also ends the CALLER's token, so the caller gets a new one here and keeps
    the second-factor claims its current token carried.

    The epoch is floored to the second (pyjwt ``iat`` is whole seconds) and
    set BEFORE the new token is issued, so the new token's ``iat`` is never
    below it. Does not commit; the caller owns the transaction.
    """
    user.token_revocation_epoch = datetime.now(timezone.utc).replace(microsecond=0)
    second_factor = None
    if current_payload and current_payload.get('sfm') and current_payload.get('sfa'):
        second_factor = {'method': current_payload['sfm'],
                         'verified_at': current_payload['sfa']}
    return issue_token(user.guid, secret_key, expiry_hours=expiry_hours,
                       second_factor=second_factor)
