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


class UserStatus(str, enum.Enum):
    """Approval state (CR-01). Separate from `is_active` (deactivation) and `email_verified` (OTP)."""
    PENDING = "pending"  # signed up with an academy code, not yet approved: no access to academy data (FR-1.10)
    ACTIVE = "active"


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
        # A session cookie names a user id. SQLite would give the id of a deleted last row (a rejected sign-up) to the
        # next account, so that cookie would open a stranger's account. AUTOINCREMENT never reuses an id.
        # PostgreSQL sequences never do.
        {"sqlite_autoincrement": True},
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
    # CR-01: every account is active except a tutor sign-up waiting for the Academy Admin.
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=10,
             create_constraint=True),
        default=UserStatus.ACTIVE, server_default=UserStatus.ACTIVE.value)
    # FR-1.12: tutors only, stored normalised. Empty for older tutors and every other role.
    linkedin_url: Mapped[str | None] = mapped_column(String(200))

    academy: Mapped["Academy | None"] = relationship()  # noqa: F821

    @property
    def is_pending(self) -> bool:
        return self.status == UserStatus.PENDING

    @validates("email")
    def _lowercase_email(self, _key, value):
        return value.strip().lower()
