"""Invoice generation (S2-14, contract 13.3, FR-4.1, 4.2, NFR-7). Owner: Javeria.

    python -m app.billing.generate [--date YYYY-MM-DD] [--academy ID]      (from app/backend)

`generate_invoices(db, today)` issues the invoices of the billing period that contains `today` for every active fee
structure of every active academy. It is safe to run again and again: an invoice that exists is never touched, and the
unique key (student, fee, period start) stops a second one even when two runs overlap (the loser is skipped).
Who runs it on a schedule is a deployment matter (S2-25); there is no scheduler library here.
"""
import argparse
import sys
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.billing.calc import invoice_totals, money
from app.core.timezone import academy_today
from app.models import Academy, Class, Enrollment, FeeStructure, Invoice, InvoiceLine, Role, User
from app.models.billing import BILLING_MONTHLY

DUE_DAYS = 14


@dataclass
class GenerationResult:
    created: int = 0
    already_issued: int = 0  # the invoice exists (an earlier run, or a run at the same moment)
    skipped_transfer: int = 0  # the old class's fee covers this period (13.3)
    skipped_replaced: int = 0  # an earlier, deactivated fee already billed this student for the period (13.3)
    fees: int = 0  # active fee structures looked at

    def __str__(self) -> str:
        return (f"fees {self.fees}, created {self.created}, already issued {self.already_issued}, "
                f"skipped for a transfer {self.skipped_transfer}, skipped for a replaced fee {self.skipped_replaced}")


