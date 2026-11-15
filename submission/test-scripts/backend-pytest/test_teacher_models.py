from datetime import date, time

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Academy, Class, ClassSession, Enrollment, Role, User


def _setup(db):
    a = Academy(name="A")
    db.add(a)
    db.flush()
    t = User(academy_id=a.id, email="t@x.com", full_name="T", role=Role.TUTOR)
    s = User(academy_id=a.id, email="s@x.com", full_name="S", role=Role.STUDENT)
    db.add_all([t, s])
    db.flush()
    c = Class(academy_id=a.id, tutor_user_id=t.id, name="Math 1", subject="Math", code="M1",
              start_date=date(2026, 11, 1),
              schedule=Class.dump_schedule([{"weekday": 0, "start": "09:00", "end": "10:00"}]))
    db.add(c)
    db.flush()
    return a, t, s, c


def test_class_roundtrip_and_schedule(db_session):
    _, t, _, _ = _setup(db_session)
    db_session.commit()
    got = db_session.scalar(select(Class))
    assert got.tutor_user_id == t.id and got.is_active is True
    assert got.schedule_slots[0]["weekday"] == 0


def test_class_code_unique_per_academy(db_session):
    a, t, _, _ = _setup(db_session)
    db_session.add(Class(academy_id=a.id, tutor_user_id=t.id, name="X", subject="X", code="M1",
                         start_date=date(2026, 11, 1)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_class_end_before_start_rejected(db_session):
    a, t, _, _ = _setup(db_session)
    db_session.add(Class(academy_id=a.id, tutor_user_id=t.id, name="X", subject="X", code="M2",
                         start_date=date(2026, 11, 5), end_date=date(2026, 11, 1)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_session_defaults_and_unique_slot(db_session):
    _, _, _, c = _setup(db_session)
    db_session.add(ClassSession(class_id=c.id, session_date=date(2026, 11, 3),
                                start_time=time(9), end_time=time(10)))
    db_session.commit()
    assert db_session.scalar(select(ClassSession)).status == "scheduled"
    db_session.add(ClassSession(class_id=c.id, session_date=date(2026, 11, 3),
                                start_time=time(9), end_time=time(10)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_session_end_after_start(db_session):
    _, _, _, c = _setup(db_session)
    db_session.add(ClassSession(class_id=c.id, session_date=date(2026, 11, 3),
                                start_time=time(10), end_time=time(9)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_session_status_values(db_session):
    _, _, _, c = _setup(db_session)
    db_session.add(ClassSession(class_id=c.id, session_date=date(2026, 11, 3),
                                start_time=time(9), end_time=time(10), status="weird"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_enrollment_unique_and_active_derivation(db_session):
    _, _, s, c = _setup(db_session)
    e = Enrollment(class_id=c.id, student_user_id=s.id, start_date=date(2026, 11, 1),
                   end_date=date(2026, 11, 10))
    db_session.add(e)
    db_session.commit()
    assert e.is_active_on(date(2026, 11, 5))
    assert not e.is_active_on(date(2026, 11, 11))
    assert not e.is_active_on(date(2026, 10, 31))
    db_session.add(Enrollment(class_id=c.id, student_user_id=s.id, start_date=date(2026, 11, 1)))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_foreign_keys_enforced(db_session):
    db_session.add(ClassSession(class_id=999, session_date=date(2026, 11, 3),
                                start_time=time(9), end_time=time(10)))
    with pytest.raises(IntegrityError):
        db_session.commit()
