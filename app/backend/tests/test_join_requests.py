"""S2-07: join requests and the academy code (contract 11, CR-01 rules 8 to 12, FR-1.11, FR-1.12, NFR-9)."""
import threading
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import make_engine
from app.email.base import EmailBackend, EmailError
from app.email.service import EmailService, set_email_service
from app.join_requests import service
from app.models import Academy, OtpCode, PasswordResetToken, Role, User, UserStatus
from app.models.base_mixins import utcnow
from test_auth_api import PW, login, make_user

URL = "/api/join-requests"
PROFILE = "https://www.linkedin.com/in/example-ali-raza"


class Mail(EmailBackend):
    def __init__(self):
        self.sent, self.fail = [], False

    def send(self, message):
        if self.fail:
            raise EmailError("down")
        self.sent.append(message)
        return message.id


@pytest.fixture()
def mail():
    backend = Mail()
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


def add_user(db, academy, email, role=Role.TUTOR, **changes):
    u = make_user(db, email=email, role=role)
    u.academy_id = academy.id
    for key, value in changes.items():
        setattr(u, key, value)
    db.commit()
    return u


def applicant(db, academy, email, **changes):
    values = {"status": UserStatus.PENDING, "full_name": "Ali Raza", "linkedin_url": PROFILE, **changes}
    return add_user(db, academy, email, **values)


@pytest.fixture()
def world(db_session):
    """Two academies, each with an admin and one waiting applicant."""
    out = {}
    for key in ("mine", "other"):
        academy = Academy(name=f"{key.title()} Academy")
        db_session.add(academy)
        db_session.commit()
        add_user(db_session, academy, f"admin@{key}.test", Role.ACADEMY_ADMIN)
        out[key] = academy
        out[f"{key}_applicant"] = applicant(db_session, academy, f"apply@{key}.test")
    return out


def as_user(client, email):
    client.cookies.clear()
    r = login(client, email)
    assert r.status_code == 200, r.text
    return client


def exists(db, user_id):
    return db.scalar(select(User.id).where(User.id == user_id)) is not None


def status_of(db, user_id):
    return db.scalar(select(User.status).where(User.id == user_id))


def calls(client, request_id):
    return [client.get(URL), client.get(f"{URL}/code"), client.post(f"{URL}/code/regenerate"),
            client.post(f"{URL}/{request_id}/approve"), client.post(f"{URL}/{request_id}/reject")]


# --- list ---

def test_list_has_only_own_verified_active_pending_tutors_oldest_first(client, db_session, world):
    mine = world["mine"]
    first = world["mine_applicant"]
    older = applicant(db_session, mine, "older@mine.test", full_name="Older One",
                      created_at=utcnow() - timedelta(days=2))
    tie = applicant(db_session, mine, "tie@mine.test", created_at=first.created_at)
    applicant(db_session, mine, "nocode@mine.test", email_verified=False)
    applicant(db_session, mine, "off@mine.test", is_active=False)
    add_user(db_session, mine, "tutor@mine.test")
    add_user(db_session, mine, "odd@mine.test", Role.STUDENT, status=UserStatus.PENDING)

    r = as_user(client, "admin@mine.test").get(URL)
    assert r.status_code == 200
    rows = r.json()["requests"]
    assert [row["id"] for row in rows] == [older.id, first.id, tie.id]
    assert set(rows[0]) == {"id", "full_name", "email", "linkedin_url", "requested_at"}
    assert rows[0]["full_name"] == "Older One" and rows[0]["linkedin_url"] == PROFILE
    assert rows[0]["requested_at"].endswith("Z")
    assert client.get("/api/admin/dashboard").json()["pending_join_requests"] == len(rows)


def test_empty_list(client, db_session):
    make_user(db_session, email="admin@mine.test", role=Role.ACADEMY_ADMIN)
    assert as_user(client, "admin@mine.test").get(URL).json() == {"requests": []}


# --- approve ---

def test_approve_activates_mails_and_the_same_cookie_works(client, db_session, world, mail):
    who = world["mine_applicant"]
    tutor_client = as_user(client, "apply@mine.test")
    tutor_cookie = tutor_client.cookies.get("tutomax_session")
    assert tutor_client.get("/api/tutor/schedule").json()["error"]["code"] == "account_pending"

    r = as_user(client, "admin@mine.test").post(f"{URL}/{who.id}/approve")
    assert r.status_code == 200
    assert r.json() == {"id": who.id, "status": "active", "email_sent": True}
    assert status_of(db_session, who.id) == UserStatus.ACTIVE
    assert client.get(URL).json() == {"requests": []}
    [message] = mail.sent
    assert message.to == "apply@mine.test" and message.kind == "join_approved"
    assert "You can now sign in" in message.body_text and "Mine Academy" in message.body_text

    client.cookies.clear()
    client.cookies.set("tutomax_session", tutor_cookie)
    me = client.get("/api/auth/me").json()
    assert me["status"] == "active" and me["academy_name"] == "Mine Academy"
    assert client.get("/api/tutor/schedule").status_code == 200


