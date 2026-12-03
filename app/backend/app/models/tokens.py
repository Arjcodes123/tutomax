"""Invitation, OtpCode, PasswordResetToken.

Secrets (invite token, reset token, OTP) are stored only as hashes (token_hash / code_hash),
so a leaked database does not leak usable links. Javeria's services create and verify them.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.db.base import Base
from app.models.base_mixins import TimestampMixin
from app.models.user import Role, role_column


class Invitation(TimestampMixin, Base):
    __tablename__ = "invitations"

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    invited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    email: Mapped[str] = mapped_column(String(254), index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[Role] = role_column()
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)  # sha256 hex
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # S2-08 (contract 12.2, added by Javeria): a student invitation may name a class, a parent invitation a child.
    # Applied when the invitation is accepted. Both stay empty for every other invitation.
    class_id: Mapped[int | None] = mapped_column(ForeignKey("classes.id"))
    child_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    @validates("email")
    def _lowercase_email(self, _key, value):
        return value.strip().lower()


class OtpCode(TimestampMixin, Base):
    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PasswordResetToken(TimestampMixin, Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # created + 24h
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
