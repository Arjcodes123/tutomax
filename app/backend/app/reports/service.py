"""Attendance and revenue reports for one academy (FR-7.1 to 7.3). Everything is read for the admin's own academy only.

Periods: `monthly` (the calendar month that contains `start_date`), `quarterly` (the calendar quarter, counted from
January, that contains it) or `custom` (`start_date` to `end_date`, both inclusive, at most 366 days).
Scopes: `academy` (rows per class), `class` (rows per student), `student` (rows per class).
"""
import csv
import io
from calendar import monthrange
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.calc import invoice_status, money
from app.core.errors import ApiError
from app.models import Attendance, Class, ClassSession, FeeStructure, Invoice, Role, User

PERIODS = ("monthly", "quarterly", "custom")
SCOPES = ("academy", "class", "student")
MAX_DAYS = 366
ACADEMY_WIDE = "Academy-wide fees"
CHECK = "Please check the highlighted fields."


def resolve_period(period: str, start_date: date, end_date: date | None) -> tuple[date, date]:
    if period == "monthly":
        return start_date.replace(day=1), start_date.replace(day=monthrange(start_date.year, start_date.month)[1])
    if period == "quarterly":
        first = 3 * ((start_date.month - 1) // 3) + 1
        return date(start_date.year, first, 1), date(start_date.year, first + 2, monthrange(start_date.year, first + 2)[1])
    if end_date is None:
        raise ApiError(422, "validation_error", CHECK, fields={"end_date": "Choose the last day of the period."})
    if end_date < start_date:
        raise ApiError(422, "validation_error", CHECK, fields={"end_date": "The end date cannot be before the start date."})
    if (end_date - start_date).days + 1 > MAX_DAYS:
        raise ApiError(422, "validation_error", CHECK, fields={"end_date": "A report can cover at most 366 days."})
    return start_date, end_date


def _scope(db: Session, admin: User, scope: str, class_id: int | None, student_user_id: int | None):
    """Validate the scope and return (class or None, student or None). Other academy's or unknown ids are 404."""
    fields = {}
    cls = student = None
    if scope == "class":
        if class_id is None:
            fields["class_id"] = "Choose a class."
        else:
            cls = db.get(Class, class_id)
            if cls is None or cls.academy_id != admin.academy_id:
                raise ApiError(404, "not_found", "We could not find that class.")
    elif scope == "student":
        if student_user_id is None:
            fields["student_user_id"] = "Choose a student."
        else:
            student = db.get(User, student_user_id)
            if student is None or student.academy_id != admin.academy_id or student.role != Role.STUDENT:
                raise ApiError(404, "not_found", "We could not find that student.")
    if fields:
        raise ApiError(422, "validation_error", CHECK, fields=fields)
    return cls, student


def _pct(part: int, whole: int) -> str | None:
    return None if whole == 0 else str(money(Decimal(part) * 100 / Decimal(whole)))


def attendance_report(db: Session, admin: User, today: date, scope: str, class_id, student_user_id, start: date,
                      end: date) -> dict:
    """Marks on sessions that were not cancelled, dated inside the period and not in the future. `sessions` counts the
    sessions that have at least one mark in the row's group; the percentages are of the marks."""
    cls, student = _scope(db, admin, scope, class_id, student_user_id)
    query = (select(Attendance.status, Attendance.student_user_id, Attendance.session_id, Class.id, Class.name, User.full_name)
             .join(ClassSession, ClassSession.id == Attendance.session_id)
             .join(Class, Class.id == ClassSession.class_id)
             .join(User, User.id == Attendance.student_user_id)
             .where(Class.academy_id == admin.academy_id, ClassSession.status == "scheduled",
                    ClassSession.session_date >= start, ClassSession.session_date <= min(end, today)))
    if cls is not None:
        query = query.where(Class.id == cls.id)
    if student is not None:
        query = query.where(Attendance.student_user_id == student.id)
    groups: dict = {}
    for status, student_id, session_id, class_pk, class_name, student_name in db.execute(query):
        key, label = ((student_id, student_name) if scope == "class" else (class_pk, class_name))
        g = groups.setdefault(key, {"label": label, "sessions": set(), "present": 0, "absent": 0})
        g["sessions"].add(session_id)
        g[status] += 1
    rows = []
    for g in sorted(groups.values(), key=lambda g: g["label"].lower()):
        marks = g["present"] + g["absent"]
        rows.append({"label": g["label"], "sessions": len(g["sessions"]), "present": g["present"], "absent": g["absent"],
                     "present_percent": _pct(g["present"], marks), "absent_percent": _pct(g["absent"], marks)})
    sessions = len({s for g in groups.values() for s in g["sessions"]})
    present, absent = sum(r["present"] for r in rows), sum(r["absent"] for r in rows)
    total = {"label": "Total", "sessions": sessions, "present": present, "absent": absent,
             "present_percent": _pct(present, present + absent), "absent_percent": _pct(absent, present + absent)}
    return {"type": "attendance", "scope": scope, "period_start": start.isoformat(), "period_end": end.isoformat(),
            "row_label": "Student" if scope == "class" else "Class", "rows": rows, "total": total, "empty": not rows}


def _day(value: datetime | None) -> date | None:
    if value is None:
        return None
    return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).date()


