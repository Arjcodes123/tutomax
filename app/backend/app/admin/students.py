"""Screen 21 (student detail and history) and leaving the academy (S2-09, FR-2.8, FR-3.5, contract 12.4 and 12.5).

Read side: everything comes from the same functions the student's own pages use, so the admin and the student see the
same numbers. Write side: `release` is the safe version of "transfer to another academy" inside one email, one academy.
"""
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.enrollment.service import list_enrollments
from app.grades.history import grade_history
from app.models import Attendance, Class, ClassSession, Enrollment, Role, User
from app.payments.service import list_invoices
from app.student.service import _history, _latest_grade, _percent

HISTORY_LIMIT = 300


def _student(db: Session, admin: User, student_id: int) -> User:
    student = db.get(User, student_id)
    if student is None or student.academy_id != admin.academy_id or student.role != Role.STUDENT:
        raise ApiError(404, "not_found", "We could not find that student.")
    return student


def detail(db: Session, admin: User, student_id: int, today: date) -> dict:
    student = _student(db, admin, student_id)
    history = _history(db, student, today)
    present = sum(1 for h in history if h["status"] == "present")
    fees = list_invoices(db, student, today, None)
    enrollments = list_enrollments(db, admin, None, student.id)
    return {
        "student": {"id": student.id, "full_name": student.full_name, "email": student.email,
                    "is_active": student.is_active},
        "status": "Account off" if not student.is_active else "Active" if any(e["status"] == "Active" for e in enrollments) else
                  ("Upcoming" if any(e["status"] == "Upcoming" for e in enrollments) else
                   ("Ended" if enrollments else "Not enrolled")),
        "attendance": {"present": present, "absent": len(history) - present,
                       "percent": _percent(present, len(history))},
        "history": history[:HISTORY_LIMIT],
        "history_truncated": len(history) > HISTORY_LIMIT,
        "enrollments": enrollments,
        "latest_grade": _latest_grade(db, student),
        "grades": grade_history(db, student)["grades"],
        "invoices": {"currency": fees["currency"], "amount_owed": fees["amount_owed"], "list": fees["invoices"]},
    }


def release(db: Session, admin: User, student_id: int, leave_date: date, today: date) -> dict:
    """The student leaves this academy on `leave_date`. Open enrollments end on that day, the account is switched off
    (it can no longer sign in), nothing is deleted: attendance, grades and invoices stay with this academy (FR-2.7).
    Joining another academy is a new invitation to a different email address (one email, one academy)."""
    student = _student(db, admin, student_id)
    if not student.is_active:
        raise ApiError(409, "student_inactive", "This student's account is already switched off.")
    rows = list(db.scalars(select(Enrollment).join(Class, Class.id == Enrollment.class_id)
                           .where(Enrollment.student_user_id == student.id, Class.academy_id == admin.academy_id)))
    floor = max([e.start_date for e in rows], default=None)
    last_mark = db.scalar(select(func.max(ClassSession.session_date)).join(Attendance, Attendance.session_id == ClassSession.id)
                          .where(Attendance.student_user_id == student.id))
    earliest = max([d for d in (floor, last_mark) if d is not None], default=None)
    if earliest is not None and leave_date < earliest:
        raise ApiError(422, "validation_error", "Please check the highlighted fields.",
                       fields={"leave_date": f"Use {earliest.isoformat()} or later (the last start date or recorded attendance)."})
    ended = 0
    for e in rows:
        if e.end_date is None or e.end_date > leave_date:
            e.end_date = leave_date
            ended += 1
    owed = list_invoices(db, student, today, None)
    student.is_active = False
    db.commit()
    return {"student_id": student.id, "leave_date": leave_date.isoformat(), "enrollments_ended": ended,
            "amount_owed": owed["amount_owed"], "currency": owed["currency"]}
