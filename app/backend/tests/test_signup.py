"""S2-05 tutor sign-up (CR-01 section 5, contract 10). Codes and links are read from the outbox, like in dev."""
from datetime import timedelta

import pytest

from app.email.base import EmailBackend, EmailError
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.security import verify_password
from app.models import Academy, OtpCode, Role, SessionSetting, User, UserStatus
from app.models.base_mixins import utcnow
from app.otp import service as otp_service
from app.signup import service as signup_service
from app.signup.linkedin import LINKEDIN_MESSAGE

CODE = "ABCD2345"
ACADEMY_NAME = "Zebrafinch Tutoring House"
EMAIL = "ali.raza@example.test"
PW = "Secret123"
PROFILE = "https://www.linkedin.com/in/example-ali-raza"
CODE_MESSAGE = "That academy code is not valid. Please check the code with your academy."
ACCEPTED = {"email": EMAIL, "otp_required": True,
            "message": "Your application will be accepted or rejected based on the academy's approval."}


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture(autouse=True)
def _clear_memory_counters():
    otp_service.reset_fake_attempts()
    signup_service.reset_notice_limits()
    yield
    otp_service.reset_fake_attempts()
    signup_service.reset_notice_limits()


@pytest.fixture()
def academy(db_session):
    a = Academy(name=ACADEMY_NAME, join_code=CODE)
    db_session.add(a)
    db_session.commit()
    db_session.add(SessionSetting(academy_id=a.id, idle_timeout_minutes=77))
    db_session.commit()
    return a


def body(**changes):
    data = {"full_name": "Ali Raza", "email": EMAIL, "password": PW, "confirm_password": PW,
            "linkedin_url": "linkedin.com/in/example-ali-raza", "academy_code": CODE}
    data.update(changes)
    return data


def sign_up(client, **changes):
    return client.post("/api/signup/tutor", json=body(**changes))


def otp_of(outbox, email=EMAIL):
    return outbox.latest(to=email, kind="otp")["meta"]["otp"]


def wrong(code):
    return "000000" if code != "000000" else "111111"


def verify(client, code, email=EMAIL):
    return client.post("/api/otp/verify", json={"email": email, "code": code})


def the_user(db, email=EMAIL):
    db.expire_all()
    return db.query(User).filter_by(email=email).one()


def _age_codes(db, seconds):
    for row in db.query(OtpCode):
        row.created_at = utcnow() - timedelta(seconds=seconds)
    db.commit()


def _existing(db, academy, email=EMAIL, **changes):
    values = dict(academy_id=academy.id, email=email, full_name="Owner Of Address", role=Role.STUDENT,
                  password_hash="x", email_verified=True)
    values.update(changes)
    user = User(**values)
    db.add(user)
    db.commit()
    return user


def _snapshot(user):
    return (user.academy_id, user.full_name, user.role, user.password_hash, user.status, user.linkedin_url,
            user.email_verified, user.is_active)


# ---- success -------------------------------------------------------------------------------------------------------

def test_sign_up_creates_a_pending_unverified_tutor_and_sends_the_otp(client, db_session, academy, outbox):
    r = sign_up(client, email="  Ali.Raza@Example.TEST ", full_name="  Ali Raza  ")
    assert r.status_code == 202, r.text
    assert r.json() == ACCEPTED
    assert "set-cookie" not in r.headers
    user = the_user(db_session)
    assert user.academy_id == academy.id and user.role is Role.TUTOR and user.full_name == "Ali Raza"
    assert user.status == UserStatus.PENDING and user.email_verified is False and user.is_active is True
    assert user.linkedin_url == PROFILE
    assert user.password_hash.startswith("$argon2") and verify_password(PW, user.password_hash)
    messages = outbox.list_messages()
    assert [(m["to"], m["kind"]) for m in messages] == [(EMAIL, "otp")]


