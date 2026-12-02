"""Demo data (S1-12). Idempotent. Run: python -m app.seed   (from app/backend)

Creates two academies so cross-academy denial can be demonstrated, tutors, students, classes,
sessions for the previous, current and next week (relative to today) and enrollments, including
one that ended and one that has not started yet (FR-2.5). The dev password comes from
TUTOMAX_SEED_PASSWORD (or a dev default) and is never printed.
"""
import os
from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Academy, Class, ClassSession, Enrollment, Role, Term, User

DEV_PASSWORD_DEFAULT = "Tutomax#Demo1"  # dev only, overridable with TUTOMAX_SEED_PASSWORD

try:  # Abdul Rehman Javaid's hasher (S1-03) once it exists, else argon2 directly so the seed already works
    from app.core.security import hash_password  # type: ignore
except ImportError:  # pragma: no cover - depends on Abdul Rehman Javaid's progress
    from argon2 import PasswordHasher
    _ph = PasswordHasher()

    def hash_password(password: str) -> str:
        return _ph.hash(password)

DEMO = "Bright Minds Academy"
OTHER = "Northside Tutors"

ADMIN = ("admin@brightminds.test", "Nadia Farooq")
PARENT = ("farah.malik@brightminds.test", "Farah Malik")  # no parent-child link in the model yet (Sprint 2)
PLATFORM_ADMIN = ("platform.admin@tutomax.test", "Platform Admin")  # belongs to no academy
TUTORS = [("sana.rahim@brightminds.test", "Sana Rahim"), ("imran.qureshi@brightminds.test", "Imran Qureshi")]
STUDENTS = ["Zain Malik", "Ayesha Khan", "Hamza Ali", "Maryam Iqbal", "Bilal Ahmed", "Hira Noor",
            "Usman Tariq", "Fatima Zahra"]
OTHER_TUTOR = ("omar.sheikh@northside.test", "Omar Sheikh")
OTHER_STUDENTS = ["Rida Anwar", "Saad Mirza"]

# (tutor index, name, subject, code, room, [(weekday Mon=0, start, end)])
CLASSES = [
    (0, "Math 101", "Mathematics", "MATH-101", "Room 2", [(0, "09:00", "10:00"), (1, "09:00", "10:00"), (3, "09:00", "10:00")]),
    (0, "Chem 2", "Chemistry", "CHEM-2", "Lab 1", [(1, "11:00", "12:00"), (2, "11:00", "12:00")]),
    (0, "Physics 7", "Physics", "PHYS-7", "Room 4", [(2, "14:00", "15:30"), (4, "14:00", "15:30")]),
    (1, "English 5", "English", "ENG-5", "Room 1", [(0, "10:00", "11:00"), (3, "10:00", "11:00")]),
]


def _email(name: str, domain: str) -> str:
    return name.lower().replace(" ", ".") + "@" + domain


def _t(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _get_or_create_academy(db: Session, name: str) -> Academy:
    obj = db.scalar(select(Academy).where(Academy.name == name))
    if obj is None:
        obj = Academy(name=name)
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_user(db: Session, academy: Academy | None, email: str, name: str, role: Role,
                        pw_hash: str) -> User:
    """`academy` is None only for the platform admin (the users table requires that, FR-1.2)."""
    obj = db.scalar(select(User).where(User.email == email))
    if obj is None:
        obj = User(academy_id=academy.id if academy else None, email=email, full_name=name, role=role,
                   password_hash=pw_hash, is_active=True, email_verified=True)
        db.add(obj)
        db.flush()
    return obj


def _make_class(db: Session, academy: Academy, tutor: User, name: str, subject: str, code: str, room: str,
                slots: list, start: date, end: date) -> Class:
    obj = db.scalar(select(Class).where(Class.academy_id == academy.id, Class.code == code))
    if obj is None:
        obj = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=name, subject=subject, code=code, room=room,
                    schedule=Class.dump_schedule([{"weekday": d, "start": s, "end": e} for d, s, e in slots]),
                    start_date=start, end_date=end, is_active=True)
        db.add(obj)
        db.flush()
    return obj


def generate_sessions(db: Session, cls: Class, first_day: date, last_day: date) -> int:
    """Create missing Session rows for the class's weekly pattern between two dates. Returns number added."""
    existing = {(s.session_date, s.start_time) for s in
                db.scalars(select(ClassSession).where(ClassSession.class_id == cls.id))}
    added = 0
    day = max(first_day, cls.start_date)
    stop = min(last_day, cls.end_date) if cls.end_date else last_day
    while day <= stop:
        for slot in cls.schedule_slots:
            if slot["weekday"] == day.weekday() and (day, _t(slot["start"])) not in existing:
                db.add(ClassSession(class_id=cls.id, session_date=day, start_time=_t(slot["start"]),
                                    end_time=_t(slot["end"])))
                added += 1
        day += timedelta(days=1)
    db.flush()
    return added


def _enroll(db: Session, cls: Class, student: User, start: date) -> None:
    exists = db.scalar(select(Enrollment).where(
        Enrollment.class_id == cls.id, Enrollment.student_user_id == student.id,
        Enrollment.start_date == start))
    if exists is None:
        db.add(Enrollment(class_id=cls.id, student_user_id=student.id, start_date=start))
        db.flush()


