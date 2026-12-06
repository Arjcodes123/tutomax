"""Contract 21: the outbox page API (the demo's way to see every email) and the payment receipt."""
import json

import pytest

from app.email import BrevoEmailBackend, ConsoleEmailBackend, EmailService, set_email_service
from app.email.outbox import links_in
from app.email.templates import join_rejected_email
from app.models import Academy, Role
from test_auth_api import PW, login, make_user
from test_payments import OK_CARD, DECLINED, as_user, family, gateway, pay, start  # noqa: F401  (fixtures)
from test_billing_api import world  # noqa: F401

URL = "/api/email/outbox"


def person(db, academy, email, role, name="Person"):
    user = make_user(db, email=email, role=role)
    user.academy_id = academy.id if academy else None
    user.full_name = name
    db.commit()
    return user


@pytest.fixture()
def two(db_session):
    db = db_session
    a, b = Academy(name="Alpha Academy"), Academy(name="Beta Academy")
    db.add_all([a, b])
    db.commit()
    w = {"db": db, "a": a, "b": b}
    w["admin_a"] = person(db, a, "admin@alpha.test", Role.ACADEMY_ADMIN, "Alpha Admin")
    w["admin_a2"] = person(db, a, "admin2@alpha.test", Role.ACADEMY_ADMIN, "Alpha Admin Two")
    w["admin_b"] = person(db, b, "admin@beta.test", Role.ACADEMY_ADMIN, "Beta Admin")
    w["tutor_a"] = person(db, a, "tutor@alpha.test", Role.TUTOR, "Alpha Tutor")
    w["platform"] = person(db, None, "root@tutomax.test", Role.PLATFORM_ADMIN, "Root")
    return w


def sign_in(client, email):
    client.post("/api/auth/logout")
    assert login(client, email).status_code == 200


def invite(client, email, role="tutor", name="New Person"):
    r = client.post("/api/invitations", json={"email": email, "full_name": name, "role": role})
    assert r.status_code == 201, r.text


def test_the_admin_sees_the_invitation_with_a_working_link_and_not_other_academies(client, two):
    sign_in(client, "admin@alpha.test")
    invite(client, "new.tutor@alpha.test")
    sign_in(client, "admin@beta.test")
    invite(client, "new.tutor@beta.test")
    sign_in(client, "admin@alpha.test")
    body = client.get(URL).json()
    assert body["enabled"] is True and body["backend"] == "console" and body["note"] is None
    assert body["brevo"] == {"key_set": False, "sender_set": False}
    assert [m["to"] for m in body["messages"]] == ["new.tutor@alpha.test"]
    msg = body["messages"][0]
    assert msg["kind"] == "invite" and msg["kind_label"] == "Invitation" and "Alpha Academy" in msg["subject"]
    [link] = msg["links"]
    assert link["path"] == "/invite/accept" and link["url"].startswith("http") and "token=" in link["url"]
    assert body["kinds"] == ["invite"] and body["total"] == 1
    sign_in(client, "admin@beta.test")
    assert [m["to"] for m in client.get(URL).json()["messages"]] == ["new.tutor@beta.test"]


def test_the_platform_admin_sees_everything(client, two):
    sign_in(client, "admin@alpha.test")
    invite(client, "t1@alpha.test")
    sign_in(client, "admin@beta.test")
    invite(client, "t2@beta.test")
    sign_in(client, "root@tutomax.test")
    body = client.get(URL).json()
    assert {m["to"] for m in body["messages"]} == {"t1@alpha.test", "t2@beta.test"}
    assert [m["to"] for m in client.get(URL + "?to=BETA").json()["messages"]] == ["t2@beta.test"]


def test_filters_paging_newest_first(client, two):
    sign_in(client, "admin@alpha.test")
    for n in range(3):
        invite(client, f"t{n}@alpha.test")
    client.post("/api/auth/logout")
    client.post("/api/auth/forgot-password", json={"email": "tutor@alpha.test"})
    sign_in(client, "admin@alpha.test")
    body = client.get(URL).json()
    assert [m["to"] for m in body["messages"]][:3] == ["tutor@alpha.test", "t2@alpha.test", "t1@alpha.test"]
    assert body["kinds"] == ["invite", "password_reset"] and body["total"] == 4
    assert [m["to"] for m in client.get(URL + "?kind=password_reset").json()["messages"]] == ["tutor@alpha.test"]
    page = client.get(URL + "?limit=1&offset=1").json()
    assert page["total"] == 4 and [m["to"] for m in page["messages"]] == ["t2@alpha.test"]
    for bad in ("?limit=0", "?limit=201", "?offset=-1"):
        assert client.get(URL + bad).status_code == 422