def test_role_status_and_academy_sent_by_the_applicant_are_ignored(client, db_session, academy, outbox):
    other = Academy(name="Other", join_code="WXYZ6789")
    db_session.add(other)
    db_session.commit()
    r = sign_up(client, role="academy_admin", status="active", academy_id=other.id, email_verified=True,
                is_active=False)
    assert r.status_code == 202
    user = the_user(db_session)
    assert user.role is Role.TUTOR and user.status == UserStatus.PENDING and user.academy_id == academy.id
    assert user.email_verified is False and user.is_active is True


def test_academy_code_in_any_case_with_spaces(client, db_session, academy, outbox):
    assert sign_up(client, academy_code="  abcd2345 \t").status_code == 202
    assert the_user(db_session).academy_id == academy.id


def test_long_name_is_cut_to_200(client, db_session, academy, outbox):
    assert sign_up(client, full_name="A" * 300).status_code == 202
    assert the_user(db_session).full_name == "A" * 200


def test_whole_chain_ends_pending_and_never_names_the_academy(client, db_session, academy, outbox):
    """CR-01 rules 6, 8 and 10: sign-up, OTP, login, me, tutor API, resend and forgot password."""
    responses = [sign_up(client)]
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PW})
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_credentials"  # contract 10.1
    responses.append(r)
    _age_codes(db_session, 61)
    responses.append(client.post("/api/otp/resend", json={"email": EMAIL}))
    r = verify(client, wrong(otp_of(outbox)))
    assert r.status_code == 422 and r.json()["error"]["attempts_left"] == 4
    responses.append(r)

    r = verify(client, otp_of(outbox))
    assert r.status_code == 200, r.text
    assert r.json()["redirect_to"] == "/pending"
    seen = r.json()["user"]
    assert seen["status"] == "pending" and seen["role"] == "tutor"
    assert seen["academy_id"] is None and seen["academy_name"] is None
    responses.append(r)

    me = client.get("/api/auth/me")
    assert me.json()["academy_id"] is None and me.json()["academy_name"] is None
    assert me.json()["idle_timeout_minutes"] != 77  # not even the academy's timeout
    responses.append(me)
    for path in ("/api/tutor/dashboard", "/api/tutor/schedule", "/api/tutor/sessions/1",
                 "/api/tutor/sessions/1/attendance"):
        r = client.get(path)
        assert r.status_code == 403 and r.json()["error"]["code"] == "account_pending", path
        responses.append(r)

    client.cookies.clear()
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PW})
    assert r.status_code == 200 and r.json()["redirect_to"] == "/pending"
    responses.append(r)
    responses.append(client.post("/api/auth/forgot-password", json={"email": EMAIL}))

    mails = outbox.list_messages()
    assert {m["kind"] for m in mails} == {"otp", "password_reset"}
    for text in [x.text for x in responses] + [str(m) for m in mails]:
        assert ACADEMY_NAME not in text and "Zebrafinch" not in text
        assert CODE not in text
    for x in responses:
        for obj in (x.json(), x.json().get("user", {}), x.json().get("error", {})):
            assert obj.get("academy_id") is None and obj.get("academy_name") is None


# ---- academy code --------------------------------------------------------------------------------------------------

def _assert_bad_code(r, db_session, outbox):
    assert r.status_code == 422, r.text
    assert r.json() == {"error": {"code": "invalid_academy_code", "message": CODE_MESSAGE,
                                  "fields": {"academy_code": CODE_MESSAGE}}}
    assert db_session.query(User).count() == 0 and db_session.query(OtpCode).count() == 0
    assert outbox.list_messages() == []


@pytest.mark.parametrize("code", ["ABCD2346", "ABCD", "ABCD23456", "ABCD 2345", "' OR 1=1 --", "%%%%%%%%", "A" * 5000])
def test_wrong_code_creates_nothing_and_sends_nothing(client, db_session, academy, outbox, code):
    _assert_bad_code(sign_up(client, academy_code=code), db_session, outbox)