def revenue_report(db: Session, admin: User, today: date, scope: str, class_id, student_user_id, start: date,
                   end: date) -> dict:
    """Billed = invoices issued in the period (total with tax); collected = invoices paid in the period; outstanding
    = billed in the period and not paid yet (`overdue` is the part past its due date). A class is the fee's class."""
    cls, student = _scope(db, admin, scope, class_id, student_user_id)
    query = (select(Invoice, FeeStructure.class_id, Class.name, User.full_name)
             .join(FeeStructure, FeeStructure.id == Invoice.fee_structure_id)
             .join(User, User.id == Invoice.student_user_id)
             .outerjoin(Class, Class.id == FeeStructure.class_id)
             .where(Invoice.academy_id == admin.academy_id))
    if cls is not None:
        query = query.where(FeeStructure.class_id == cls.id)
    if student is not None:
        query = query.where(Invoice.student_user_id == student.id)
    groups: dict = {}
    for invoice, fee_class_id, class_name, student_name in db.execute(query):
        issued, paid = _day(invoice.created_at), _day(invoice.paid_at)
        billed_in = start <= issued <= end
        paid_in = paid is not None and start <= paid <= end
        if not (billed_in or paid_in):
            continue
        key, label = ((invoice.student_user_id, student_name) if scope == "class"
                      else (fee_class_id, class_name or ACADEMY_WIDE))
        g = groups.setdefault(key, {"label": label, "invoices": 0, "billed": Decimal(0), "paid_invoices": 0,
                                    "collected": Decimal(0), "outstanding": Decimal(0), "overdue": Decimal(0)})
        if billed_in:
            g["invoices"] += 1
            g["billed"] += invoice.total
            if invoice.paid_at is None:
                g["outstanding"] += invoice.total
                if invoice_status(invoice.paid_at, invoice.due_date, today) == "overdue":
                    g["overdue"] += invoice.total
        if paid_in:
            g["paid_invoices"] += 1
            g["collected"] += invoice.total
    rows = []
    for g in sorted(groups.values(), key=lambda g: g["label"].lower()):
        rows.append({**g, **{k: str(money(g[k])) for k in ("billed", "collected", "outstanding", "overdue")}})
    sums = {k: sum((Decimal(r[k]) for r in rows), Decimal(0)) for k in ("billed", "collected", "outstanding", "overdue")}
    total = {"label": "Total", "invoices": sum(r["invoices"] for r in rows),
             "paid_invoices": sum(r["paid_invoices"] for r in rows), **{k: str(money(v)) for k, v in sums.items()}}
    return {"type": "revenue", "scope": scope, "period_start": start.isoformat(), "period_end": end.isoformat(),
            "row_label": "Student" if scope == "class" else "Class", "currency": admin.academy.currency,
            "rows": rows, "total": total, "empty": not rows}


_COLUMNS = {
    "attendance": [("label", None), ("sessions", "Sessions"), ("present", "Present"), ("present_percent", "Present %"),
                   ("absent", "Absent"), ("absent_percent", "Absent %")],
    "revenue": [("label", None), ("invoices", "Invoices issued"), ("billed", "Billed"), ("paid_invoices", "Invoices paid"),
                ("collected", "Collected"), ("outstanding", "Outstanding"), ("overdue", "Of which overdue")],
}


def _safe(value) -> str:
    """A cell that starts with = + - @ is read as a formula by spreadsheet programs: put a quote in front."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def to_csv(report: dict) -> str:
    """UTF-8 text that starts with the byte order mark: without it Excel reads the file in the Windows code page and
    garbles accented and Urdu names."""
    out = io.StringIO()
    out.write("\ufeff")
    writer = csv.writer(out, lineterminator="\r\n")
    columns = _COLUMNS[report["type"]]
    header = [report["row_label"] if name is None else name for _, name in columns]
    meta = ["Report", report["type"].title(), "Scope", report["scope"], "From", report["period_start"],
            "To", report["period_end"]]
    if report["type"] == "revenue":
        meta += ["Currency", report["currency"]]
    writer.writerow(meta)
    writer.writerow(header)
    for row in report["rows"] + [report["total"]]:
        writer.writerow([_safe(row.get(key)) for key, _ in columns])
    return out.getvalue()
