from datetime import date

from sqlalchemy import func, select

from app.models import Academy, Class, ClassSession, Enrollment, Role, User
from app.seed import DEMO, OTHER, seed, week_start

TODAY = date(2026, 11, 4)  # Tuesday
PW = "Test-pass-1"


def _counts(db):
    return [db.scalar(select(func.count()).select_from(m)) for m in (User, Class, ClassSession, Enrollment)]


def test_seed_creates_demo_data(db_session):
    seed(db_session, today=TODAY, password=PW)
    assert db_session.scalar(select(func.count()).select_from(Academy)) == 2
    demo = db_session.scalar(select(Academy).where(Academy.name == DEMO))
    tutors = db_session.scalars(select(User).where(User.academy_id == demo.id, User.role == Role.TUTOR)).all()
    assert {t.full_name for t in tutors} == {"Sana Rahim", "Imran Qureshi"}
    assert db_session.scalar(select(func.count()).select_from(Class)) == 5
    for u in db_session.scalars(select(User)):
        assert u.password_hash.startswith("$argon2")  # hashed, never plain


def test_seed_is_idempotent(db_session):
    seed(db_session, today=TODAY, password=PW)
    before = _counts(db_session)
    result = seed(db_session, today=TODAY, password=PW)
    assert result["sessions_added"] == 0
    assert _counts(db_session) == before


def test_sessions_follow_weekly_pattern(db_session):
    seed(db_session, today=TODAY, password=PW)
    monday = week_start(TODAY)
    math = db_session.scalar(select(Class).where(Class.code == "MATH-101"))
    this_week = [s for s in math.sessions if 0 <= (s.session_date - monday).days < 7]
    assert sorted(s.session_date.weekday() for s in this_week) == [0, 1, 3]
    assert all(s.start_time.hour == 9 for s in this_week)
    # previous, current and next week are all covered
    assert {(s.session_date - monday).days // 7 for s in math.sessions} == {-1, 0, 1}


def test_everything_is_academy_consistent(db_session):
    seed(db_session, today=TODAY, password=PW)
    other = db_session.scalar(select(Academy).where(Academy.name == OTHER))
    bio = db_session.scalar(select(Class).where(Class.code == "BIO-9"))
    assert bio.academy_id == other.id == db_session.get(User, bio.tutor_user_id).academy_id
    for cls in db_session.scalars(select(Class)):
        assert db_session.get(User, cls.tutor_user_id).academy_id == cls.academy_id
    for e in db_session.scalars(select(Enrollment)):
        assert db_session.get(User, e.student_user_id).academy_id == e.class_.academy_id


def _enrollment(db, student, code):
    return db.scalar(select(Enrollment).join(User, User.id == Enrollment.student_user_id)
                     .where(User.full_name == student, Enrollment.class_.has(code=code)))


def test_partway_enrollments(db_session):
    seed(db_session, today=TODAY, password=PW)
    hira = _enrollment(db_session, "Hira Noor", "CHEM-2")
    assert hira.end_date is not None and not hira.is_active_on(TODAY)
    fatima = _enrollment(db_session, "Fatima Zahra", "MATH-101")
    assert fatima.start_date > TODAY and not fatima.is_active_on(TODAY)
    zain = _enrollment(db_session, "Zain Malik", "MATH-101")
    assert zain.is_active_on(TODAY)


def test_seed_has_a_user_for_every_role(db_session):
    seed(db_session, today=TODAY, password=PW)
    roles = {u.role for u in db_session.scalars(select(User))}
    assert roles == set(Role)
    pa = db_session.scalar(select(User).where(User.role == Role.PLATFORM_ADMIN))
    assert pa.academy_id is None and pa.is_active and pa.email_verified
    parent = db_session.scalar(select(User).where(User.role == Role.PARENT))
    assert parent.academy_id is not None


def test_seed_users_are_idempotent_and_weekend_rolls_forward(db_session):
    seed(db_session, today=date(2026, 11, 14), password=PW)  # a Saturday
    n = db_session.scalar(select(func.count()).select_from(User))
    result = seed(db_session, today=date(2026, 11, 14), password=PW)
    assert result["demo_date"] == "2026-11-16"
    assert db_session.scalar(select(func.count()).select_from(User)) == n