def test_replaced_code_gives_the_same_answer(client, db_session, academy, outbox):
    academy.join_code = "NEWC2345"
    db_session.commit()
    _assert_bad_code(sign_up(client), db_session, outbox)
    assert sign_up(client, academy_code="newc2345").status_code == 202


def test_suspended_academy_code_gives_the_same_answer(client, db_session, academy, outbox):
    academy.is_active = False
    db_session.commit()
    _assert_bad_code(sign_up(client), db_session, outbox)


def test_wrong_code_answers_the_same_for_a_registered_email(client, db_session, academy, outbox):
    new = sign_up(client, academy_code="ZZZZ9999")
    _existing(db_session, academy)
    registered = sign_up(client, academy_code="ZZZZ9999")
    assert (new.status_code, new.json()) == (registered.status_code, registered.json())
    assert outbox.list_messages() == []


# ---- field checks --------------------------------------------------------------------------------------------------

def test_empty_body_reports_every_field(client, db_session, outbox):
    r = client.post("/api/signup/tutor", json={})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error"
    assert err["fields"] == {
        "full_name": "Name is required.", "email": "Enter a valid email address.",
        "password": "Must be at least 8 characters.", "linkedin_url": LINKEDIN_MESSAGE,
        "academy_code": "Enter your academy code."}


@pytest.mark.parametrize("changes,field,message", [
    ({"full_name": "   "}, "full_name", "Name is required."),
    ({"email": "no-at-sign"}, "email", "Enter a valid email address."),
    ({"email": "a@b@c.test"}, "email", "Enter a valid email address."),
    ({"email": "@example.test"}, "email", "Enter a valid email address."),
    ({"email": "ali\nraza@example.test"}, "email", "Enter a valid email address."),
    ({"email": "a" * 250 + "@x.test"}, "email", "Enter a valid email address."),
    ({"password": "short1", "confirm_password": "short1"}, "password", "Must be at least 8 characters."),
    ({"password": "allletters", "confirm_password": "allletters"}, "password",
     "Must contain at least one letter and one digit."),
    ({"password": "a1" * 65, "confirm_password": "a1" * 65}, "password", "Must be at most 128 characters."),
    ({"confirm_password": "Secret124"}, "confirm_password", "Passwords do not match."),
    ({"linkedin_url": ""}, "linkedin_url", LINKEDIN_MESSAGE),
    ({"linkedin_url": "https://example.test/in/ali"}, "linkedin_url", LINKEDIN_MESSAGE),
    ({"academy_code": "   "}, "academy_code", "Enter your academy code."),
])
def test_field_errors(client, db_session, academy, outbox, changes, field, message):
    r = sign_up(client, **changes)
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "validation_error"
    assert r.json()["error"]["fields"] == {field: message}
    assert db_session.query(User).count() == 0 and outbox.list_messages() == []


def test_field_errors_come_before_the_code_check(client, academy, outbox):
    r = sign_up(client, full_name="", academy_code="ZZZZ9999")
    assert r.json()["error"]["code"] == "validation_error"
    assert "academy_code" not in r.json()["error"]["fields"]


def test_wrong_type_is_a_422_not_a_500(client, academy, outbox):
    r = sign_up(client, linkedin_url=12345)
    assert r.status_code == 422 and "linkedin_url" in r.json()["error"]["fields"]


# ---- email already registered (no account enumeration) -------------------------------------------------------------

