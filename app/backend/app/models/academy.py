from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Numeric, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.join_code import JOIN_CODE_LENGTH, generate_join_code, normalize_join_code
from app.db.base import Base
from app.models.base_mixins import TimestampMixin

MAX_CODE_TRIES = 20


def unused_join_code(db) -> str:
    """A code no academy has yet (retry on collision). `db` is a Session or a Connection.
    To regenerate: `academy.join_code = unused_join_code(db)`. The unique constraint is the final guard."""
    for _ in range(MAX_CODE_TRIES):
        code = generate_join_code()
        if db.execute(select(Academy.id).where(Academy.join_code == code)).first() is None:
            return code
    raise RuntimeError("Could not generate an unused academy code.")


def _default_join_code(context) -> str:
    return unused_join_code(context.connection)


class Academy(TimestampMixin, Base):
    """Tenant. Every academy-scoped record carries academy_id (FR-2.6, NFR-9)."""
    __tablename__ = "academies"
    __table_args__ = (CheckConstraint("tax_rate >= 0 AND tax_rate <= 100", name="ck_academy_tax_rate"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # False = suspended by the Platform Admin
    # FR-1.8: assigned automatically on insert (onboarding, seed, tests).
    join_code: Mapped[str] = mapped_column(String(JOIN_CODE_LENGTH), unique=True, default=_default_join_code)
    # FR-4.3: one currency and one tax rate (percent) per academy.
    currency: Mapped[str] = mapped_column(String(3), default="PKR")
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0"))
    # S2-23: the academy's own clock (IANA name). "Today" for dues, sessions and reports follows it, not the server.
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Karachi", server_default="Asia/Karachi")


def find_academy_by_join_code(db: Session, raw: str) -> Academy | None:
    """The ACTIVE academy that owns the typed code, else None. Wrong, replaced and suspended look the same
    (CR-01 rule 4)."""
    code = normalize_join_code(raw)
    if len(code) != JOIN_CODE_LENGTH:
        return None
    return db.scalar(select(Academy).where(Academy.join_code == code, Academy.is_active.is_(True)))
