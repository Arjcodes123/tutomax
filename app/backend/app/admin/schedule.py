"""Weekly schedule of a class and the sessions it creates (contract 12.3, S2-09, FR-2.3, screen 15).

What a save may touch (history is never rewritten):
- Dates before today: nothing, ever. No back-filling either.
- Today: sessions that exist stay as they are. Today's sessions are created only if the class has none today.
- After today: a session with attendance, and a cancelled one, stays as it is. Every other session is made to match
  the weekly slots: created, given the new end time, or removed.
Sessions are created inside the class dates and at most HORIZON_DAYS ahead; saving again extends them.
"""
from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attendance, Class, ClassSession
from app.models.teacher_models import SESSION_SCHEDULED

HORIZON_DAYS = 364


def sync_sessions(db: Session, cls: Class, today: date) -> dict:
    """Bring the sessions from today on in line with `cls.schedule` and the class dates. Does not commit."""
    last = today + timedelta(days=HORIZON_DAYS)
    if cls.end_date is not None:
        last = min(last, cls.end_date)
    wanted: dict[tuple[date, time], time] = {}
    slots = cls.schedule_slots
    day = max(today, cls.start_date)
    while day <= last:
        for slot in slots:
            if slot["weekday"] == day.weekday():
                wanted[(day, time.fromisoformat(slot["start"]))] = time.fromisoformat(slot["end"])
        day += timedelta(days=1)

    existing = list(db.scalars(select(ClassSession).where(
        ClassSession.class_id == cls.id, ClassSession.session_date >= today)))
    marked = set(db.scalars(select(Attendance.session_id).where(
        Attendance.session_id.in_([s.id for s in existing])))) if existing else set()

    counts = {"created": 0, "updated": 0, "removed": 0, "kept": 0}
    if any(s.session_date == today for s in existing):
        wanted = {key: end for key, end in wanted.items() if key[0] != today}
    obsolete: list[ClassSession] = []
    kept: list[ClassSession] = []
    for s in existing:
        key = (s.session_date, s.start_time)
        if s.session_date == today or s.id in marked or s.status != SESSION_SCHEDULED:
            kept.append(s)
            wanted.pop(key, None)
        elif key in wanted:
            end = wanted.pop(key)
            if s.end_time != end:
                s.end_time = end
                counts["updated"] += 1
        else:
            obsolete.append(s)

    for (day, start), end in sorted(wanted.items()):
        # A new session may not run into one that has to stay on that date.
        if any(k.session_date == day and k.start_time < end and start < k.end_time for k in kept):
            continue
        db.add(ClassSession(class_id=cls.id, session_date=day, start_time=start, end_time=end))
        counts["created"] += 1
    # Insert before deleting, so SQLite cannot hand a removed session's id straight to a new one.
    db.flush()
    for s in obsolete:
        db.delete(s)
    counts["removed"] = len(obsolete)
    counts["kept"] = len(kept)
    return counts


def overlap_errors(slots: list[dict]) -> dict[str, str]:
    """Two slots of one class may not run at the same time. The later row in the list gets the message."""
    errors: dict[str, str] = {}
    for i, slot in enumerate(slots):
        # "HH:MM" text compares in time order.
        if any(o["weekday"] == slot["weekday"] and o["start"] < slot["end"] and slot["start"] < o["end"]
               for o in slots[:i]):
            errors[f"slots.{i}.start"] = "This overlaps another session on the same day."
    return errors


def save_schedule(db: Session, cls: Class, slots: list[dict], today: date) -> dict:
    """Store the slots (sorted by day and time) and sync the sessions in one transaction. Returns the counts."""
    cls.schedule = Class.dump_schedule(sorted(slots, key=lambda s: (s["weekday"], s["start"])))
    counts = sync_sessions(db, cls, today)
    db.commit()
    return counts
