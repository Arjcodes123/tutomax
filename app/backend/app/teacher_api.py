"""Tutor API (S1-13). Owner: Qurat ul Ain. Contract section 6, mounted under /api/tutor.

Rules (acceptance criterion 3):
- tutor role only (other roles get 403 forbidden);
- every query is filtered by the logged-in tutor's id AND academy_id, never by request parameters;
- a session of another tutor in the same academy -> 403 forbidden (Access Denied screen);
- cancelled sessions stay on the schedule (status "cancelled") but are not counted in the dashboard;
- sessions of an inactive class are hidden from the schedule and counts (detail still opens, class_active=false);
- a session of another academy, or one that does not exist -> 404 not_found (existence not leaked).
"""
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import get_settings
from app.core.timezone import today_for
from app.core.errors import ApiError
from app.invites.security import iso
from app.deps import get_db, require_roles
from app.models import (Attendance, AttendanceHistory, Class, ClassSession, Enrollment, Role,
                        User)

router = APIRouter(prefix="/tutor", tags=["tutor"])

# Date parameters are bounded so date arithmetic can never overflow (year 9999 gave a 500, Abdul Rehman Javaid's review).
MIN_DATE, MAX_DATE = date(2000, 1, 1), date(2100, 12, 31)
SessionId = Path(ge=1, le=2**31 - 1)


def _today(asked: date | None, db: Session | None = None, user: User | None = None) -> date:
    """The `?today=` demo clock is honoured only when TUTOMAX_DEMO_MODE=1 (dev.cmd sets it). Otherwise it is ignored,
    so nobody can use it to mark a future session in production (Javeria's and Abdul Rehman Javaid's review, Day 6)."""
    if asked is not None and get_settings().demo_mode:
        return asked
    return today_for(db, user) if db is not None and user is not None else date.today()  # the academy's date (S2-23)


def _hhmm(t: time) -> str:
    return t.strftime("%H:%M")


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def enrollment_status(e: Enrollment, on: date) -> str:
    if e.start_date > on:
        return "Upcoming"
    if e.end_date is not None and e.end_date < on:
        return "Ended"
    return "Active"


def _my_classes_query(user: User):
    return select(Class).where(Class.tutor_user_id == user.id, Class.academy_id == user.academy_id)


def _active_count(cls: Class, on: date) -> int:
    return sum(1 for e in cls.enrollments if e.is_active_on(on))


def _session_row(s: ClassSession) -> dict:
    c = s.class_
    return {"id": s.id, "class_id": c.id, "class_name": c.name, "subject": c.subject,
            "date": s.session_date.isoformat(), "start_time": _hhmm(s.start_time),
            "end_time": _hhmm(s.end_time), "room": c.room, "status": s.status,
            "student_count": _active_count(c, s.session_date)}


def _sessions_between(db: Session, user: User, first: date, last: date) -> list[ClassSession]:
    q = (select(ClassSession).join(Class, Class.id == ClassSession.class_id)
         .where(Class.tutor_user_id == user.id, Class.academy_id == user.academy_id,
                Class.is_active.is_(True),  # a deactivated class drops off the schedule and the counts
                ClassSession.session_date >= first, ClassSession.session_date <= last)
         .options(joinedload(ClassSession.class_).selectinload(Class.enrollments))
         .order_by(ClassSession.session_date, ClassSession.start_time))
    return list(db.scalars(q).unique())


@router.get("/schedule")
def schedule(week_start: date | None = Query(None, ge=MIN_DATE, le=MAX_DATE), user: User = Depends(require_roles(Role.TUTOR)),
             db: Session = Depends(get_db)):
    """Sessions of this tutor's classes for the week containing `week_start` (default: this week)."""
    start = monday_of(week_start or today_for(db, user))
    end = start + timedelta(days=6)
    return {"week_start": start.isoformat(), "week_end": end.isoformat(),
            "tutor": {"id": user.id, "name": user.full_name},
            "sessions": [_session_row(s) for s in _sessions_between(db, user, start, end)]}


def _owned_session(db: Session, user: User, session_id: int) -> ClassSession:
    """Other academy or missing -> 404 (existence not leaked); same academy, other tutor -> 403 (FR-3.3)."""
    s = db.scalar(select(ClassSession).where(ClassSession.id == session_id)
                  .options(joinedload(ClassSession.class_).selectinload(Class.enrollments)))
    if s is None or s.class_.academy_id != user.academy_id:
        raise ApiError(404, "not_found", "We could not find that session.")
    if s.class_.tutor_user_id != user.id:
        raise ApiError(403, "forbidden", "You do not have access to this page.")
    return s


