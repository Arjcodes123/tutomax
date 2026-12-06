"""S2-23 remainder: the per-IP limits and the sign-up notice limit are rows in `rate_hits`, so a restart or a second
server process does not clear them."""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.models import Academy, RateHit
from app.models.base_mixins import utcnow
from app.otp import ratestore
from app.otp.iplimit import reset_ip_limits


def body(code, email="ali@example.test"):
    return {"full_name": "Ali Raza", "email": email, "password": "Secret123", "confirm_password": "Secret123",
            "linkedin_url": "https://www.linkedin.com/in/example-ali", "academy_code": code}


def test_the_tenth_signup_passes_and_the_eleventh_is_429_from_rows_not_memory(client, db_session):
    academy = Academy(name="A")
    db_session.add(academy)
    db_session.commit()
    for n in range(10):
        assert client.post("/api/signup/tutor", json=body(academy.join_code, f"p{n}@example.test")).status_code == 202
    rows = db_session.scalars(select(RateHit).where(RateHit.bucket == "tutor_signup")).all()
    assert len(rows) == 10 and {r.subject for r in rows} == {"testclient"}
    blocked = client.post("/api/signup/tutor", json=body(academy.join_code, "p11@example.test"))
    assert blocked.status_code == 429 and blocked.json()["error"]["code"] == "rate_limited"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 3600
    # "Another process" or "after a restart": a new session on the same database sees the same count.
    other = sessionmaker(bind=db_session.get_bind())()
    assert ratestore.hit(other, "tutor_signup", "testclient", 10, 3600) is not None
    assert ratestore.hit(other, "tutor_signup", "10.0.0.9", 10, 3600) is None  # another address is not blocked
    other.close()


def test_the_window_slides_old_rows_stop_counting(db_session):
    old = utcnow() - timedelta(minutes=90)
    for _ in range(3):
        db_session.add(RateHit(bucket="otp_resend", subject="1.2.3.4", created_at=old))
    db_session.commit()
    assert ratestore.hit(db_session, "otp_resend", "1.2.3.4", 3, 3600) is None  # 3 old rows are outside the hour
    for _ in range(2):
        assert ratestore.hit(db_session, "otp_resend", "1.2.3.4", 3, 3600) is None
    wait = ratestore.hit(db_session, "otp_resend", "1.2.3.4", 3, 3600)
    assert wait is not None and 3500 < wait <= 3601


def test_reset_forgets_the_counts_for_tests(db_session):
    for _ in range(2):
        assert ratestore.hit(db_session, "x", "s", 2, 60) is None
    assert ratestore.hit(db_session, "x", "s", 2, 60) is not None
    reset_ip_limits()
    assert ratestore.hit(db_session, "x", "s", 2, 60) is None


def test_the_notice_limit_stores_no_address(client, db_session):
    from app.signup import service
    for _ in range(service.MAX_NOTICES_PER_HOUR):
        assert service._may_send_notice(db_session, "owner@example.test")
    assert not service._may_send_notice(db_session, "owner@example.test")
    assert service._may_send_notice(db_session, "other@example.test")
    assert all("@" not in r.subject for r in db_session.scalars(select(RateHit).where(RateHit.bucket == "signup_notice")))
