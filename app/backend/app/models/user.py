import enum
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.base import Base
from app.models.base_mixins import TimestampMixin


class Role(str, enum.Enum):
    ACADEMY_ADMIN = "academy_admin"
    TUTOR = "tutor"
    PARENT = "parent"
    STUDENT = "student"
    PLATFORM_ADMIN = "platform_admin"


ACADEMY_ROLES = {Role.ACADEMY_ADMIN, Role.TUTOR, Role.PARENT, Role.STUDENT}


def role_column():
    return mapped_column(Enum(Role, values_callable=lambda e: [m.value for m in e],
                              native_enum=False, length=20, create_constraint=True))


class User(TimestampMixin, Base):
    __tablename__ = "users"
    # FR-1.2: Platform Admin has no academy; the other four roles must have one.
    __table_args__ = (
        CheckConstraint(
            "(role = 'platform_admin' AND academy_id IS NULL) OR "
            "(role != 'platform_admin' AND academy_id IS NOT NULL)",
            name="ck_user_academy_matches_role"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int | None] = mapped_column(ForeignKey("academies.id"), index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)  # stored lowercase
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[Role] = role_column()
    password_hash: Mapped[str | None] = mapped_column(String(255))  # null until invite accepted
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set whenever the password changes (reset). Sessions issued before it are revoked (S1-16, deps.py).
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    academy: Mapped["Academy | None"] = relationship()  # noqa: F821

    @validates("email")
    def _lowercase_email(self, _key, value):
        return value.strip().lower()
