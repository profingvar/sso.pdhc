"""User model — base identity for all users."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship

from src.db import Base


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    guid = Column(String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    # EPS C3a (#890): 'relative' is a third human login type — a private
    # individual who acts for a patient via a grant the patient creates in
    # ips.pdhc (#889). Postgres cannot drop an enum value, so adding it is
    # one-way; the operator migration runs ALTER TYPE ... ADD VALUE outside a
    # transaction (see scripts/migrations/890_add_relative_user_type.sql).
    user_type = Column(Enum('patient', 'professional', 'relative', name='user_type_enum'), nullable=False)
    is_su_admin = Column(Boolean, nullable=False, default=False)
    # S9 (#411): activation gate. Professionals created from an approved
    # sign-on request start 'pending' — zero access until an SU has assigned
    # >=1 affiliation + useful phase grants and explicitly activated
    # (server-side completeness check, activation_service). Patients and
    # pre-S9 rows are 'active' (migration default). Replaces the after-the-
    # fact organisation_warning blob flag with an up-front gate.
    status = Column(Enum('active', 'pending', 'suspended',
                         name='user_status_enum'),
                    nullable=False, default='active', server_default='active')
    # Ticket #43: SU-triggered password reset flow.
    # force_change_on_next_login is set to True when an SU resets the user's
    # password; /api/auth/change-password clears it. Login includes the flag
    # in its response so clients can force the user through the change flow.
    # password_changed_at is nullable so pre-existing rows don't need a fabricated
    # value at migration time.
    force_change_on_next_login = Column(Boolean, nullable=False, default=False)
    password_changed_at = Column(DateTime, nullable=True)
    # Ticket #44: bulk session flush. JWT middleware compares the token's iat
    # against this epoch — any token issued strictly before is rejected.
    # Nullable so pre-existing tokens keep working until an SU actively bumps
    # the epoch (= "revoke all sessions for this user right now").
    token_revocation_epoch = Column(DateTime, nullable=True)
    # #1101: last successful password authentication. Feeds the proxy-invite
    # inactivity sweep ("when the patient app ceases to be used, the delegation
    # is withdrawn"). Nullable: pre-existing rows have none until next login.
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    patient = relationship('Patient', back_populates='user', uselist=False, cascade='all, delete-orphan')
    professional = relationship('Professional', back_populates='user', uselist=False, cascade='all, delete-orphan')
    # EPS C3a (#890): the relative profile, mirroring patient/professional.
    relative = relationship('Relative', back_populates='user', uselist=False, cascade='all, delete-orphan')
    organisations = relationship('UserOrganisation', back_populates='user', cascade='all, delete-orphan')
    memberships = relationship('Membership', back_populates='user', foreign_keys='Membership.user_guid',
                               primaryjoin='User.guid == Membership.user_guid')

    def __repr__(self):
        return f'<User {self.email} ({self.user_type})>'
