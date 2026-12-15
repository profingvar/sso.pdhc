"""#1101: revoke next-of-kin delegations for abandoned patient-app accounts.

"When the patient app ceases to be used, the delegation is withdrawn."
(operator, Esther sim 2026-12-15.) The EVENT is covered by the cascade
(patient_link.su_unlink and account close call eps system-revoke immediately);
this covers ABANDONMENT: a patient whose app account has been inactive longer
than the threshold has their proxy grants and pending invites revoked in eps.

Activity = ``users.last_login_at``, falling back to ``users.created_at`` for an
account that has not logged in since the column existed. Only patients WITH a
``patient_link`` are considered: no link means no app use to cease and no eps
patient guid to act on.

The revoke itself is eps's idempotent system-revoke (services/eps_client.
system_revoke_proxy), so a re-run is safe and a patient already cleared costs
one no-op call.
"""
from datetime import datetime, timedelta, timezone

from src.models.user import User
from src.models.patient_link import PatientLink
from src.services import eps_client
from src.services.audit_log import audit

DEFAULT_INACTIVITY_DAYS = 365


def _aware(dt):
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def inactive_linked_patients(session, days):
    """[(user, ips_patient_guid)] — linked patient accounts whose last activity
    is older than ``days`` (or who have no recorded activity at all)."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (session.query(User, PatientLink)
            .join(PatientLink, PatientLink.user_guid == User.guid)
            .filter(User.user_type == 'patient')
            .all())
    out = []
    for user, link in rows:
        last = _aware(user.last_login_at) or _aware(user.created_at)
        if last is None or last < cutoff:
            out.append((user, link.ips_patient_guid))
    return out


def sweep(session, config, *, days=DEFAULT_INACTIVITY_DAYS, dry_run=True,
          ip=None):
    """Revoke proxy delegations for inactive linked patients.

    Returns a summary dict. ``dry_run`` (default) reports the candidates without
    calling eps or changing anything."""
    targets = inactive_linked_patients(session, days)
    revoked, failed = [], []
    for user, ips_patient_guid in targets:
        if dry_run:
            continue
        try:
            res = eps_client.system_revoke_proxy(
                config, ips_patient_guid, reason='inactivity')
            audit('patient_proxy_inactivity_revoke', user_guid=user.guid,
                  detail={'ips_patient_guid': ips_patient_guid,
                          'grants_revoked': res.get('grants_revoked'),
                          'invites_revoked': res.get('invites_revoked'),
                          'days': days}, ip=ip)
            revoked.append(ips_patient_guid)
        except eps_client.EpsRefusal as e:
            failed.append({'ips_patient_guid': ips_patient_guid, 'code': e.code})
    return {'days': days, 'candidates': len(targets),
            'revoked': len(revoked), 'failed': failed, 'dry_run': dry_run}
