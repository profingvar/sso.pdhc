"""Relative model — a private individual who acts for a patient (EPS C3a, #890).

FHIR resource type: RelatedPerson (FHIR R5's own resource for this role, per
EPS A1's R5 ruling). Mirrors patient.py / professional.py: a profile row hanging
off a ``users`` row, so a relative is a real human login that reuses every
account mechanism (password, status, force-change, token-revocation epoch) the
``users`` table already gets right — see plans/eps_relative_identity.md §0.

A relative belongs to NO organisation and has NO default access. Authority comes
SOLELY from a ``PatientProxyGrant`` the PATIENT creates in ips.pdhc (#889); this
service holds identity only and never learns which patients a relative may act
for (plan §1, §3).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from src.db import Base


class Relative(Base):
    __tablename__ = 'relatives'

    FHIR_RESOURCE_TYPE = 'RelatedPerson'

    id = Column(Integer, primary_key=True)
    guid = Column(String(36), unique=True, nullable=False,
                  default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'),
                     nullable=False)
    # A label the person gave for themselves, e.g. "Mutter Eliasson". Not
    # identity data and never used for matching — the trust sits in the grant
    # (plan §2), not in this name.
    display_name = Column(String(255), nullable=True)
    # #1103: the relative's OWN personnummer (YYYYMMDD-NNNN), captured at
    # registration. It is the IDENTITY ANCHOR a later BankID binding verifies
    # against — not used for patient matching (that trust is the grant, #889).
    # Nullable so accounts created before #1103 (e.g. Mutter) are not broken;
    # the registration form requires it for new accounts.
    personnummer = Column(String(13), nullable=True)
    fhir_resource_type = Column(String(50), nullable=False,
                                default='RelatedPerson')
    created_at = Column(DateTime, nullable=False,
                        default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship('User', back_populates='relative')

    def __repr__(self):
        return f'<Relative {self.guid} name={self.display_name!r}>'
