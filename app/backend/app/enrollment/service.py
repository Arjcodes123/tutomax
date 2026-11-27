"""Enrollment rules (contract 12.4). Every lookup is filtered by the admin's academy: another academy's id and an
unknown id are the same 404. All dates are inclusive.

Known limit: the overlap check reads then writes. Two different start dates for the same student and class submitted in
the same instant could both pass; the unique constraints only stop identical start dates and double transfers.
"""
from datetime import date, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ApiError
from app.enrollment.schemas import EnrollIn, TransferIn
from app.models import Attendance, Class, ClassSession, Enrollment, Role, User, UserStatus


def _not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"We could not find that {what}.")


def _invalid(field: str, message: str) -> ApiError:
    return ApiError(422, "validation_error", "Please check the highlighted fields.", fields={field: message})


def _class(db: Session, admin: User, class_id: int) -> Class:
    cls = db.get(Class, class_id)
    if cls is None or cls.academy_id != admin.academy_id:
        raise _not_found("class")
    return cls


def _student_query(admin: User):
    """Who may be enrolled: this academy's students who are active, approved and have verified their email."""
    return select(User).where(
        User.academy_id == admin.academy_id, User.role == Role.STUDENT, User.is_active.is_(True),
        User.email_verified.is_(True), User.status == UserStatus.ACTIVE)


def _enrollment(db: Session, admin: User, enrollment_id: int) -> Enrollment:
    row = db.scalar(select(Enrollment).join(Class, Class.id == Enrollment.class_id)
                    .where(Enrollment.id == enrollment_id, Class.academy_id == admin.academy_id)
                    .options(joinedload(Enrollment.class_)))
    if row is None:
        raise _not_found("enrollment")
    return row


def list_students(db: Session, admin: User) -> list[dict]:
    query = _student_query(admin).order_by(func.lower(User.full_name), User.id)
    return [{"id": u.id, "full_name": u.full_name, "email": u.email} for u in db.scalars(query)]


def _status(e: Enrollment, today: date) -> str:
    if e.start_date > today:
        return "Upcoming"
    if e.end_date is not None and e.end_date < today:
        return "Ended"
    return "Active"


def _rows(db: Session, enrollments: list[Enrollment], today: date) -> list[dict]:
    ids = [e.id for e in enrollments]
    marks: dict[tuple[int, str], int] = {}
    moved_to: dict[int, int] = {}
    names: dict[int, str] = {}
    if ids:
        for eid, status, n in db.execute(
                select(Attendance.enrollment_id, Attendance.status, func.count())
                .where(Attendance.enrollment_id.in_(ids))
                .group_by(Attendance.enrollment_id, Attendance.status)):
            marks[eid, status] = n
        moved_to = dict(db.execute(select(Enrollment.transferred_from_id, Enrollment.id)
                                   .where(Enrollment.transferred_from_id.in_(ids))).all())
        names = dict(db.execute(select(User.id, User.full_name)
                                .where(User.id.in_({e.student_user_id for e in enrollments}))).all())
    return [{"id": e.id, "class_id": e.class_id, "class_name": e.class_.name, "subject": e.class_.subject,
             "class_active": e.class_.is_active, "student_user_id": e.student_user_id,
             "student_name": names.get(e.student_user_id, ""), "start_date": e.start_date.isoformat(),
             "end_date": e.end_date.isoformat() if e.end_date else None, "status": _status(e, today),
             "present_count": marks.get((e.id, "present"), 0), "absent_count": marks.get((e.id, "absent"), 0),
             "transferred_from_id": e.transferred_from_id, "transferred_to_id": moved_to.get(e.id)}
            for e in enrollments]


def list_enrollments(db: Session, admin: User, class_id: int | None, student_user_id: int | None) -> list[dict]:
    """By class, then student name, then start date. Deactivated students keep their rows: it is history."""
    query = (select(Enrollment).join(Class, Class.id == Enrollment.class_id)
             .join(User, User.id == Enrollment.student_user_id)
             .where(Class.academy_id == admin.academy_id, User.academy_id == admin.academy_id)
             .options(joinedload(Enrollment.class_))
             .order_by(func.lower(Class.name), Class.id, func.lower(User.full_name), User.id, Enrollment.start_date))
    if class_id is not None:
        _class(db, admin, class_id)
        query = query.where(Enrollment.class_id == class_id)
    if student_user_id is not None:
        student = db.get(User, student_user_id)
        if student is None or student.academy_id != admin.academy_id or student.role != Role.STUDENT:
            raise _not_found("student")
        query = query.where(Enrollment.student_user_id == student_user_id)
    return _rows(db, list(db.scalars(query)), date.today())