def period_for(cycle: str, day: date) -> tuple[date, date]:
    """Calendar month, or calendar quarter counted from January (contract 13.3)."""
    if cycle == BILLING_MONTHLY:
        return day.replace(day=1), day.replace(day=monthrange(day.year, day.month)[1])
    first_month = 3 * ((day.month - 1) // 3) + 1
    last_month = first_month + 2
    return date(day.year, first_month, 1), date(day.year, last_month, monthrange(day.year, last_month)[1])


def period_label(cycle: str, start: date) -> str:
    return f"{start:%b %Y}" if cycle == BILLING_MONTHLY else f"Q{(start.month - 1) // 3 + 1} {start.year}"


def _covers(enrollment: Enrollment, start: date, end: date) -> bool:
    """Any day of the period counts (no part periods, PO decision 2)."""
    return enrollment.start_date <= end and (enrollment.end_date is None or enrollment.end_date >= start)


def _invoiced(db: Session, student_id: int, fee_id: int, start: date) -> bool:
    return db.scalar(select(Invoice.id).where(
        Invoice.student_user_id == student_id, Invoice.fee_structure_id == fee_id,
        Invoice.period_start == start).limit(1)) is not None


def _covered_by_old_class(db: Session, enrollment: Enrollment, fee: FeeStructure, start: date, end: date) -> bool:
    """Transfer rule (PO decision 3): an earlier enrollment of the transfer chain covers a day of the period AND its
    class has a fee of the same cycle that is active (and the class still bills) or was already invoiced for the
    period. The answer reads only what is stored, so it is the same before or after the transfer happens."""
    seen = {enrollment.id}
    earlier = enrollment
    while earlier.transferred_from_id is not None and earlier.transferred_from_id not in seen:
        seen.add(earlier.transferred_from_id)
        earlier = db.get(Enrollment, earlier.transferred_from_id)
        if earlier is None:
            return False
        if not _covers(earlier, start, end):
            continue
        old_class = db.get(Class, earlier.class_id)
        for old_fee in db.scalars(select(FeeStructure).where(
                FeeStructure.class_id == earlier.class_id, FeeStructure.billing_cycle == fee.billing_cycle)):
            if (old_fee.is_active and old_class.is_active) or _invoiced(db, enrollment.student_user_id, old_fee.id, start):
                return True
    return False


def _replaced(db: Session, student_id: int, fee: FeeStructure, start: date) -> bool:
    """Replaced-fee rule (PO, Day 3): the student already has an invoice for the period from a deactivated fee of the
    same class (or academy-wide) and cycle that was created before this one."""
    same_class = FeeStructure.class_id.is_(None) if fee.class_id is None else FeeStructure.class_id == fee.class_id
    return db.scalar(select(Invoice.id).join(FeeStructure, FeeStructure.id == Invoice.fee_structure_id).where(
        Invoice.student_user_id == student_id, Invoice.period_start == start,
        FeeStructure.academy_id == fee.academy_id, same_class, FeeStructure.billing_cycle == fee.billing_cycle,
        FeeStructure.is_active.is_(False), FeeStructure.id < fee.id).limit(1)) is not None


def _generate_for_fee(db: Session, academy: Academy, fee: FeeStructure, today: date, out: GenerationResult) -> None:
    start, end = period_for(fee.billing_cycle, today)
    query = (select(Enrollment).join(User, User.id == Enrollment.student_user_id)
             .join(Class, Class.id == Enrollment.class_id)
             .where(Class.academy_id == academy.id, User.academy_id == academy.id, User.role == Role.STUDENT,
                    User.is_active.is_(True), Enrollment.start_date <= end,
                    (Enrollment.end_date.is_(None)) | (Enrollment.end_date >= start))
             .order_by(Enrollment.start_date, Enrollment.id))
    if fee.class_id is not None:
        query = query.where(Enrollment.class_id == fee.class_id)
    by_student: dict[int, list[Enrollment]] = {}  # earliest first
    for enrollment in db.scalars(query):
        by_student.setdefault(enrollment.student_user_id, []).append(enrollment)
    label = f"{fee.name}, {period_label(fee.billing_cycle, start)}"
    for student_id, enrollments in by_student.items():
        if _invoiced(db, student_id, fee.id, start):
            out.already_issued += 1
            continue
        if fee.class_id is not None:  # the transfer rule is per enrollment; one that is not covered is enough to bill
            enrollments = [e for e in enrollments
                           if e.transferred_from_id is None or not _covered_by_old_class(db, e, fee, start, end)]
        enrollment = enrollments[0] if enrollments else None  # the earliest one that counts
        if enrollment is None:
            out.skipped_transfer += 1
        elif _replaced(db, student_id, fee, start):
            out.skipped_replaced += 1
        else:
            totals = invoice_totals([fee.amount], academy.tax_rate)
            invoice = Invoice(
                academy_id=academy.id, enrollment_id=enrollment.id, student_user_id=student_id,
                fee_structure_id=fee.id, period_start=start, period_end=end, due_date=today + timedelta(days=DUE_DAYS),
                currency=academy.currency, tax_rate=academy.tax_rate, subtotal=totals.subtotal,
                tax_amount=totals.tax_amount, total=totals.total,
                lines=[InvoiceLine(description=label[:200], amount=money(fee.amount))])
            try:
                with db.begin_nested():  # a savepoint: losing a race rolls back only this invoice
                    db.add(invoice)
            except IntegrityError:
                out.already_issued += 1
                continue
            out.created += 1
    db.commit()


def generate_invoices(db: Session, today: date | None, academy_id: int | None = None) -> GenerationResult:
    """Issue what is missing for the period of `today`. Suspended academies, deactivated fees and classes, and
    deactivated students get nothing (13.3). `today` None (the command without --date) means the calendar date at
    each academy's own time zone (S2-23), so a server on UTC does not bill a day early or late."""
    out = GenerationResult()
    query = select(Academy).where(Academy.is_active.is_(True)).order_by(Academy.id)
    if academy_id is not None:
        query = query.where(Academy.id == academy_id)
    for academy in db.scalars(query).all():
        fees = db.scalars(select(FeeStructure).where(
            FeeStructure.academy_id == academy.id, FeeStructure.is_active.is_(True)).order_by(FeeStructure.id)).all()
        for fee in fees:
            if fee.class_id is not None and not db.get(Class, fee.class_id).is_active:
                continue
            out.fees += 1
            _generate_for_fee(db, academy, fee, today or academy_today(academy), out)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.billing.generate",
                                     description="Issue the invoices of the current billing period (safe to repeat).")
    parser.add_argument("--date", help="run as if today were this day (YYYY-MM-DD)")
    parser.add_argument("--academy", type=int, help="only this academy id")
    args = parser.parse_args(argv)
    try:
        today = date.fromisoformat(args.date) if args.date else None  # None: each academy's own today
    except ValueError:
        print("--date must look like 2026-12-01.", file=sys.stderr)
        return 1

    from app.db import session as db_session
    from app.db.devdb import fix_hint, schema_problems
    problems = schema_problems(db_session.engine)
    if problems:
        print("The database is out of date (" + "; ".join(problems) + "). " + fix_hint(db_session.engine), file=sys.stderr)
        return 1
    with db_session.SessionLocal() as db:
        result = generate_invoices(db, today, args.academy)
    print(f"Invoices for {today or 'the current day of each academy'}: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
