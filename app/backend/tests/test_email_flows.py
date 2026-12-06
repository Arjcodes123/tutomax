"""S2-23 / S2-20 end to end through the emails (Day 8, Javeria): tutor sign-up with an academy code, the wrong and the
valid code, approval and rejection mails, invitation mails, reset mail. Every link in every mail must point to a page
that exists in the frontend (App.tsx and the admin portal). Mail is read from the console outbox, the same way the
"Email preview" page reads it."""
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from app.email import ConsoleEmailBackend, templates
from app.models import Academy, Class, Role, User, UserStatus
from test_auth_api import PW, login, make_user

CODE_MESSAGE = "That academy code is not valid. Please check the code with your academy."
FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "src"


def frontend_routes() -> set[str]:
    app_tsx = (FRONTEND / "App.tsx").read_text(encoding="utf-8")
    return set(re.findall(r'<Route[^>]*\bpath="([^"]+)"', app_tsx))


def admin_routes() -> set[str]:
    return set(re.findall(r'<Route[^>]*\bpath="([^"]+)"', (FRONTEND / "admin" / "AdminPortal.tsx").read_text(encoding="utf-8")))


def _matches(route: str, path: str) -> bool:
    parts = re.split(r"(:\w+|\*)", route)  # ":kind" is one path segment, "*" is the rest
    pattern = "".join("[^/]+" if p.startswith(":") else ".*" if p == "*" else re.escape(p) for p in parts)
    return re.fullmatch(pattern, path) is not None


def page_exists(path: str) -> bool:
    for route in frontend_routes():
        if route == "*":  # the "not found" page does not count
            continue
        if route == "/admin/*":  # the portal has its own routes
            if path.startswith("/admin/") and any(_matches(r, path[len("/admin/"):]) for r in admin_routes()
                                                  if r not in ("*",)):
                return True
        elif _matches(route, path) or (route.endswith("/*") and path == route[:-2]):
            return True
    return False


@pytest.fixture()
def outbox():
    return ConsoleEmailBackend()


@pytest.fixture()
def world(db_session):
    db = db_session
    academy = Academy(name="Zebrafinch Tutoring House")
    db.add(academy)
    db.commit()
    admin = make_user(db, email="admin@zebra.test", role=Role.ACADEMY_ADMIN)
    admin.academy_id, admin.full_name = academy.id, "Zeba Admin"
    db.commit()
    return {"db": db, "academy": academy, "admin": admin, "code": academy.join_code}


def signup(client, code, email="ali@example.test", name="Ali Raza"):
    return client.post("/api/signup/tutor", json={
        "full_name": name, "email": email, "password": "Secret123", "confirm_password": "Secret123",
        "linkedin_url": "linkedin.com/in/example-" + email.split("@")[0], "academy_code": code})


def token_of(message) -> str:
    return parse_qs(urlparse(re.search(r"https?://\S+", message["body_text"]).group(0)).query)["token"][0]


def admin_in(client):
    client.post("/api/auth/logout")
    assert login(client, "admin@zebra.test").status_code == 200


def test_wrong_code_gives_the_message_and_sends_nothing(client, world, outbox):
    r = signup(client, "NOTACODE")
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_academy_code"
    assert r.json()["error"]["message"] == CODE_MESSAGE and r.json()["error"]["fields"]["academy_code"] == CODE_MESSAGE
    assert outbox.list_messages() == []


def test_valid_code_sends_the_sign_up_code_and_never_names_the_academy(client, world, outbox):
    r = signup(client, world["code"])
    assert r.status_code == 202 and r.json()["otp_required"] is True
    [mail] = outbox.list_messages()
    assert (mail["to"], mail["kind"], mail["subject"]) == ("ali@example.test", "otp", "Your Tutomax verification code")
    assert re.search(r"code is \d{6}", mail["body_text"]) and "Zebrafinch" not in str(mail)
    assert mail["meta"]["otp"] in mail["body_text"]


def test_the_whole_application_through_the_mails(client, world, outbox):
    # Applicant A signs up, confirms the code, is pending; applicant B signs up and is rejected.
    for email in ("ali@example.test", "bina@example.test"):
        assert signup(client, world["code"], email).status_code == 202
        v = client.post("/api/otp/verify", json={"email": email, "code": outbox.latest(to=email, kind="otp")["meta"]["otp"]})
        assert v.status_code == 200 and v.json()["redirect_to"] == "/pending"
    client.post("/api/auth/logout")
    admin_in(client)
    requests = {r["email"]: r["id"] for r in client.get("/api/join-requests").json()["requests"]}
    assert set(requests) == {"ali@example.test", "bina@example.test"}

    approve = client.post(f"/api/join-requests/{requests['ali@example.test']}/approve")
    assert approve.status_code == 200 and approve.json()["email_sent"] is True
    mail = outbox.latest(to="ali@example.test", kind="join_approved")
    assert "Zebrafinch Tutoring House approved your application" in mail["body_text"]
    assert mail["subject"] == "Your Tutomax application was approved"
    assert client.post(f"/api/join-requests/{requests['bina@example.test']}/reject").status_code == 204
    rejected = outbox.latest(to="bina@example.test", kind="join_rejected")
    assert "not accepted" in rejected["body_text"] and "Zebrafinch" not in str(rejected["body_text"])

    # The admin can show all of it on the Email preview page.
    page = client.get("/api/email/outbox").json()
    kinds = {(m["to"], m["kind_label"]) for m in page["messages"]}
    assert {("ali@example.test", "Sign-up code"), ("ali@example.test", "Application approved"),
            ("bina@example.test", "Application rejected")} <= kinds
    # (The sign-up code mail of the rejected person is gone from the page: the account it matched was deleted.)
    approved_link = next(m for m in page["messages"] if m["kind"] == "join_approved")["links"][0]
    assert approved_link["path"] == "/login" and page_exists("/login")

    # The approved tutor can now sign in; the rejected one cannot (account removed).
    client.post("/api/auth/logout")
    assert login(client, "ali@example.test", "Secret123").status_code == 200
    assert client.get("/api/auth/me").json()["status"] == "active"
    client.post("/api/auth/logout")
    assert login(client, "bina@example.test", "Secret123").status_code == 401