def test_approve_with_email_outage_still_approves_and_says_so(client, db_session, world, mail):
    mail.fail = True
    who = world["mine_applicant"]
    r = as_user(client, "admin@mine.test").post(f"{URL}/{who.id}/approve")
    assert r.status_code == 200 and r.json()["email_sent"] is False
    assert status_of(db_session, who.id) == UserStatus.ACTIVE


# --- reject ---

def test_reject_deletes_account_and_tokens_and_the_email_can_sign_up_again(client, db_session, world, mail):
    who, mine = world["mine_applicant"], world["mine"]
    who_id = who.id
    later = utcnow() + timedelta(hours=1)
    db_session.add_all([OtpCode(user_id=who_id, code_hash="x" * 64, expires_at=later),
                        PasswordResetToken(user_id=who_id, token_hash="y" * 64, expires_at=later)])
    db_session.commit()
    old_cookie = as_user(client, "apply@mine.test").cookies.get("tutomax_session")

    r = as_user(client, "admin@mine.test").post(f"{URL}/{who_id}/reject")
    assert r.status_code == 204 and r.content == b""
    assert not exists(db_session, who_id)
    for model in (OtpCode, PasswordResetToken):
        assert db_session.scalars(select(model).where(model.user_id == who_id)).all() == []
    [message] = mail.sent
    assert message.to == "apply@mine.test" and message.kind == "join_rejected"
    text = message.subject + message.body_text + str(message.meta)
    assert mine.name not in text and "Mine" not in text and mine.join_code not in text

    client.cookies.clear()
    client.cookies.set("tutomax_session", old_cookie)
    assert client.get("/api/auth/me").json()["error"]["code"] == "not_authenticated"

    client.cookies.clear()
    again = client.post("/api/signup/tutor", json={
        "full_name": "Ali Raza", "email": "apply@mine.test", "password": PW, "confirm_password": PW,
        "linkedin_url": PROFILE, "academy_code": mine.join_code})
    assert again.status_code == 202
    new_id = db_session.scalar(select(User.id).where(User.email == "apply@mine.test"))
    assert new_id is not None and new_id != who_id
    assert mail.sent[-1].kind == "otp"
    client.cookies.set("tutomax_session", old_cookie)  # the old cookie does not open the new account
    assert client.get("/api/auth/me").status_code == 401


def test_reject_with_email_outage_still_deletes(client, db_session, world, mail):
    mail.fail = True
    who_id = world["mine_applicant"].id
    assert as_user(client, "admin@mine.test").post(f"{URL}/{who_id}/reject").status_code == 204
    assert not exists(db_session, who_id)


# --- who cannot be decided ---

@pytest.mark.parametrize("action", ["approve", "reject"])
def test_another_academys_request_is_404_and_untouched(client, db_session, world, mail, action):
    other = world["other_applicant"]
    db_session.add(OtpCode(user_id=other.id, code_hash="x" * 64, expires_at=utcnow()))
    db_session.commit()
    other_id = other.id
    r = as_user(client, "admin@mine.test").post(f"{URL}/{other_id}/{action}")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    assert status_of(db_session, other_id) == UserStatus.PENDING
    assert len(db_session.scalars(select(OtpCode).where(OtpCode.user_id == other_id)).all()) == 1
    assert mail.sent == []


@pytest.mark.parametrize("action", ["approve", "reject"])
@pytest.mark.parametrize("changes", [
    {"email_verified": False},
    {"is_active": False},
    {"status": UserStatus.ACTIVE},
    {"role": Role.STUDENT},
])
def test_not_a_join_request_is_404(client, db_session, world, mail, action, changes):
    row = applicant(db_session, world["mine"], "x@mine.test", **changes)
    row_id, before = row.id, row.status
    r = as_user(client, "admin@mine.test").post(f"{URL}/{row_id}/{action}")
    assert r.status_code == 404
    assert status_of(db_session, row_id) == before
    assert mail.sent == []


@pytest.mark.parametrize("first", ["approve", "reject"])
@pytest.mark.parametrize("second", ["approve", "reject"])
def test_a_request_is_decided_once(client, db_session, world, mail, first, second):
    who_id = world["mine_applicant"].id
    as_user(client, "admin@mine.test")
    assert client.post(f"{URL}/{who_id}/{first}").status_code in (200, 204)
    assert client.post(f"{URL}/{who_id}/{second}").status_code == 404
    assert exists(db_session, who_id) == (first == "approve")
    assert len(mail.sent) == 1


