from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Academy, Invitation, OtpCode, PasswordResetToken, Role, SessionSetting, User


@pytest.fixture()
def base(db_session):
    a = Academy(name="Horizon")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email="Admin@X.com ", full_name="A", role=Role.ACADEMY_ADMIN)
    db_session.add(u)
    db_session.commit()
    return a, u


def test_email_lowercased(base):
    assert base[1].email == "admin@x.com"


def test_invitation_roundtrip_and_unique_hash(db_session, base):
    a, u = base
    exp = datetime.now(timezone.utc) + timedelta(days=7)
    kw = dict(academy_id=a.id, invited_by_id=u.id, full_name="N", role=Role.TUTOR, expires_at=exp)
    db_session.add(Invitation(email="New@X.com", token_hash="a" * 64, **kw))
    db_session.commit()
    inv = db_session.query(Invitation).one()
    assert inv.email == "new@x.com" and inv.used_at is None and inv.created_at is not None
    db_session.add(Invitation(email="o@x.com", token_hash="a" * 64, **kw))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_otp_defaults(db_session, base):
    db_session.add(OtpCode(user_id=base[1].id, code_hash="b" * 64,
                           expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)))
    db_session.commit()
    otp = db_session.query(OtpCode).one()
    assert otp.attempts == 0 and otp.consumed_at is None


def test_reset_token_unique_and_fk(db_session, base):
    exp = datetime.now(timezone.utc) + timedelta(hours=24)
    db_session.add(PasswordResetToken(user_id=base[1].id, token_hash="c" * 64, expires_at=exp))
    db_session.commit()
    db_session.add(PasswordResetToken(user_id=999, token_hash="d" * 64, expires_at=exp))
    with pytest.raises(IntegrityError):  # foreign keys are enforced
        db_session.commit()


def test_session_setting_defaults_and_unique(db_session, base):
    db_session.add(SessionSetting(academy_id=None))
    db_session.add(SessionSetting(academy_id=base[0].id))
    db_session.commit()
    assert {s.idle_timeout_minutes for s in db_session.query(SessionSetting)} == {30}
    db_session.add(SessionSetting(academy_id=base[0].id))
    with pytest.raises(IntegrityError):
        db_session.commit()