def test_an_academy_admin_does_not_see_mail_to_other_admins_or_the_platform(client, two):
    backend = ConsoleEmailBackend()
    from app.email.templates import password_reset_email
    for to in ("admin2@alpha.test", "root@tutomax.test", "admin@alpha.test", "tutor@alpha.test"):
        backend.send(password_reset_email(to, "http://localhost:5173/reset-password?token=x"))
    sign_in(client, "admin@alpha.test")
    assert {m["to"] for m in client.get(URL).json()["messages"]} == {"admin@alpha.test", "tutor@alpha.test"}


def test_the_rejection_mail_is_shown_to_the_academy_that_rejected(client, two):
    ConsoleEmailBackend().send(join_rejected_email("gone@example.test", two["a"].id))
    ConsoleEmailBackend().send(join_rejected_email("gone2@example.test", two["b"].id))
    sign_in(client, "admin@alpha.test")
    [m] = client.get(URL).json()["messages"]
    assert m["to"] == "gone@example.test" and m["kind_label"] == "Application rejected"


def test_bad_files_are_skipped_and_the_body_stays_text(client, two):
    out = ConsoleEmailBackend().outbox_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "broken.json").write_text("{not json", encoding="utf-8")
    (out / "list.json").write_text("[1,2]", encoding="utf-8")
    (out / "noto.json").write_text(json.dumps({"kind": "x"}), encoding="utf-8")
    sign_in(client, "root@tutomax.test")
    body = client.get(URL)
    assert body.status_code == 200 and body.json()["messages"] == []


@pytest.mark.parametrize("email", ["tutor@alpha.test"])
def test_only_admins_read_the_outbox(client, two, email):
    sign_in(client, email)
    assert client.get(URL).status_code == 403


def test_no_session_is_401(client, two):
    assert client.get(URL).status_code == 401


def test_with_brevo_the_outbox_is_off_and_shows_no_secrets(client, two):
    set_email_service(EmailService(BrevoEmailBackend(api_key="secret-key-123", sender="no-reply@tutomax.test")))
    ConsoleEmailBackend().send(join_rejected_email("gone@example.test", two["a"].id))
    sign_in(client, "admin@alpha.test")
    r = client.get(URL)
    body = r.json()
    assert body["enabled"] is False and body["backend"] == "brevo" and body["messages"] == []
    assert body["brevo"] == {"key_set": True, "sender_set": True} and "real mail service" in body["note"]
    assert "secret-key-123" not in r.text and "gone@example.test" not in r.text


def test_links_are_found_and_trailing_punctuation_is_dropped():
    assert links_in("Open: http://localhost:5173/reset-password?token=abc. Thanks (https://x.test/login)") == [
        {"url": "http://localhost:5173/reset-password?token=abc", "path": "/reset-password"},
        {"url": "https://x.test/login", "path": "/login"}]
    assert links_in("") == [] and links_in(None) == []


# ---- the payment receipt (FR-4.5), the last email of the demo list
def test_a_paid_invoice_sends_a_receipt_to_the_payer_and_a_parent_gets_the_childs_name(client, family, gateway,
                                                                                      db_session):
    as_user(client, "mum@mine.test")
    payment = start(client, family["invoice"]).json()
    assert pay(client, payment).status_code == 200
    from app.email.outbox import _read
    mails = _read(ConsoleEmailBackend().outbox_dir)
    [receipt] = [m for m in mails if m["kind"] == "payment_receipt"]
    assert receipt["to"] == "mum@mine.test" and receipt["subject"].startswith("Payment received: invoice INV-")
    assert "1165.00 PKR" in receipt["body_text"] and "for " in receipt["body_text"]
    assert payment["reference"] in receipt["body_text"] and receipt["links"][0]["path"] == "/home/fees"
    from sqlalchemy import select
    from app.models import Notification
    row = db_session.scalars(select(Notification).where(Notification.event_type == "payment_receipt")).one()
    assert row.status == "sent" and row.user_id == family["parent"].id and row.attempts == 1


def test_a_declined_card_sends_no_receipt_and_a_student_receipt_has_no_other_name(client, family, gateway, db_session):
    as_user(client, "s@mine.test")
    first = start(client, family["invoice"]).json()
    assert pay(client, first, DECLINED).status_code == 200
    from app.email.outbox import _read
    assert [m for m in _read(ConsoleEmailBackend().outbox_dir) if m["kind"] == "payment_receipt"] == []
    second = start(client, family["invoice"]).json()
    assert pay(client, second).status_code == 200
    [receipt] = [m for m in _read(ConsoleEmailBackend().outbox_dir) if m["kind"] == "payment_receipt"]
    assert receipt["to"] == "s@mine.test" and " for " not in receipt["body_text"].split("invoice")[1].split("from")[0]
    from sqlalchemy import select
    from app.models import Notification
    row = db_session.scalars(select(Notification).where(Notification.event_type == "payment_receipt")).one()
    assert row.status == "sent" and row.reference == f"payment:{second['id']}"
