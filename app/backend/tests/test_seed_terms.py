"""Seed terms (S2-18): demo academies get terms that do not overlap and cover the demo classes; seeding twice adds none."""
from datetime import date

from sqlalchemy import select

from app.models import Academy, Class, Term, term_for_date
from app.seed import seed

TODAY = date(2026, 11, 4)
PW = "Test-pass-1"


def test_seed_creates_terms_once_and_they_do_not_overlap(db_session):
    seed(db_session, today=TODAY, password=PW)
    seed(db_session, today=TODAY, password=PW)
    for academy in db_session.scalars(select(Academy)).all():
        terms = db_session.scalars(select(Term).where(Term.academy_id == academy.id).order_by(Term.start_date)).all()
        assert [t.name for t in terms][-1] == "Current Term"
        for a, b in zip(terms, terms[1:]):
            assert a.end_date < b.start_date
    demo = db_session.scalar(select(Academy).where(Academy.name == "Bright Minds Academy"))
    assert len(db_session.scalars(select(Term).where(Term.academy_id == demo.id)).all()) == 2
    math = db_session.scalar(select(Class).where(Class.code == "MATH-101"))
    assert term_for_date(db_session, demo.id, TODAY).name == "Current Term"
    assert term_for_date(db_session, demo.id, math.start_date).name == "Current Term"
