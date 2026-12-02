"""Terms and grade records (S2-18, FR-3.2 to 3.5). Tables: Abdul Rehman Javaid. APIs and pages: contract 15.

Academy scope: `Term.academy_id`; a grade reaches its academy through the enrollment's class, like attendance.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.db.base import Base
from app.models.base_mixins import TimestampMixin

SCORE_MIN, SCORE_MAX = Decimal("0"), Decimal("100")


class Term(TimestampMixin, Base):
    """A named date range of one academy. Terms of an academy must not overlap (checked by the API, not the table).
    Attendance has no term column: it belongs to the term that contains the session date."""
    __tablename__ = "terms"
    __table_args__ = (
        UniqueConstraint("academy_id", "name", name="uq_term_academy_name"),
        CheckConstraint("end_date >= start_date", name="ck_term_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    name: Mapped[str] = mapped_column(String(60))  # e.g. Term 1 2026
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)  # inclusive

    def contains(self, day: date) -> bool:
        return self.start_date <= day <= self.end_date


class GradeRecord(TimestampMixin, Base):
    """Append-only: saving a changed score or remark adds a row, nothing is updated or deleted (FR-3.4). The current
    grade of (enrollment, term, title) is the row with the highest id. `created_at` is `recorded_at`."""
    __tablename__ = "grade_records"
    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 100", name="ck_grade_score"),
        Index("ix_grade_records_enrollment_term", "enrollment_id", "term_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))  # history stays with it (FR-2.8)
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"), index=True)
    title: Mapped[str] = mapped_column(String(60), default="Term grade")  # e.g. Test 1
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2))  # 0 to 100
    remark: Mapped[str | None] = mapped_column(String(500))
    recorded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    term: Mapped[Term] = relationship()


def term_for_date(db: Session, academy_id: int, day: date) -> Term | None:
    """The academy's term that contains `day`, else None."""
    return db.scalar(select(Term).where(Term.academy_id == academy_id, Term.start_date <= day, Term.end_date >= day)
                     .order_by(Term.start_date.desc()).limit(1))
