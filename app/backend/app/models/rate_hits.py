"""Counters for the public rate limits, kept in the database so a restart does not clear them (S2-23, NFR-4, NFR-14).
Written by Javeria; Abdul Rehman Javaid owns the models package and may move or rename this.

One row per counted request: `bucket` names the limit ("tutor_signup", "otp_verify"...), `subject` is who is counted (a
client address, or an email address for the sign-up notice). Old rows are deleted as new ones arrive."""
from datetime import datetime

from sqlalchemy import DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base_mixins import utcnow


class RateHit(Base):
    __tablename__ = "rate_hits"
    __table_args__ = (Index("ix_rate_hits_bucket_subject_created", "bucket", "subject", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bucket: Mapped[str] = mapped_column(String(30))
    subject: Mapped[str] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