def test_invitation_mails_carry_a_link_that_opens_the_accept_page_for_each_role(client, world, outbox):
    db = world["db"]
    zain = make_user(db, email="zain@zebra.test", role=Role.STUDENT)
    zain.academy_id, zain.full_name = world["academy"].id, "Zain"
    cls = Class(academy_id=world["academy"].id, tutor_user_id=world["admin"].id, name="Math 101", subject="Math",
                code="M1", start_date=__import__("datetime").date.today())
    db.add(cls)
    db.commit()
    admin_in(client)
    cases = [("tutor", {}), ("student", {"class_id": cls.id}), ("parent", {"child_user_id": zain.id})]
    for role, extra in cases:
        r = client.post("/api/invitations", json={"email": f"{role}@zebra.test", "full_name": role.title(),
                                                   "role": role, **extra})
        assert r.status_code == 201 and r.json()["email_sent"] is True, r.text
    client.post("/api/auth/logout")
    for role, extra in cases:
        mail = outbox.latest(to=f"{role}@zebra.test", kind="invite")
        assert "Zebrafinch Tutoring House" in mail["subject"] and role in mail["body_text"]
        link = urlparse(re.search(r"https?://\S+", mail["body_text"]).group(0))
        assert link.path == "/invite/accept" and page_exists(link.path)
        token = parse_qs(link.query)["token"][0]
        assert client.get(f"/api/invitations/{token}").json()["role"] == role
        body = {"password": "Secret123", "confirm_password": "Secret123"}
        if role == "tutor":
            body["linkedin_url"] = "linkedin.com/in/example-invited-tutor"
        accepted = client.post(f"/api/invitations/{token}/accept", json=body)
        assert accepted.status_code == 201 and accepted.json()["otp_required"] is True
        assert accepted.json().get("link_applied", True) is True
        code = outbox.latest(to=f"{role}@zebra.test", kind="otp")["meta"]["otp"]
        assert client.post("/api/otp/verify", json={"email": f"{role}@zebra.test", "code": code}).status_code == 200
        client.post("/api/auth/logout")
    # The old link is dead once used (screen 06).
    assert client.get(f"/api/invitations/{token}").status_code == 410


def test_the_reset_mail_link_opens_the_reset_page_and_changes_the_password(client, world, outbox):
    r = client.post("/api/auth/forgot-password", json={"email": "admin@zebra.test"})
    assert r.status_code == 202
    mail = outbox.latest(to="admin@zebra.test", kind="password_reset")
    link = urlparse(re.search(r"https?://\S+", mail["body_text"]).group(0))
    assert link.path == "/reset-password" and page_exists(link.path)
    token = parse_qs(link.query)["token"][0]
    done = client.post("/api/auth/reset-password", json={"token": token, "password": "Brand-new-pw9",
                                                          "confirm_password": "Brand-new-pw9"})
    assert done.status_code in (200, 204), done.text
    assert login(client, "admin@zebra.test", "Brand-new-pw9").status_code == 200


# ---- every mail template: its links point to pages that exist -----------------------------------------------------
BASE = "http://localhost:5173"
ALL_TEMPLATES = [
    templates.invite_email("a@x.test", "A", "Acme", "tutor", f"{BASE}/invite/accept?token=t"),
    templates.signup_notice_email("a@x.test", f"{BASE}/login", f"{BASE}/forgot-password"),
    templates.join_approved_email("a@x.test", "A", "Acme", f"{BASE}/login"),
    templates.signup_unfinished_email("a@x.test", f"{BASE}/signup"),
    templates.invoice_reminder_email("a@x.test", "A", "Acme", "INV-1", "10", "PKR", "2026-12-01", False, f"{BASE}/login"),
    templates.attendance_alert_email("a@x.test", "A", "Acme", "Math", "2026-12-01", "09:00", f"{BASE}/login"),
    templates.password_reset_email("a@x.test", f"{BASE}/reset-password?token=t"),
    templates.report_ready_email("a@x.test", "A", "Acme", "reports for 2026-11", f"{BASE}/admin/reports"),
    templates.report_ready_email("a@x.test", "A", "Acme", "revenue report, 2026-11-01 to 2026-11-30",
                                 f"{BASE}/admin/reports/revenue"),
    templates.payment_receipt_email("a@x.test", "A", "Acme", "INV-1", "10", "PKR", "2026-12-01", "ref", f"{BASE}/home/fees"),
]


@pytest.mark.parametrize("message", ALL_TEMPLATES, ids=lambda m: f"{m.kind}-{m.subject[:20]}")
def test_every_link_in_every_mail_is_a_page_that_exists(message):
    from app.email.outbox import links_in
    links = links_in(message.body_text)
    assert links, "a mail with no link should not be in this list"
    for link in links:
        assert page_exists(urlparse(link["url"]).path), link


def test_the_page_check_itself_can_fail():
    assert page_exists("/login") and page_exists("/admin/reports/revenue") and page_exists("/home/fees")
    assert not page_exists("/nope") and not page_exists("/admin/nowhere")
