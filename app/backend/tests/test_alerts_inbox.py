"""In-app alerts (contract 23, screens 52 and 53): list, unread count, mark read, own rows only."""
from datetime import timedelta

import pytest

from app.models import Academy, Notification, Role, UserStatus
from test_auth_api import login
from test_billing_generate import add_user, mail, w  # noqa: F401  (fixtures)
from app.billing.generate import generate_invoices
from test_billing_generate import add_fee, invoices
from test_notifications import TODAY, mark, parent_of, rows, run

URL = "/api/me/notifications"


def invoice_due(w, due):
    """An invoice for Zain (already enrolled by `mark`), due on `due`."""
    add_fee(w["db"], w["academy"], w["a"])
    generate_invoices(w["db"], TODAY)
    invoice = invoices(w["db"])[0]
    invoice.due_date = due
    w["db"].commit()
    return invoice


def as_(client, email):
    client.post("/api/auth/logout")
    assert login(client, email).status_code == 200


def test_a_student_sees_own_absence_alert_newest_first_and_the_parent_sees_hers(client, w, mail):
    parent_of(w)
    mark(w)
    invoice_due(w, TODAY + timedelta(days=2))
    run(w, mail)
    as_(client, "zain@mine.test")
    body = client.get(URL).json()
    assert body["total"] == 2 and body["unread"] == 2
    assert [n["event_type"] for n in body["notifications"]] == ["fee_due_soon", "attendance_absent"]
    absence = body["notifications"][1]
    assert absence["message"] == "You were marked absent in Class A on 2026-11-10."
    assert absence["status"] == "sent" and absence["read"] is False and absence["read_at"] is None
    assert absence["link"] == "/home" and absence["label"] == "Absence alert"
    assert body["notifications"][0]["link"] == "/home/fees"
    assert "mine.test" not in str(body)
    as_(client, "mum@mine.test")
    mine = client.get(URL).json()["notifications"]
    assert [n["event_type"] for n in mine] == ["fee_due_soon", "attendance_absent"]
    assert mine[1]["message"] == "Zain Malik was marked absent in Class A on 2026-11-10."
    assert "for Zain Malik" in mine[0]["message"]


def test_empty_state_for_a_person_with_no_alerts(client, w, mail):
    as_(client, "zain@mine.test")
    assert client.get(URL).json() == {"total": 0, "unread": 0, "notifications": []}
    assert client.get(URL + "/unread-count").json() == {"unread": 0}


def test_failed_and_pending_messages_are_not_shown_to_the_owner(client, w, mail):
    mark(w)
    mail.fail = True
    run(w, mail)
    w["db"].add(Notification(academy_id=w["academy"].id, user_id=w["zain"].id, event_type="fee_overdue",
                             reference="invoice:99", status="pending"))
    w["db"].commit()
    as_(client, "zain@mine.test")
    assert client.get(URL).json()["total"] == 0


def test_mark_one_read_is_idempotent_and_changes_the_count(client, w, mail):
    mark(w)
    invoice_due(w, TODAY + timedelta(days=2))
    run(w, mail)
    as_(client, "zain@mine.test")
    first = client.get(URL).json()["notifications"][0]["id"]
    done = client.post(f"{URL}/{first}/read")
    assert done.status_code == 200 and done.json()["read"] is True and done.json()["read_at"].endswith("Z")
    again = client.post(f"{URL}/{first}/read").json()
    assert again["read_at"] == done.json()["read_at"]
    assert client.get(URL + "/unread-count").json() == {"unread": 1}
    only = client.get(URL + "?unread_only=true").json()
    assert only["total"] == 1 and only["unread"] == 1 and only["notifications"][0]["id"] != first
    assert client.get(URL).json()["total"] == 2


def test_read_all_marks_only_own_rows(client, w, mail):
    parent_of(w)
    mark(w)
    run(w, mail)
    as_(client, "zain@mine.test")
    assert client.post(URL + "/read-all").json() == {"marked": 1}
    assert client.post(URL + "/read-all").json() == {"marked": 0}
    assert client.get(URL + "/unread-count").json() == {"unread": 0}
    as_(client, "mum@mine.test")
    assert client.get(URL + "/unread-count").json() == {"unread": 1}


def test_another_persons_or_unknown_id_is_404_and_the_row_stays_unread(client, w, mail):
    parent_of(w)
    mark(w)
    run(w, mail)
    zain = next(r for r in rows(w) if r.user_id == w["zain"].id)
    as_(client, "mum@mine.test")
    for nid in (zain.id, 99999):
        r = client.post(f"{URL}/{nid}/read")
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    w["db"].refresh(zain)
    assert zain.read_at is None


def test_an_academy_other_than_the_owners_is_never_shown(client, w, mail):
    other = Academy(name="Other")
    w["db"].add(other)
    w["db"].commit()
    far = add_user(w["db"], other, "far@other.test", Role.STUDENT, name="Far")
    w["db"].add(Notification(academy_id=other.id, user_id=far.id, event_type="fee_overdue", reference="invoice:9",
                             status="sent"))
    w["db"].commit()
    as_(client, "zain@mine.test")
    assert client.get(URL).json()["total"] == 0
    as_(client, "far@other.test")
    body = client.get(URL).json()
    assert body["total"] == 1 and body["notifications"][0]["message"] == "Fee overdue"  # invoice gone: the label


def test_admin_sees_the_report_link_message(client, w, mail):
    as_(client, "admin@mine.test")
    assert client.post("/api/admin/notifications/report-ready",
                       json={"report_type": "revenue", "start_date": "2026-11-01", "end_date": "2026-11-30"}).status_code == 201
    body = client.get(URL).json()
    assert body["notifications"][0]["message"] == "Your revenue report, 2026-11-01 to 2026-11-30, is ready."
    assert body["notifications"][0]["link"] == "/admin/reports"


def test_paging_and_bad_values(client, w, mail):
    mark(w)
    invoice_due(w, TODAY + timedelta(days=2))
    run(w, mail)
    as_(client, "zain@mine.test")
    assert len(client.get(URL + "?limit=1").json()["notifications"]) == 1
    assert len(client.get(URL + "?limit=1&offset=1").json()["notifications"]) == 1
    for bad in ("?limit=0", "?limit=101", "?offset=-1"):
        assert client.get(URL + bad).status_code == 422
    assert client.post(f"{URL}/0/read").status_code == 422


def test_signed_out_is_401_and_a_pending_account_is_403(client, w, mail):
    for method, url in (("get", URL), ("get", URL + "/unread-count"), ("post", URL + "/read-all"), ("post", URL + "/1/read")):
        assert getattr(client, method)(url).status_code == 401
    add_user(w["db"], w["academy"], "pend@mine.test", Role.TUTOR, name="Pen Ding", status=UserStatus.PENDING)
    assert login(client, "pend@mine.test").status_code == 200  # a pending account can sign in but sees nothing
    r = client.get(URL)
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_pending"


def test_platform_admin_gets_an_empty_list(client, w, mail):
    from app.core.security import hash_password
    from app.models import User
    w["db"].add(User(email="boss@example-t.test", full_name="Boss", role=Role.PLATFORM_ADMIN,
                     password_hash=hash_password("Right-pass-1"), email_verified=True))
    w["db"].commit()
    assert login(client, "boss@example-t.test", "Right-pass-1").status_code == 200
    assert client.get(URL).json() == {"total": 0, "unread": 0, "notifications": []}
