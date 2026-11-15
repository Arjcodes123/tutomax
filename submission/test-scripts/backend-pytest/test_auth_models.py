import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Academy, Role, User


def _academy(db):
    a = Academy(name="Horizon Tutoring Academy")
    db.add(a)
    db.flush()
    return a


def test_academy_user_roundtrip(db_session):
    a = _academy(db_session)
    db_session.add(User(academy_id=a.id, email="t@x.com", full_name="T", role=Role.TUTOR))
    db_session.commit()
    assert db_session.query(User).one().role is Role.TUTOR


def test_academy_role_needs_academy(db_session):
    db_session.add(User(email="t@x.com", full_name="T", role=Role.TUTOR))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_platform_admin_has_no_academy(db_session):
    db_session.add(User(email="p@x.com", full_name="P", role=Role.PLATFORM_ADMIN))
    db_session.commit()


def test_platform_admin_with_academy_rejected(db_session):
    a = _academy(db_session)
    db_session.add(User(academy_id=a.id, email="p@x.com", full_name="P", role=Role.PLATFORM_ADMIN))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_email_unique(db_session):
    a = _academy(db_session)
    for _ in range(2):
        db_session.add(User(academy_id=a.id, email="d@x.com", full_name="D", role=Role.STUDENT))
    with pytest.raises(IntegrityError):
        db_session.commit()
