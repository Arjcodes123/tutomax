"""Fee structures and invoices (S2-14, FR-4.1 to 4.3, 4.7, NFR-7). Tables: Abdul Rehman Javaid. APIs: contract 13.

Money is Numeric and `Decimal` in Python, never float. Add amounts in Python (`app.billing`), not with SQL SUM:
SQLite stores Numeric as a floating point number.
"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base_mixins import TimestampMixin

BILLING_MONTHLY = "monthly"
BILLING_QUARTERLY = "quarterly"
BILLING_CYCLES = (BILLING_MONTHLY, BILLING_QUARTERLY)

MONEY = Numeric(12, 2)


class FeeStructure(TimestampMixin, Base):
    """A fee for one class, or for the whole academy when `class_id` is empty (FR-4.1). The currency and tax rate are
    the academy's. Never deleted once invoiced: set `is_active` to False."""
    __tablename__ = "fee_structures"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_fee_amount"),
        CheckConstraint("billing_cycle IN ('monthly', 'quarterly')", name="ck_fee_cycle"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    class_id: Mapped[int | None] = mapped_column(ForeignKey("classes.id"), index=True)  # None = academy-wide
    name: Mapped[str] = mapped_column(String(120))  # shown on the invoice line
    amount: Mapped[Decimal] = mapped_column(MONEY)  # per billing period, before tax
    billing_cycle: Mapped[str] = mapped_column(String(10), default=BILLING_MONTHLY)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Invoice(TimestampMixin, Base):
    """One student, one fee structure, one billing period. The unique constraint is what stops duplicates (NFR-7),
    also when two generation runs happen at the same moment: catch IntegrityError and skip that row.

    `currency`, `tax_rate` and the amounts are copied at issue time, so a later change of the academy or the fee does
    not alter an issued invoice. Paid / unpaid / overdue is derived from `paid_at` and `due_date`, never stored.
    `created_at` is the issue time.
    """
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("student_user_id", "fee_structure_id", "period_start", name="uq_invoice_period"),
        CheckConstraint("period_end >= period_start", name="ck_invoice_period"),
        CheckConstraint("subtotal >= 0 AND tax_amount >= 0 AND total >= 0", name="ck_invoice_amounts"),
        CheckConstraint("tax_rate >= 0 AND tax_rate <= 100", name="ck_invoice_tax_rate"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    # The enrollment that is billed (SRS 4.2). For an academy-wide fee: the student's earliest one in the period.
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"), index=True)
    student_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # same as the enrollment's
    fee_structure_id: Mapped[int] = mapped_column(ForeignKey("fee_structures.id"), index=True)
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date] = mapped_column(Date, index=True)
    currency: Mapped[str] = mapped_column(String(3))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2))  # percent
    subtotal: Mapped[Decimal] = mapped_column(MONEY)
    tax_amount: Mapped[Decimal] = mapped_column(MONEY)  # on the invoice total, not per line (FR-4.3)
    total: Mapped[Decimal] = mapped_column(MONEY)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # set by payment (S2-15) only

    lines: Mapped[list["InvoiceLine"]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceLine.id")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    __table_args__ = (CheckConstraint("amount >= 0", name="ck_invoice_line_amount"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    description: Mapped[str] = mapped_column(String(200))
    amount: Mapped[Decimal] = mapped_column(MONEY)  # before tax

    invoice: Mapped[Invoice] = relationship(back_populates="lines")