@router.get("/sessions/{session_id}")
def session_detail(session_id: int = SessionId, user: User = Depends(require_roles(Role.TUTOR)),
                   db: Session = Depends(get_db)):
    s = _owned_session(db, user, session_id)
    # Defence in depth: only students of the tutor's own academy are ever shown; an enrollment whose
    # student is missing or from another academy is skipped, never a KeyError or a leak.
    students = {u.id: u for u in db.scalars(
        select(User).where(User.id.in_([e.student_user_id for e in s.class_.enrollments]),
                           User.academy_id == user.academy_id))}
    roster = []
    for e in sorted((e for e in s.class_.enrollments if e.student_user_id in students),
                    key=lambda e: students[e.student_user_id].full_name):
        roster.append({"enrollment_id": e.id, "student_id": e.student_user_id,
                       "name": students[e.student_user_id].full_name,
                       "enrollment_status": enrollment_status(e, s.session_date),
                       "start_date": e.start_date.isoformat(),
                       "end_date": e.end_date.isoformat() if e.end_date else None})
    row = _session_row(s)
    row.pop("student_count")
    # Detail stays reachable for an inactive class (history), but says so; cancelled shows in `status`.
    return {**row, "class_active": s.class_.is_active, "roster": roster}


@router.get("/dashboard")
def dashboard(today: date | None = Query(None, ge=MIN_DATE, le=MAX_DATE), user: User = Depends(require_roles(Role.TUTOR)),
              db: Session = Depends(get_db)):
    """Summary tiles. `today` is a demo parameter, honoured only in demo mode; otherwise the server date is used."""
    today = _today(today, db, user)
    monday = monday_of(today)
    week = _sessions_between(db, user, monday, monday + timedelta(days=6))
    classes = list(db.scalars(_my_classes_query(user).where(Class.is_active.is_(True))
                              .options(selectinload(Class.enrollments))))
    students = {e.student_user_id for c in classes for e in c.enrollments if e.is_active_on(today)}
    week = [s for s in week if s.status == "scheduled"]  # a cancelled session is not happening
    today_sessions = [s for s in week if s.session_date == today]
    upcoming = [s for s in _sessions_between(db, user, today, today + timedelta(days=14))
                if s.status == "scheduled"]
    nxt = upcoming[0] if upcoming else None
    return {"date": today.isoformat(), "tutor_name": user.full_name,
            "sessions_today": len(today_sessions), "sessions_this_week": len(week),
            "active_classes": len(classes), "active_students": len(students),
            "next_session": None if nxt is None else {
                "id": nxt.id, "class_name": nxt.class_.name, "date": nxt.session_date.isoformat(),
                "start_time": _hhmm(nxt.start_time), "room": nxt.class_.room}}



# ---------------------------------------------------------------- attendance (S1-17, FR-3.1, 3.3, 3.4)
# Same ownership rule as the session detail: other tutor -> 403, other academy / missing -> 404.
# One submission must cover every student who is Active on the session date (screen 35 "Submit Attendance").
# Marks can be corrected later; every first mark and every change is also appended to attendance_history.

class MarkIn(BaseModel):
    student_id: StrictInt = Field(ge=1, le=2**31 - 1)
    status: Literal["present", "absent"]
    # What the page showed when it was loaded (null = not marked yet). Optional: when it is sent and the stored mark is
    # something else (another window or another person changed it meanwhile) the save is refused, see put_attendance.
    was: Literal["present", "absent"] | None = None


class AttendanceIn(BaseModel):
    records: list[MarkIn] = Field(min_length=1, max_length=500)


def _active_roster(s: ClassSession, db: Session) -> dict[int, tuple[User, Enrollment]]:
    """student id -> (user, enrollment) for students Active on the session date, same academy only."""
    active = {e.student_user_id: e for e in s.class_.enrollments if e.is_active_on(s.session_date)}
    users = db.scalars(select(User).where(User.id.in_(active), User.academy_id == s.class_.academy_id))
    # PO rule (Day 8): a student whose account is switched off is not on the sheet, unless a mark for this session
    # was already saved (then the row stays, so history is never hidden and a saved sheet can still be corrected).
    marked = set(db.scalars(select(Attendance.student_user_id).where(Attendance.session_id == s.id)))
    return {u.id: (u, active[u.id]) for u in users if u.is_active or u.id in marked}


def _attendance_view(db: Session, s: ClassSession) -> dict:
    roster = _active_roster(s, db)
    marks = {a.student_user_id: a for a in db.scalars(select(Attendance).where(Attendance.session_id == s.id))}
    rows = []
    for sid, (u, _e) in sorted(roster.items(), key=lambda kv: kv[1][0].full_name):
        m = marks.get(sid)
        rows.append({"student_id": sid, "name": u.full_name, "status": m.status if m else None})
    present = sum(1 for r in rows if r["status"] == "present")
    absent = sum(1 for r in rows if r["status"] == "absent")
    return {"session_id": s.id, "class_name": s.class_.name, "date": s.session_date.isoformat(),
            "start_time": _hhmm(s.start_time), "status": s.status, "class_active": s.class_.is_active,
            "submitted": bool(rows) and present + absent == len(rows),
            "present": present, "absent": absent, "total": len(rows), "records": rows}