@pytest.mark.parametrize("changes", [
    {},
    {"role": Role.TUTOR, "status": UserStatus.PENDING},   # pending and verified: waiting for the admin
    {"role": Role.TUTOR, "email_verified": False},        # invited, OTP not done yet (active, not a sign-up)
    {"is_active": False},                                 # deactivated
    {"role": Role.TUTOR, "status": UserStatus.PENDING, "email_verified": False, "is_active": False},
])
def test_registered_email_gets_the_same_answer_and_only_a_notice(client, db_session, academy, outbox, changes):
    owner = _existing(db_session, academy, **changes)
    before = _snapshot(owner)
    r = sign_up(client, email=EMAIL.upper(), full_name="Mallory Typed This")
    assert r.status_code == 202 and r.json() == ACCEPTED and "set-cookie" not in r.headers
    assert db_session.query(User).count() == 1
    assert _snapshot(the_user(db_session)) == before
    assert db_session.query(OtpCode).count() == 0
    [mail] = outbox.list_messages()
    assert mail["to"] == EMAIL and mail["kind"] == "signup_notice"
    assert "/forgot-password" in mail["body_text"] and "/login" in mail["body_text"]
    assert ACADEMY_NAME not in str(mail) and "Mallory" not in str(mail) and CODE not in str(mail)


def test_platform_admin_email_gets_the_same_answer(client, db_session, academy, outbox):
    _existing(db_session, academy, role=Role.PLATFORM_ADMIN, academy_id=None)
    assert sign_up(client).json() == ACCEPTED
    assert the_user(db_session).role is Role.PLATFORM_ADMIN


def test_password_is_hashed_on_both_paths(client, db_session, academy, outbox, monkeypatch):
    calls = []
    real = signup_service.hash_password
    monkeypatch.setattr(signup_service, "hash_password", lambda p: calls.append(p) or real(p))
    sign_up(client, email="brand.new@example.test")
    _existing(db_session, academy)
    sign_up(client)
    assert calls == [PW, PW]


def test_notice_emails_are_capped_per_address(client, db_session, academy, outbox):
    _existing(db_session, academy)
    answers = [sign_up(client) for _ in range(8)]
    assert all(r.status_code == 202 and r.json() == ACCEPTED for r in answers)
    assert len(outbox.list_messages(kind="signup_notice")) == signup_service.MAX_NOTICES_PER_HOUR


def _probe(client, db_session):
    """What an outsider sees after a sign-up: guess six times, resend at once and later, sign up again.
    "not-it" can never equal a six-digit code."""
    seen = []

    def guess():
        r = verify(client, "not-it")
        err = r.json()["error"]
        seen.append((r.status_code, err["code"], err.get("attempts_left")))

    for _ in range(6):
        guess()
    r = client.post("/api/otp/resend", json={"email": EMAIL})   # inside the cooldown: no new code either way
    seen.append((r.status_code, r.json()))
    guess()
    _age_codes(db_session, 61)
    otp_service._decoy_sends.update(
        {k: [t - timedelta(seconds=61) for t in v] for k, v in otp_service._decoy_sends.items()})
    r = client.post("/api/otp/resend", json={"email": EMAIL})   # a new code (or its decoy twin)
    seen.append((r.status_code, r.json()))
    guess()
    sign_up(client)                                             # signing up again also means a new code
    guess()
    return seen


def test_new_and_registered_emails_look_alike_on_the_otp_screen(client, db_session, academy, outbox):
    assert sign_up(client).status_code == 202
    new = _probe(client, db_session)

    db_session.query(OtpCode).delete()
    db_session.query(User).delete()
    db_session.commit()
    otp_service.reset_fake_attempts()
    _existing(db_session, academy)
    assert sign_up(client).status_code == 202
    registered = _probe(client, db_session)

    assert new == registered
    assert [s[2] for s in new[:5]] == [4, 3, 2, 1, 0] and new[5][0] == 429
    assert new[-1] == (422, "otp_invalid", 4)


def test_alike_even_past_the_hourly_cap(client, db_session, academy, outbox):
    def run():
        seen = []
        for _ in range(otp_service.MAX_SENDS_PER_HOUR + 2):
            assert sign_up(client).status_code == 202
            err = verify(client, "not-it").json()["error"]
            seen.append((err["code"], err.get("attempts_left")))
        return seen

    new = run()
    db_session.query(OtpCode).delete()
    db_session.query(User).delete()
    db_session.commit()
    otp_service.reset_fake_attempts()
    from app.otp.iplimit import reset_ip_limits
    reset_ip_limits()
    _existing(db_session, academy)
    assert run() == new == [("otp_invalid", 4)] * (otp_service.MAX_SENDS_PER_HOUR + 2)