@pytest.mark.parametrize("bad", ["0", "-1", "2147483648", "abc"])
def test_ids_out_of_range_are_422(client, world, bad):
    as_user(client, "admin@mine.test")
    for action in ("approve", "reject"):
        r = client.post(f"{URL}/{bad}/{action}")
        assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_unknown_id_is_404(client, world):
    as_user(client, "admin@mine.test")
    for action in ("approve", "reject"):
        assert client.post(f"{URL}/2147483647/{action}").status_code == 404


# --- guards ---

@pytest.mark.parametrize("role", [Role.TUTOR, Role.STUDENT, Role.PARENT, Role.PLATFORM_ADMIN])
def test_other_roles_get_403_and_nothing_changes(client, db_session, world, role):
    make_user(db_session, email="x@mine.test", role=role)
    code, who_id = world["mine"].join_code, world["mine_applicant"].id
    for r in calls(as_user(client, "x@mine.test"), who_id):
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert db_session.scalar(select(Academy.join_code).where(Academy.id == world["mine"].id)) == code
    assert status_of(db_session, who_id) == UserStatus.PENDING


def test_no_session_pending_user_and_suspended_academy(client, db_session, world):
    who_id = world["mine_applicant"].id
    assert [r.status_code for r in calls(client, who_id)] == [401] * 5
    for r in calls(as_user(client, "apply@mine.test"), who_id):  # nobody approves themselves
        assert r.status_code == 403 and r.json()["error"]["code"] == "account_pending"
    as_user(client, "admin@mine.test")
    world["mine"].is_active = False
    db_session.commit()
    for r in calls(client, who_id):
        assert r.status_code == 403 and r.json()["error"]["code"] == "academy_suspended"
    assert status_of(db_session, who_id) == UserStatus.PENDING


# --- academy code ---

def test_code_is_the_own_academys_and_regenerate_replaces_it(client, db_session, world, mail):
    mine, other = world["mine"], world["other"]
    old, other_code = mine.join_code, other.join_code
    as_user(client, "admin@mine.test")
    assert client.get(f"{URL}/code").json() == {"join_code": old}
    r = client.post(f"{URL}/code/regenerate")
    assert r.status_code == 200
    new = r.json()["join_code"]
    assert new != old and len(new) == 8 and set(new) <= set("ABCDEFGHJKMNPQRSTUVWXYZ23456789")
    assert client.get(f"{URL}/code").json() == {"join_code": new}
    assert db_session.scalar(select(Academy.join_code).where(Academy.id == other.id)) == other_code
    # requests already waiting stay
    assert [x["id"] for x in client.get(URL).json()["requests"]] == [world["mine_applicant"].id]

    client.cookies.clear()
    body = {"full_name": "New One", "email": "new@mine.test", "password": PW, "confirm_password": PW,
            "linkedin_url": PROFILE, "academy_code": old}
    refused = client.post("/api/signup/tutor", json=body)
    assert refused.status_code == 422 and refused.json()["error"]["code"] == "invalid_academy_code"
    assert mail.sent == []
    assert client.post("/api/signup/tutor", json={**body, "academy_code": new}).status_code == 202


# --- two decisions at the same moment (two connections to one file database) ---

@pytest.mark.parametrize("pair", [("approve", "approve"), ("reject", "reject"), ("approve", "reject")])
def test_simultaneous_decisions_have_one_winner(tmp_path, pair):
    engine = make_engine(f"sqlite:///{(tmp_path / 'race_test.db').as_posix()}")
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    mailer = EmailService(Mail())
    with maker() as db:
        admin_id = make_user(db, email="admin@mine.test", role=Role.ACADEMY_ADMIN).id
    for round_no in range(10):
        with maker() as db:
            academy = db.scalar(select(Academy))
            who_id = applicant(db, academy, f"r{round_no}@mine.test").id
            db.add(OtpCode(user_id=who_id, code_hash="x" * 64, expires_at=utcnow()))
            db.commit()
        results, start = [], threading.Barrier(2)

        def decide(action):
            with maker() as db:
                admin = db.get(User, admin_id)
                assert admin.academy is not None
                start.wait()
                try:
                    getattr(service, action)(db, admin, who_id, mailer)
                    results.append((action, "won"))
                except Exception as e:  # noqa: BLE001  (the test records what happened)
                    results.append((action, getattr(e, "code", repr(e))))

        threads = [threading.Thread(target=decide, args=(a,)) for a in pair]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        outcomes = sorted(outcome for _, outcome in results)
        assert outcomes == ["not_found", "won"], results
        winner = next(action for action, outcome in results if outcome == "won")
        with maker() as db:
            assert exists(db, who_id) == (winner == "approve")
            codes = db.scalars(select(OtpCode).where(OtpCode.user_id == who_id)).all()
            assert len(codes) == (1 if winner == "approve" else 0)
    engine.dispose()