@router.get("/sessions/{session_id}/attendance")
def get_attendance(session_id: int = SessionId, user: User = Depends(require_roles(Role.TUTOR)),
                   db: Session = Depends(get_db)):
    """Roster of students Active on the session date with their current mark (`status` null = not marked)."""
    return _attendance_view(db, _owned_session(db, user, session_id))


@router.put("/sessions/{session_id}/attendance")
def put_attendance(body: AttendanceIn, session_id: int = SessionId,
                   today: date | None = Query(None, ge=MIN_DATE, le=MAX_DATE),
                   user: User = Depends(require_roles(Role.TUTOR)), db: Session = Depends(get_db)):
    """Submit (or correct) attendance for the whole roster. `today` is a demo parameter (demo mode only), as on the dashboard."""
    s = _owned_session(db, user, session_id)
    if s.status != "scheduled":
        raise ApiError(409, "session_cancelled", "This session was cancelled, so attendance cannot be taken.")
    if not s.class_.is_active:
        raise ApiError(409, "class_inactive", "This class is no longer active.")
    if s.session_date > _today(today, db, user):
        raise ApiError(409, "session_in_future", "This session has not happened yet.")
    roster = _active_roster(s, db)
    given: dict[int, str] = {}
    for r in body.records:
        if r.student_id in given:
            raise ApiError(422, "validation_error", "A student appears twice.",
                           fields={"records": f"student {r.student_id} appears twice"})
        given[r.student_id] = r.status
    unknown = sorted(set(given) - set(roster))
    if unknown:
        raise ApiError(422, "invalid_student", "Some students are not in this session's roster.",
                       fields={"records": "not on the roster: " + ", ".join(map(str, unknown))})
    missing = sorted(set(roster) - set(given))
    if missing:
        raise ApiError(422, "incomplete", "Please mark every student before submitting.",
                       fields={"records": "not marked: " + ", ".join(roster[m][0].full_name for m in missing)})
    now = datetime.now(timezone.utc)
    existing = {a.student_user_id: a for a in db.scalars(select(Attendance).where(Attendance.session_id == s.id))}
    # Two windows (S2-23): a page that says what it saw (`was`) must not overwrite a different mark it never saw.
    stale = [roster[r.student_id][0].full_name for r in body.records
             if "was" in r.model_fields_set and (existing[r.student_id].status if r.student_id in existing else None) != r.was
             and (existing[r.student_id].status if r.student_id in existing else None) != r.status]
    if stale:
        raise ApiError(409, "attendance_changed",
                       "These marks were changed in another window or by someone else: " + ", ".join(stale)
                       + ". Reload the page to see the latest marks, then submit again.",
                       fields={"records": "changed meanwhile: " + ", ".join(stale)})
    for sid, status in given.items():
        cur = existing.get(sid)
        if cur is not None and cur.status == status:
            continue  # unchanged: no new history row
        db.add(AttendanceHistory(session_id=s.id, student_user_id=sid, status=status,
                                 previous_status=cur.status if cur else None,
                                 changed_by_user_id=user.id, changed_at=now))
        if cur is None:
            db.add(Attendance(session_id=s.id, student_user_id=sid, enrollment_id=roster[sid][1].id,
                              status=status, marked_by_user_id=user.id))
        else:
            cur.status, cur.marked_by_user_id = status, user.id
    try:
        db.commit()
    except IntegrityError:  # two submissions racing for the same new rows
        db.rollback()
        raise ApiError(409, "conflict", "Attendance was changed at the same time. Please reload and try again.")
    return _attendance_view(db, s)


@router.get("/sessions/{session_id}/attendance/history")
def attendance_history(session_id: int = SessionId, user: User = Depends(require_roles(Role.TUTOR)),
                       db: Session = Depends(get_db)):
    """Every first mark and change for this session, newest first (FR-3.4)."""
    s = _owned_session(db, user, session_id)
    rows = list(db.scalars(select(AttendanceHistory).where(AttendanceHistory.session_id == s.id)
                           .order_by(AttendanceHistory.changed_at.desc(), AttendanceHistory.id.desc())))
    ids = {r.student_user_id for r in rows} | {r.changed_by_user_id for r in rows}
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(ids)))}
    return {"session_id": s.id,
            "history": [{"student_id": r.student_user_id, "name": names.get(r.student_user_id),
                         "status": r.status, "previous_status": r.previous_status,
                         "changed_by": names.get(r.changed_by_user_id),
                         "changed_at": iso(r.changed_at)} for r in rows]}
