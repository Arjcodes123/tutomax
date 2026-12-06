"""Everything on the student's home page (contract 19, FR-5.2, 5.4, 5.5). Read only.

Every query starts from the signed-in student's own id and academy; nothing comes from the request. Ended enrollments
keep their history; they get no upcoming session after their end date.
"""
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attendance, Class, ClassSession, Enrollment, GradeRecord, Term, User
from app.payments.service import list_invoices

UPCOMING_DAYS = 14  # today included


def _status(e: Enrollment, today: date) -> str:
    if e.start_date > today:
        return "Upcoming"
    if e.end_date is not None and e.end_date < today:
        return "Ended"
    return "Active"


def _percent(present: int, marks: int) -> int | None:
    if marks == 0:
        return None
    return int((Decimal(present) * 100 / Decimal(marks)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _history(db: Session, student: User, today: date) -> list[dict]:
    """Marks on sessions that were not cancelled and are not in the future, newest first (same rule as the reports)."""
    terms = list(db.scalars(select(Term).where(Term.academy_id == student.academy_id)))
    query = (select(Attendance.status, ClassSession.session_date, Class.name)
             .join(ClassSession, ClassSession.id == Attendance.session_id)
             .join(Class, Class.id == ClassSession.class_id)
             .where(Attendance.student_user_id == student.id, Class.academy_id == student.academy_id,
                    ClassSession.status == "scheduled", ClassSession.session_date <= today)
             .order_by(ClassSession.session_date.desc(), ClassSession.start_time.desc(), Attendance.id.desc()))
    return [{"date": day.isoformat(), "class_name": class_name, "status": status,
             "term_name": next((t.name for t in terms if t.contains(day)), None)}
            for status, day, class_name in db.execute(query)]


def _upcoming(db: Session, student: User, enrollments: list[Enrollment], today: date) -> list[dict]:
    query = (select(ClassSession, Class)
             .join(Class, Class.id == ClassSession.class_id)
             .where(Class.id.in_({e.class_id for e in enrollments}), Class.academy_id == student.academy_id,
                    Class.is_active.is_(True), ClassSession.status == "scheduled",
                    ClassSession.session_date >= today,
                    ClassSession.session_date < today + timedelta(days=UPCOMING_DAYS))
             .order_by(ClassSession.session_date, ClassSession.start_time, ClassSession.id))
    return [{"date": s.session_date.isoformat(), "start": s.start_time.strftime("%H:%M"),
             "end": s.end_time.strftime("%H:%M"), "class_name": c.name, "room": c.room}
            for s, c in db.execute(query)
            # The date decides, not today's status: an enrollment that ends next week covers this week only.
            if any(e.class_id == c.id and e.is_active_on(s.session_date) for e in enrollments)]


def _latest_grade(db: Session, student: User) -> dict | None:
    row = db.execute(
        select(GradeRecord.score, Class.name, Term.name)
        .join(Enrollment, Enrollment.id == GradeRecord.enrollment_id)
        .join(Class, Class.id == Enrollment.class_id)
        .join(Term, Term.id == GradeRecord.term_id)
        .where(Enrollment.student_user_id == student.id, Class.academy_id == student.academy_id,
               Term.academy_id == student.academy_id)
        .order_by(GradeRecord.id.desc()).limit(1)).first()
    if row is None:
        return None
    score, class_name, term_name = row
    return {"score": float(score), "class_name": class_name, "term_name": term_name}


def dashboard(db: Session, student: User, today: date) -> dict:
    rows = db.execute(select(Enrollment, Class).join(Class, Class.id == Enrollment.class_id)
                      .where(Enrollment.student_user_id == student.id, Class.academy_id == student.academy_id)
                      .order_by(Enrollment.start_date.desc(), Enrollment.id.desc())).all()
    enrollments = [e for e, _ in rows]
    history = _history(db, student, today)
    present = sum(1 for h in history if h["status"] == "present")
    fees = list_invoices(db, student, today, None)  # the same numbers as the Fees page
    return {
        "student": {"id": student.id, "full_name": student.full_name},
        "attendance": {"present": present, "absent": len(history) - present,
                       "percent": _percent(present, len(history))},
        "history": history,
        "upcoming": _upcoming(db, student, enrollments, today),
        "amount_due": {"amount": fees["amount_owed"], "currency": fees["currency"],
                       "unpaid_invoices": sum(1 for i in fees["invoices"] if i["payable"])},
        "latest_grade": _latest_grade(db, student),
        "enrollments": [{"id": e.id, "class_name": c.name, "subject": c.subject,
                         "start_date": e.start_date.isoformat(),
                         "end_date": e.end_date.isoformat() if e.end_date else None,
                         "status": _status(e, today)} for e, c in rows],
    }