def test_code_cancelled_while_being_checked_does_not_verify(client, db_session, academy, outbox, monkeypatch):
    """A newer sign-up cancels the code between the read and the claim: the old code must lose."""
    sign_up(client)
    code = otp_of(outbox)
    real = otp_service.hmac.compare_digest

    def cancel_then_compare(a, b):
        db_session.query(OtpCode).update({OtpCode.consumed_at: utcnow()}, synchronize_session=False)
        db_session.commit()
        return real(a, b)

    monkeypatch.setattr(otp_service.hmac, "compare_digest", cancel_then_compare)
    r = verify(client, code)
    assert r.status_code == 422 and "set-cookie" not in r.headers
    assert the_user(db_session).email_verified is False


def test_login_after_sign_up_does_not_reveal_whether_the_email_was_registered(client, db_session, academy, outbox):
    sign_up(client, email="brand.new@example.test")
    _existing(db_session, academy)
    sign_up(client)
    new = client.post("/api/auth/login", json={"email": "brand.new@example.test", "password": PW})
    registered = client.post("/api/auth/login", json={"email": EMAIL, "password": PW})
    assert new.status_code == registered.status_code


# ---- an unverified sign-up is replaced (contract open question 5) ---------------------------------------------------

def test_newer_sign_up_replaces_an_unverified_one(client, db_session, academy, outbox):
    other = Academy(name="Second Academy", join_code="WXYZ6789")
    db_session.add(other)
    db_session.commit()
    sign_up(client, full_name="First Try", password="FirstPass1", confirm_password="FirstPass1")
    first = the_user(db_session)
    first_id, first_created, first_code = first.id, first.created_at, otp_of(outbox)
    client.post("/api/auth/forgot-password", json={"email": EMAIL})  # PO decision 6: a notice, no link
    assert outbox.list_messages(kind="password_reset") == [] and len(outbox.list_messages(kind="signup_unfinished")) == 1
    # a link issued before decision 6 must die with the replaced sign-up all the same
    from app.invites.security import hash_token, new_token
    from app.models import PasswordResetToken
    from app.models.base_mixins import utcnow
    reset_token = new_token()
    db_session.add(PasswordResetToken(user_id=first_id, token_hash=hash_token(reset_token),
                                      expires_at=utcnow() + timedelta(hours=24)))
    db_session.commit()
    verify(client, wrong(first_code))

    # at once, inside the 60 s cooldown: a corrected form must still get a working code
    r = sign_up(client, full_name="Second Try", academy_code="wxyz6789", linkedin_url="pk.linkedin.com/in/example-two")
    assert r.status_code == 202 and r.json() == ACCEPTED
    user = the_user(db_session)
    assert db_session.query(User).count() == 1 and user.id == first_id
    assert user.full_name == "Second Try" and user.academy_id == other.id
    assert user.linkedin_url == "https://www.linkedin.com/in/example-two"
    assert verify_password(PW, user.password_hash) and not verify_password("FirstPass1", user.password_hash)
    assert user.created_at >= first_created
    assert len(outbox.list_messages(kind="otp")) == 2 and outbox.list_messages(kind="signup_notice") == []
    assert db_session.query(OtpCode).filter(OtpCode.consumed_at.is_(None)).count() == 1
    assert client.get(f"/api/auth/reset-password/{reset_token}").status_code == 410
    second_code = otp_of(outbox)
    if first_code != second_code:  # one chance in a million that both draws are equal
        assert verify(client, first_code).status_code == 422
    assert verify(client, second_code).status_code == 200