def _check_dates(cls: Class, start: date, end: date | None, start_field: str, end_field: str) -> None:
    if end is not None and end < start:
        raise _invalid(end_field, "The end date cannot be before the start date.")
    if start < cls.start_date:
        raise _invalid(start_field, f"{cls.name} starts on {cls.start_date.isoformat()}.")
    if cls.end_date is not None:
        if start > cls.end_date:
            raise _invalid(start_field, f"{cls.name} ends on {cls.end_date.isoformat()}.")
        if end is not None and end > cls.end_date:
            raise _invalid(end_field, f"{cls.name} ends on {cls.end_date.isoformat()}.")


def _require_active(cls: Class) -> None:
    if not cls.is_active:
        raise ApiError(409, "class_inactive", "This class is deactivated. Choose an active class.")


def _overlap() -> ApiError:
    return ApiError(409, "enrollment_overlap", "The student is already enrolled in this class for some of these dates.")


def _require_free(db: Session, class_id: int, student_id: int, start: date, end: date | None) -> None:
    query = select(Enrollment.id).where(
        Enrollment.class_id == class_id, Enrollment.student_user_id == student_id,
        (Enrollment.end_date.is_(None)) | (Enrollment.end_date >= start))
    if end is not None:
        query = query.where(Enrollment.start_date <= end)
    if db.scalar(query.limit(1)) is not None:
        raise _overlap()


def enroll(db: Session, admin: User, data: EnrollIn) -> dict:
    """FR-2.4, 2.5: any start date inside the class dates, so a mid-term start is the normal case."""
    cls = _class(db, admin, data.class_id)
    student = db.scalar(_student_query(admin).where(User.id == data.student_user_id))
    if student is None:
        raise _not_found("student")
    _require_active(cls)
    _check_dates(cls, data.start_date, data.end_date, "start_date", "end_date")
    _require_free(db, cls.id, student.id, data.start_date, data.end_date)
    row = Enrollment(class_=cls, student_user_id=student.id, start_date=data.start_date, end_date=data.end_date)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # the same request twice at once
        db.rollback()
        raise _overlap()
    return _rows(db, [row], date.today())[0]


def transfer(db: Session, admin: User, enrollment_id: int, data: TransferIn) -> dict:
    """FR-2.8, same academy: the old enrollment ends ON the transfer date, the new one starts the next day. Attendance
    already recorded stays on the old enrollment; nothing is moved or deleted. One commit."""
    old = _enrollment(db, admin, enrollment_id)
    new_class = _class(db, admin, data.new_class_id)
    day = data.transfer_date
    if db.scalar(select(Enrollment.id).where(Enrollment.transferred_from_id == old.id)) is not None:
        raise ApiError(409, "already_transferred", "This enrollment was already transferred.")
    if new_class.id == old.class_id:
        raise _invalid("new_class_id", "Choose a different class.")
    if db.scalar(_student_query(admin).where(User.id == old.student_user_id)) is None:
        raise ApiError(409, "student_inactive", "This student's account is not active.")
    _require_active(new_class)
    if day < old.start_date:
        raise _invalid("transfer_date", f"The enrollment only starts on {old.start_date.isoformat()}.")
    if old.end_date is not None and old.end_date < day:
        raise ApiError(409, "enrollment_ended", f"This enrollment already ended on {old.end_date.isoformat()}.")
    later = db.scalar(select(func.max(ClassSession.session_date))
                      .join(Attendance, Attendance.session_id == ClassSession.id)
                      .where(Attendance.enrollment_id == old.id, ClassSession.session_date > day))
    if later is not None:
        raise ApiError(409, "attendance_after_date",
                       f"Attendance is recorded up to {later.isoformat()}. Choose that date or a later one.")
    start = day + timedelta(days=1)
    # The new enrollment keeps the planned end, if there was one after the transfer date, cut to the new class's end.
    end = old.end_date if old.end_date is not None and old.end_date >= start else None
    if end is not None and new_class.end_date is not None:
        end = min(end, new_class.end_date)
    if new_class.end_date is not None and start > new_class.end_date:
        raise _invalid("transfer_date", f"{new_class.name} ends on {new_class.end_date.isoformat()}.")
    if start < new_class.start_date:
        raise _invalid("transfer_date", f"{new_class.name} starts on {new_class.start_date.isoformat()}. "
                                        "Choose a transfer date from the day before that.")
    _require_free(db, new_class.id, old.student_user_id, start, end)

    unchanged = Enrollment.end_date.is_(None) if old.end_date is None else Enrollment.end_date == old.end_date
    claimed = db.execute(update(Enrollment).where(Enrollment.id == old.id, unchanged).values(end_date=day))
    if claimed.rowcount != 1:
        db.rollback()
        raise ApiError(409, "conflict", "This enrollment changed while you were working. Reload and try again.")
    created = Enrollment(class_=new_class, student_user_id=old.student_user_id, start_date=start, end_date=end,
                         transferred_from_id=old.id)
    db.add(created)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "conflict", "This enrollment changed while you were working. Reload and try again.")
    db.refresh(old)
    ended_row, created_row = _rows(db, [old, created], date.today())
    return {"ended": ended_row, "created": created_row}
