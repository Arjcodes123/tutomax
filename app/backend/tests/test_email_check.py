"""python -m app.email.check (docs/email-delivery.md): with the console backend and a mocked Brevo; never the network."""
import io

import httpx

from app.email import BrevoEmailBackend, ConsoleEmailBackend
from app.email.check import main

SENDER = "no-reply@tutomax.test"


def brevo(handler, key="test-key-123", sender=SENDER):
    return BrevoEmailBackend(api_key=key, sender=sender, client=httpx.Client(transport=httpx.MockTransport(handler)))


def run(argv, backend, monkeypatch=None):
    out = io.StringIO()
    code = main(argv, backend=backend, out=out)
    return code, out.getvalue()


def senders(items):
    return lambda request: httpx.Response(200, json={"senders": items})


def test_console_check_shows_the_outbox_and_sends_a_file(tmp_path):
    code, text = run(["--to", "me@example.test"], ConsoleEmailBackend(tmp_path))
    assert code == 0 and "Nothing leaves this computer" in text and "Sent. Reference:" in text
    [msg] = ConsoleEmailBackend(tmp_path).list_messages(to="me@example.test")
    assert msg["subject"] == "Tutomax email test"


def test_missing_key_and_sender_are_named_and_nothing_is_sent():
    def boom(request):
        raise AssertionError("no request without a key")
    code, text = run(["--to", "me@example.test"], brevo(boom, key="", sender=""))
    assert code == 1 and "BREVO_API_KEY is empty" in text and "BREVO_SENDER is empty" in text


def test_verify_passes_when_the_sender_is_active_and_prints_no_key():
    seen = []
    def handler(request):
        seen.append((request.method, str(request.url), request.headers["api-key"]))
        return httpx.Response(200, json={"senders": [{"email": SENDER.upper(), "active": True}]})
    code, text = run(["--verify"], brevo(handler))
    assert code == 0 and "active" in text and "test-key-123" not in text
    assert seen == [("GET", "https://api.brevo.com/v3/senders", "test-key-123")]


def test_verify_reports_each_failure_in_plain_words():
    cases = [
        (lambda r: httpx.Response(401, json={"message": "x"}), "refused the key"),
        (lambda r: httpx.Response(500), "HTTP 500"),
        (lambda r: httpx.Response(200, text="<html>"), "could not be read"),
        (senders([{"email": "other@x.test", "active": True}]), "is not in your Brevo senders"),
        (senders([{"email": SENDER, "active": False}]), "not verified/active"),
    ]
    for handler, words in cases:
        code, text = run(["--verify"], brevo(handler))
        assert code == 1 and words in text and "test-key-123" not in text, words


def test_verify_survives_a_network_error():
    def down(request):
        raise httpx.ConnectError("secret detail")
    code, text = run(["--verify"], brevo(down))
    assert code == 1 and "ConnectError" in text and "secret detail" not in text


def test_a_real_send_through_a_mocked_brevo_and_its_failure():
    ok = lambda r: httpx.Response(201, json={"messageId": "<abc@brevo>"})
    code, text = run(["--to", "me@example.test"], brevo(ok))
    assert code == 0 and "<abc@brevo>" in text
    code, text = run(["--to", "me@example.test"], brevo(lambda r: httpx.Response(400, json={"message": "sender not valid"})))
    assert code == 2 and "HTTP 400" in text and "sender not valid" not in text and "test-key-123" not in text


def test_a_wrong_backend_name_is_exit_1(monkeypatch):
    monkeypatch.setenv("EMAIL_BACKEND", "smtp")
    out = io.StringIO()
    assert main([], out=out) == 1 and "unknown EMAIL_BACKEND" in out.getvalue()


# ---- a Brevo that refuses everything must never turn into a 500 at invite, sign-up code or reset
def test_a_failing_brevo_gives_email_sent_false_and_no_500(client, db_session):
    from app.email import EmailService, set_email_service
    from app.models import Academy, Role
    from test_auth_api import login, make_user
    academy = Academy(name="Alpha")
    db_session.add(academy)
    db_session.commit()
    admin = make_user(db_session, email="admin@alpha.test", role=Role.ACADEMY_ADMIN)
    admin.academy_id = academy.id
    db_session.commit()
    calls = []

    def refuse(request):
        calls.append(1)
        return httpx.Response(503, text="down")
    set_email_service(EmailService(brevo(refuse)))
    assert login(client, "admin@alpha.test").status_code == 200
    r = client.post("/api/invitations", json={"email": "t@alpha.test", "full_name": "T", "role": "tutor"})
    assert r.status_code == 201 and r.json()["email_sent"] is False
    client.post("/api/auth/logout")
    forgot = client.post("/api/auth/forgot-password", json={"email": "admin@alpha.test"})
    assert forgot.status_code == 202
    sign = client.post("/api/signup/tutor", json={
        "full_name": "Ali Raza", "email": "ali@alpha.test", "password": "Correct-horse9",
        "confirm_password": "Correct-horse9", "linkedin_url": "linkedin.com/in/example-ali",
        "academy_code": academy.join_code})
    assert sign.status_code == 202 and calls