def test_replacing_never_sends_more_than_the_hourly_cap_and_kills_old_codes(client, db_session, academy, outbox):
    for _ in range(otp_service.MAX_SENDS_PER_HOUR):
        assert sign_up(client).status_code == 202
    last_code = otp_of(outbox)
    r = sign_up(client, password="Attacker1", confirm_password="Attacker1")
    assert r.status_code == 202 and r.json() == ACCEPTED
    assert len(outbox.list_messages(kind="otp")) == otp_service.MAX_SENDS_PER_HOUR
    # the details changed, so the code mailed for the earlier details must be dead
    assert verify(client, last_code).status_code == 422
    assert the_user(db_session).email_verified is False


def test_verified_pending_sign_up_is_not_replaced(client, db_session, academy, outbox):
    sign_up(client)
    assert verify(client, otp_of(outbox)).status_code == 200
    before = _snapshot(the_user(db_session))
    client.cookies.clear()
    assert sign_up(client, full_name="Mallory", password="Attacker1", confirm_password="Attacker1").json() == ACCEPTED
    assert _snapshot(the_user(db_session)) == before
    assert outbox.list_messages()[-1]["kind"] == "signup_notice"


def test_replace_loses_if_the_account_was_verified_meanwhile(db_session, academy):
    user = _existing(db_session, academy, role=Role.TUTOR, status=UserStatus.PENDING, email_verified=True)
    assert signup_service._replace_unverified(db_session, user.id, {"full_name": "Mallory"}) is False
    assert the_user(db_session).full_name == "Owner Of Address"


def test_two_submissions_at_once_give_202_not_500(client, db_session, academy, outbox, monkeypatch):
    _existing(db_session, academy)
    real = db_session.scalar
    seen = []

    def stale_first_lookup(statement, *args, **kwargs):
        # the lookup by email runs before the other request has committed
        if "users.email =" in str(statement) and not seen:
            seen.append(True)
            return None
        return real(statement, *args, **kwargs)

    monkeypatch.setattr(db_session, "scalar", stale_first_lookup)
    r = sign_up(client)
    assert r.status_code == 202 and r.json() == ACCEPTED
    assert seen and db_session.query(User).count() == 1


# ---- email outage --------------------------------------------------------------------------------------------------

class _Down(EmailBackend):
    def send(self, message):
        raise EmailError("provider down")


def test_email_outage_never_changes_the_answer(client, db_session, academy):
    set_email_service(EmailService(_Down()))
    try:
        new = sign_up(client, email="brand.new@example.test")
        _existing(db_session, academy)
        registered = sign_up(client)
    finally:
        set_email_service(None)
    assert new.status_code == registered.status_code == 202


# ---- rate limit (NFR-14) -------------------------------------------------------------------------------------------

def test_ten_attempts_per_hour_counting_wrong_codes_and_field_errors(client, db_session, academy, outbox):
    for i in range(5):
        assert sign_up(client, academy_code=f"ZZZZ999{i + 2}").status_code == 422
    for _ in range(4):
        assert client.post("/api/signup/tutor", json={}).status_code == 422
    assert sign_up(client, email="tenth@example.test").status_code == 202
    sent = len(outbox.list_messages())

    r = sign_up(client)  # a correct code does not get through any more
    assert r.status_code == 429, r.text
    err = r.json()["error"]
    assert err["code"] == "rate_limited" and 0 < err["retry_after_seconds"] <= 3601
    assert r.headers["retry-after"] == str(err["retry_after_seconds"])
    assert client.post("/api/signup/tutor", json={}).status_code == 429
    assert db_session.query(User).count() == 1 and len(outbox.list_messages()) == sent


def test_rate_limit_can_be_switched_off_for_test_runs(client, academy, outbox, monkeypatch):
    monkeypatch.setenv("TUTOMAX_DISABLE_IP_LIMITS", "1")
    assert {sign_up(client, academy_code="ZZZZ9999").status_code for _ in range(15)} == {422}


def test_sign_up_limit_is_separate_from_the_otp_limits(client, academy, outbox):
    for _ in range(11):
        sign_up(client, academy_code="ZZZZ9999")
    assert verify(client, "000000").status_code == 422