def _term(db: Session, academy: Academy, name: str, start: date, end: date) -> None:
    """Terms for the demo academies (S2-18). Idempotent by name; real academies create theirs on the Terms page."""
    if db.scalar(select(Term).where(Term.academy_id == academy.id, Term.name == name)) is None:
        db.add(Term(academy_id=academy.id, name=name, start_date=start, end_date=end))
        db.flush()


def demo_anchor(today: date) -> date:
    """The day the demo data is built around. On a Saturday or Sunday nobody has classes, so the demo
    would show an empty week: roll forward to the coming Monday instead."""
    return today + timedelta(days=7 - today.weekday()) if today.weekday() >= 5 else today


def seed(db: Session, today: date | None = None, password: str | None = None) -> dict:
    """`today` (or env TUTOMAX_DEMO_TODAY=YYYY-MM-DD) is the demo date the sessions are built around."""
    if today is None:
        env = os.getenv("TUTOMAX_DEMO_TODAY")
        today = date.fromisoformat(env) if env else date.today()
    today = demo_anchor(today)
    monday = week_start(today)
    pw_hash = hash_password(password or os.getenv("TUTOMAX_SEED_PASSWORD", DEV_PASSWORD_DEFAULT))

    demo = _get_or_create_academy(db, DEMO)
    _get_or_create_user(db, demo, ADMIN[0], ADMIN[1], Role.ACADEMY_ADMIN, pw_hash)
    _get_or_create_user(db, demo, PARENT[0], PARENT[1], Role.PARENT, pw_hash)
    _get_or_create_user(db, None, PLATFORM_ADMIN[0], PLATFORM_ADMIN[1], Role.PLATFORM_ADMIN, pw_hash)
    tutors = [_get_or_create_user(db, demo, e, n, Role.TUTOR, pw_hash) for e, n in TUTORS]
    students = {n: _get_or_create_user(db, demo, _email(n, "brightminds.test"), n, Role.STUDENT, pw_hash)
                for n in STUDENTS}

    term_start, term_end = monday - timedelta(days=28), monday + timedelta(days=90)
    classes = {}
    for ti, name, subject, code, room, slots in CLASSES:
        classes[code] = _make_class(db, demo, tutors[ti], name, subject, code, room, slots, term_start, term_end)

    # Most enrollments are active for the whole term
    everyone = list(students.values())
    plan = {"MATH-101": everyone[:6], "CHEM-2": everyone[1:7], "PHYS-7": everyone[2:8],
            "ENG-5": everyone[0:4] + everyone[6:8]}
    for code, group in plan.items():
        for stu in group:
            _enroll(db, classes[code], stu, term_start)
    # Partway through the term (FR-2.5): Hira left Chem 2 last week, Fatima joins Math 101 next week
    hira = students["Hira Noor"]
    for e in db.scalars(select(Enrollment).where(Enrollment.class_id == classes["CHEM-2"].id,
                                                  Enrollment.student_user_id == hira.id)):
        e.end_date = monday - timedelta(days=2)
    _enroll(db, classes["MATH-101"], students["Fatima Zahra"], monday + timedelta(days=7))

    # Second academy, to prove cross-academy denial
    other = _get_or_create_academy(db, OTHER)
    o_tutor = _get_or_create_user(db, other, OTHER_TUTOR[0], OTHER_TUTOR[1], Role.TUTOR, pw_hash)
    o_students = [_get_or_create_user(db, other, _email(n, "northside.test"), n, Role.STUDENT, pw_hash)
                  for n in OTHER_STUDENTS]
    o_class = _make_class(db, other, o_tutor, "Biology 9", "Biology", "BIO-9", "Room A",
                          [(0, "09:00", "10:00"), (2, "09:00", "10:00")], term_start, term_end)
    for stu in o_students:
        _enroll(db, o_class, stu, term_start)
    classes["BIO-9"] = o_class

    # Terms: one that ended before the classes began and one that covers them, so the grade pages have both
    _term(db, demo, "Previous Term", term_start - timedelta(days=91), term_start - timedelta(days=1))
    _term(db, demo, "Current Term", term_start, term_end)
    _term(db, other, "Current Term", term_start, term_end)

    # Sessions: previous, current and next week
    added = 0
    for cls in classes.values():
        added += generate_sessions(db, cls, monday - timedelta(days=7), monday + timedelta(days=13))
    db.commit()
    return {"academies": 2, "classes": len(classes), "sessions_added": added, "demo_date": today.isoformat()}


def main() -> None:
    import sys
    from app.db.session import SessionLocal, create_dev_schema, engine
    create_dev_schema(engine)  # SQLite only; another database is built by the migrations first
    with SessionLocal() as db:
        # optional: python -m app.seed 2026-11-11   (demo date; default is the server date)
        given = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None
        result = seed(db, today=given)
    print("Seed done:", result)
    print(f"Demo logins (password from TUTOMAX_SEED_PASSWORD or the dev default): tutor {TUTORS[0][0]}, "
          f"admin {ADMIN[0]}, parent {PARENT[0]}, student {_email(STUDENTS[0], 'brightminds.test')}, "
          f"platform admin {PLATFORM_ADMIN[0]}")
    print(f"Demo date {result['demo_date']}: open /teacher/dashboard?today={result['demo_date']} "
          f"(a Saturday or Sunday rolls to the coming Monday)")


if __name__ == "__main__":
    main()
