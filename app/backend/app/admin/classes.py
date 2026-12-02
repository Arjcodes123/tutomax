"""Academy Admin: classes and tutor assignment (contract 12.3, S2-09, FR-2.1, 2.3, screens 12 to 14).

Every lookup is filtered by the admin's academy: another academy's id and an unknown id are the same 404.
Tutor subjects (FR-2.2) are here too; the sessions a schedule creates are in `schedule.py`.
"""
from datetime import date

from sqlalchemy import delete, distinct, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.admin.schedule import overlap_errors, save_schedule, sync_sessions
from app.admin.schemas import ClassIn, ScheduleIn
from app.core.errors import ApiError
from app.models import Attendance, Class, ClassSession, Enrollment, Role, TutorSubject, User, UserStatus
from app.models.teacher_models import SESSION_SCHEDULED


def _not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"We could not find that {what}.")


def _invalid(field: str, message: str) -> ApiError:
    return ApiError(422, "validation_error", "Please check the highlighted fields.", fields={field: message})


def _code_taken() -> ApiError:
    message = "Another class in your academy already uses this code."
    return ApiError(409, "class_code_exists", message, fields={"code": message})


def _require_active(cls: Class) -> None:
    if not cls.is_active:
        raise ApiError(409, "class_inactive", "This class is deactivated and can no longer be changed.")


def _tutor_query(admin: User):
    """Who may be assigned: this academy's tutors who are active, approved and have verified their email."""
    return select(User).where(
        User.academy_id == admin.academy_id, User.role == Role.TUTOR, User.is_active.is_(True),
        User.email_verified.is_(True), User.status == UserStatus.ACTIVE)


def _assignable(db: Session, admin: User, tutor_id: int) -> User:
    tutor = db.scalar(_tutor_query(admin).where(User.id == tutor_id))
    if tutor is None:
        raise _not_found("tutor")
    return tutor


def _tutor_rows(db: Session, tutors: list[User]) -> list[dict]:
    subjects: dict[int, list[str]] = {}
    if tutors:
        for tutor_id, name in db.execute(select(TutorSubject.tutor_user_id, TutorSubject.name)
                                         .where(TutorSubject.tutor_user_id.in_([u.id for u in tutors]))):
            subjects.setdefault(tutor_id, []).append(name)
    return [{"id": u.id, "full_name": u.full_name, "email": u.email,
             "subjects": sorted(subjects.get(u.id, []), key=str.casefold), "linkedin_url": u.linkedin_url}
            for u in tutors]


def list_tutors(db: Session, admin: User) -> list[dict]:
    query = _tutor_query(admin).order_by(func.lower(User.full_name), User.id)
    return _tutor_rows(db, list(db.scalars(query)))


def set_subjects(db: Session, admin: User, tutor_id: int, names: list[str]) -> dict:
    """FR-2.2. Replaces the tutor's list. Subjects describe the tutor; they do not limit class assignment."""
    tutor = _assignable(db, admin, tutor_id)
    db.execute(delete(TutorSubject).where(TutorSubject.tutor_user_id == tutor.id))
    db.add_all(TutorSubject(tutor_user_id=tutor.id, name=name) for name in names)
    try:
        db.commit()
    except IntegrityError:  # two saves at once
        db.rollback()
        raise ApiError(409, "conflict", "These subjects were changed at the same time. Please try again.")
    return _tutor_rows(db, [tutor])[0]


def _find(db: Session, admin: User, class_id: int) -> Class:
    cls = db.get(Class, class_id)
    if cls is None or cls.academy_id != admin.academy_id:
        raise _not_found("class")
    return cls


def _rows(db: Session, admin: User, classes: list[Class], today: date) -> list[dict]:
    enrolled: dict[int, int] = {}
    names: dict[int, str] = {}
    if classes:
        enrolled = dict(db.execute(
            select(Enrollment.class_id, func.count(distinct(Enrollment.student_user_id)))
            .join(User, User.id == Enrollment.student_user_id)
            .where(Enrollment.class_id.in_([c.id for c in classes]), User.academy_id == admin.academy_id,
                   Enrollment.start_date <= today,
                   or_(Enrollment.end_date.is_(None), Enrollment.end_date >= today))
            .group_by(Enrollment.class_id)).all())
        names = dict(db.execute(select(User.id, User.full_name).where(
            User.id.in_({c.tutor_user_id for c in classes}), User.academy_id == admin.academy_id)).all())
    return [{"id": c.id, "name": c.name, "subject": c.subject, "code": c.code, "room": c.room,
             "start_date": c.start_date.isoformat(), "end_date": c.end_date.isoformat() if c.end_date else None,
             "is_active": c.is_active,
             "tutor": {"id": c.tutor_user_id, "full_name": names.get(c.tutor_user_id, "")},
             "schedule": c.schedule_slots, "enrolled_count": enrolled.get(c.id, 0)}
            for c in classes]


def _row(db: Session, admin: User, cls: Class) -> dict:
    return _rows(db, admin, [cls], date.today())[0]


def list_classes(db: Session, admin: User) -> list[dict]:
    """Active and deactivated classes, by name."""
    query = select(Class).where(Class.academy_id == admin.academy_id).order_by(func.lower(Class.name), Class.id)
    classes = list(db.scalars(query))
    return _rows(db, admin, classes, date.today())


def get_class(db: Session, admin: User, class_id: int) -> dict:
    return _row(db, admin, _find(db, admin, class_id))


def _check_order(data: ClassIn) -> None:
    if data.end_date is not None and data.end_date < data.start_date:
        raise _invalid("end_date", "The end date cannot be before the start date.")


def _require_code_free(db: Session, admin: User, code: str, own_id: int | None = None) -> None:
    """Codes are compared without regard to capitals, so MATH-1 and math-1 cannot both exist."""
    query = select(Class.id, Class.code).where(Class.academy_id == admin.academy_id)
    if any(other.casefold() == code.casefold() and cid != own_id for cid, other in db.execute(query)):
        raise _code_taken()


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:  # the same code saved twice at once
        db.rollback()
        raise _code_taken()


def create_class(db: Session, admin: User, data: ClassIn) -> dict:
    tutor = _assignable(db, admin, data.tutor_user_id)
    _check_order(data)
    _require_code_free(db, admin, data.code)
    cls = Class(academy_id=admin.academy_id, tutor_user_id=tutor.id, name=data.name, subject=data.subject,
                code=data.code, room=data.room, start_date=data.start_date, end_date=data.end_date)
    db.add(cls)
    _commit(db)
    return _row(db, admin, cls)


def _check_dates_keep_history(db: Session, cls: Class, data: ClassIn, today: date) -> None:
    """New class dates must still contain every enrollment (12.4) and every session that is history. Only a changed
    date is checked, so an old record outside the dates never blocks an unrelated edit. With a weekly schedule, an
    unmarked scheduled session after today is not history: it follows the new dates (`sync_sessions`)."""
    history = [ClassSession.class_id == cls.id]
    if cls.schedule_slots:
        history.append(or_(ClassSession.session_date <= today, ClassSession.status != SESSION_SCHEDULED,
                           ClassSession.id.in_(select(Attendance.session_id))))
    if data.start_date > cls.start_date:
        first = [db.scalar(select(func.min(Enrollment.start_date)).where(Enrollment.class_id == cls.id)),
                 db.scalar(select(func.min(ClassSession.session_date)).where(*history))]
        first = min((d for d in first if d), default=None)
        if first is not None and data.start_date > first:
            raise _invalid("start_date", f"This class already has an enrollment or a session on {first.isoformat()}.")
    if data.end_date is not None and (cls.end_date is None or data.end_date < cls.end_date):
        last = [db.scalar(select(func.max(Enrollment.start_date)).where(Enrollment.class_id == cls.id)),
                db.scalar(select(func.max(Enrollment.end_date)).where(Enrollment.class_id == cls.id)),
                db.scalar(select(func.max(ClassSession.session_date)).where(*history))]
        last = max((d for d in last if d), default=None)
        if last is not None and data.end_date < last:
            raise _invalid("end_date", f"This class already has an enrollment or a session on {last.isoformat()}.")


def update_class(db: Session, admin: User, class_id: int, data: ClassIn) -> dict:
    cls = _find(db, admin, class_id)
    _require_active(cls)
    # Keeping the current tutor is always allowed, also after that account was deactivated.
    if data.tutor_user_id != cls.tutor_user_id:
        _assignable(db, admin, data.tutor_user_id)
    _check_order(data)
    _require_code_free(db, admin, data.code, own_id=cls.id)
    today = date.today()
    _check_dates_keep_history(db, cls, data, today)
    dates_changed = (data.start_date, data.end_date) != (cls.start_date, cls.end_date)
    for field in ("name", "subject", "code", "room", "start_date", "end_date", "tutor_user_id"):
        setattr(cls, field, getattr(data, field))
    try:
        if dates_changed and cls.schedule_slots:
            sync_sessions(db, cls, today)  # flushes, so a code saved twice at once can already fail here
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _code_taken()
    return _row(db, admin, cls)


def assign_tutor(db: Session, admin: User, class_id: int, tutor_id: int) -> dict:
    """FR-2.3. Past sessions and attendance stay with the class; each mark still records who made it."""
    cls = _find(db, admin, class_id)
    _require_active(cls)
    if tutor_id != cls.tutor_user_id:
        cls.tutor_user_id = _assignable(db, admin, tutor_id).id
        db.commit()
    return _row(db, admin, cls)


def set_schedule(db: Session, admin: User, class_id: int, data: ScheduleIn) -> dict:
    """FR-2.3. The class object plus `sessions_changed`: how many sessions were created, updated, removed, kept."""
    cls = _find(db, admin, class_id)
    _require_active(cls)
    slots = [s.model_dump() for s in data.slots]
    errors = overlap_errors(slots)
    if errors:
        raise ApiError(422, "validation_error", "Please check the highlighted fields.", fields=errors)
    try:
        counts = save_schedule(db, cls, slots, date.today())
    except IntegrityError:  # two saves at once
        db.rollback()
        raise ApiError(409, "conflict", "This schedule was changed at the same time. Please try again.")
    return {**_row(db, admin, cls), "sessions_changed": counts}


def deactivate_class(db: Session, admin: User, class_id: int) -> dict:
    """Nothing is deleted. Asking twice gives the same answer."""
    cls = _find(db, admin, class_id)
    if cls.is_active:
        cls.is_active = False
        db.commit()
    return _row(db, admin, cls)
