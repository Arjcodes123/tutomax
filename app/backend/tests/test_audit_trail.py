"""S2-21: fee and academy setting changes are recorded with who and when, searchable, and cannot be edited or deleted.
Also the academy settings API (contract 24) and the academy time zone (S2-23)."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError

from app.core.timezone import academy_today, local_day_start_utc, valid_timezone
from app.models import Academy, AuditLog, FeeStructure, Role
from test_auth_api import login, make_user

FEES, AUDIT, SETTINGS = "/api/admin/fee-structures", "/api/admin/audit", "/api/admin/academy/settings"


@pytest.fixture()
def admin(client, db_session):
    make_user(db_session, email="admin@horizon.test", role=Role.ACADEMY_ADMIN)
    assert login(client, email="admin@horizon.test").status_code == 200
    return client


def _fee(client, name="Maths monthly", amount="5000"):
    r = client.post(FEES, json={"name": name, "amount": amount, "billing_cycle": "monthly", "class_id": None})
    assert r.status_code == 201, r.text
    return r.json()


def test_creating_changing_and_deactivating_a_fee_write_three_entries(admin, db_session):
    fee = _fee(admin)
    r = admin.put(f"{FEES}/{fee['id']}", json={"name": "Maths monthly", "amount": "5500", "billing_cycle": "monthly",
                                               "class_id": None})
    assert r.status_code == 200, r.text
    assert admin.post(f"{FEES}/{fee['id']}/deactivate").status_code == 200
    body = admin.get(AUDIT).json()
    assert body["total"] == 3
    newest, middle, oldest = body["entries"]
    assert oldest["action"] == "created" and "Maths monthly" in oldest["summary"] and "5000.00" in oldest["summary"]
    assert middle["action"] == "updated" and middle["changes"] == [{"field": "amount", "old": "5000.00", "new": "5500.00"}]
    assert newest["action"] == "deactivated"
    for e in body["entries"]:
        assert e["actor"]["name"] == "Sana Khan" and e["actor"]["role"] == "academy_admin"
        assert e["entity_type"] == "fee_structure" and e["entity_id"] == fee["id"]
        assert e["created_at"].endswith("Z") or "+" in e["created_at"]


def test_an_unchanged_save_writes_nothing(admin):
    fee = _fee(admin)
    admin.put(f"{FEES}/{fee['id']}", json={"name": "Maths monthly", "amount": "5000", "billing_cycle": "monthly",
                                           "class_id": None})
    assert admin.get(AUDIT).json()["total"] == 1


def test_a_refused_change_leaves_no_entry(admin):
    fee = _fee(admin)
    r = admin.put(f"{FEES}/{fee['id']}", json={"name": "x", "amount": "-4", "billing_cycle": "monthly", "class_id": None})
    assert r.status_code == 422
    assert admin.get(AUDIT).json()["total"] == 1


def test_settings_change_is_recorded_and_returned(admin, db_session):
    r = admin.put(SETTINGS, json={"tax_rate": 16, "timezone": "Asia/Dubai", "idle_timeout_minutes": 45})
    assert r.status_code == 200, r.text
    assert r.json()["tax_rate"] == 16 and r.json()["timezone"] == "Asia/Dubai" and r.json()["idle_timeout_minutes"] == 45
    assert admin.get(SETTINGS).json()["timezone"] == "Asia/Dubai"
    entries = admin.get(AUDIT, params={"entity_type": "academy_setting"}).json()["entries"]
    fields = {c["field"]: (c["old"], c["new"]) for e in entries for c in e["changes"]}
    assert fields["tax_rate"] == ("0.00", "16.00") and fields["timezone"] == ("Asia/Karachi", "Asia/Dubai")
    assert fields["idle_timeout_minutes"] == (None, "45")
    assert admin.get("/api/auth/me").json()["idle_timeout_minutes"] == 45


@pytest.mark.parametrize("body", [{}, {"tax_rate": 101}, {"currency": "EURO"}, {"timezone": "Mars/Base"},
                                  {"timezone": "../etc/passwd"}, {"idle_timeout_minutes": 2}, {"colour": "red"}])
def test_bad_settings_are_refused_and_change_nothing(admin, body):
    assert admin.put(SETTINGS, json=body).status_code == 422
    assert admin.get(AUDIT).json()["total"] == 0


def test_the_academy_name_must_stay_unique(admin, db_session):
    db_session.add(Academy(name="Other Academy"))
    db_session.commit()
    r = admin.put(SETTINGS, json={"name": "other academy"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "academy_exists"
    assert admin.get(AUDIT).json()["total"] == 0


def test_the_academy_code_never_appears_in_the_trail(admin, db_session):
    from app.models.academy import unused_join_code
    academy = db_session.query(Academy).one()
    old = academy.join_code
    db_session.info["audit_actor"] = {"id": 1, "name": "Sana Khan", "role": "academy_admin"}
    academy.join_code = unused_join_code(db_session)
    db_session.commit()
    entry = admin.get(AUDIT).json()["entries"][0]
    assert entry["summary"].endswith("academy code changed") and old not in str(entry) and academy.join_code not in str(entry)


def test_search_by_text_actor_type_action_and_dates(admin, db_session):
    _fee(admin, "Physics weekly", "3000")
    _fee(admin, "Chemistry 100%", "4000")
    admin.put(SETTINGS, json={"currency": "usd"})
    assert admin.get(AUDIT, params={"q": "physics"}).json()["total"] == 1
    assert admin.get(AUDIT, params={"q": "100%"}).json()["total"] == 1  # % is text, not a wildcard
    assert admin.get(AUDIT, params={"q": "%"}).json()["total"] == 1
    assert admin.get(AUDIT, params={"q": "sana"}).json()["total"] == 3
    assert admin.get(AUDIT, params={"q": "currency"}).json()["total"] == 1
    assert admin.get(AUDIT, params={"entity_type": "fee_structure"}).json()["total"] == 2
    assert admin.get(AUDIT, params={"action": "updated"}).json()["total"] == 1
    assert admin.get(AUDIT, params={"q": "nothing like this"}).json() == {
        "total": 0, "limit": 50, "offset": 0, "entries": [], "timezone": "Asia/Karachi"}
    today = date.today().isoformat()
    assert admin.get(AUDIT, params={"start_date": "2999-01-01"}).json()["total"] == 0
    assert admin.get(AUDIT, params={"end_date": "2000-01-01"}).json()["total"] == 0
    assert admin.get(AUDIT, params={"start_date": "2000-01-01", "end_date": "2999-01-01"}).json()["total"] == 3
    page = admin.get(AUDIT, params={"limit": 2, "offset": 2}).json()
    assert page["total"] == 3 and len(page["entries"]) == 1
    assert admin.get(AUDIT, params={"limit": 500}).status_code == 422
    assert admin.get(AUDIT, params={"entity_type": "user"}).status_code == 422
    assert today  # dates are academy days; the range checks above do not depend on the clock


def test_date_filter_uses_the_academy_day(admin, db_session):
    _fee(admin)
    row = db_session.query(AuditLog).one()
    # 21:00 UTC on 4 Dec is 02:00 on 5 Dec in Karachi (UTC+5)
    db_session.execute(text("DROP TRIGGER audit_log_no_update"))
    db_session.execute(text("UPDATE audit_log SET created_at = :t"), {"t": datetime(2026, 12, 4, 21, 0)})
    db_session.commit()
    on = lambda d: admin.get(AUDIT, params={"start_date": d, "end_date": d}).json()["total"]  # noqa: E731
    assert on("2026-12-05") == 1 and on("2026-12-04") == 0


def test_only_my_academy_and_only_admins(client, db_session, admin):
    _fee(admin)
    other = Academy(name="Other Academy")
    db_session.add(other)
    db_session.commit()
    other_admin = make_user(db_session, email="boss@other.test", role=Role.ACADEMY_ADMIN)
    other_admin.academy_id = other.id
    db_session.commit()
    client.post("/api/auth/logout")
    assert login(client, email="boss@other.test").status_code == 200
    assert client.get(AUDIT).json()["total"] == 0
    client.put(SETTINGS, json={"tax_rate": 5})
    assert db_session.query(Academy).filter_by(name="Horizon Tutoring Academy").one().tax_rate == 0
    client.post("/api/auth/logout")
    make_user(db_session, email="t@horizon.test", role=Role.TUTOR)
    assert login(client, email="t@horizon.test").status_code == 200
    assert client.get(AUDIT).status_code == 403 and client.get(SETTINGS).status_code == 403
    client.post("/api/auth/logout")
    assert client.get(AUDIT).status_code == 401


def test_there_is_no_route_to_edit_or_delete_an_entry(admin):
    _fee(admin)
    for method in ("put", "patch", "delete", "post"):
        assert getattr(admin, method)(f"{AUDIT}/1").status_code in (404, 405)
        assert getattr(admin, method)(AUDIT).status_code in (404, 405)


def test_the_orm_and_the_database_refuse_to_change_or_delete_an_entry(admin, db_session):
    _fee(admin)
    row = db_session.query(AuditLog).one()
    row.summary = "tampered"
    with pytest.raises(RuntimeError, match="append-only"):
        db_session.commit()
    db_session.rollback()
    row = db_session.query(AuditLog).one()
    db_session.delete(row)
    with pytest.raises(RuntimeError, match="append-only"):
        db_session.commit()
    db_session.rollback()
    for sql in ("UPDATE audit_log SET summary = 'x'", "DELETE FROM audit_log"):
        with pytest.raises(DatabaseError, match="append-only"):
            db_session.execute(text(sql))
        db_session.rollback()
    assert db_session.query(AuditLog).one().summary != "tampered"


def test_a_change_with_nobody_signed_in_is_not_recorded(db_session):
    academy = Academy(name="Scripted Academy")
    db_session.add(academy)
    db_session.commit()
    db_session.add(FeeStructure(academy_id=academy.id, name="Seeded", amount=Decimal("10")))
    db_session.commit()
    assert db_session.query(AuditLog).count() == 0


def test_the_platform_admin_suspending_an_academy_is_recorded(client, db_session):
    academy = Academy(name="Crescent Tutors")
    db_session.add(academy)
    db_session.commit()
    make_user(db_session, email="boss@tutomax.test", role=Role.PLATFORM_ADMIN)
    assert login(client, email="boss@tutomax.test").status_code == 200
    assert client.post(f"/api/platform/academies/{academy.id}/suspend").status_code == 200
    row = db_session.query(AuditLog).one()
    assert (row.action, row.academy_id, row.actor_role) == ("suspended", academy.id, "platform_admin")


# ---- academy time zone (S2-23) ----
def test_timezone_names():
    assert valid_timezone("Asia/Karachi") and valid_timezone("UTC") and valid_timezone("Europe/London")
    assert not valid_timezone("") and not valid_timezone("Mars/Base") and not valid_timezone("../x")


def test_today_follows_the_academy_clock_not_the_server():
    karachi, london = Academy(timezone="Asia/Karachi"), Academy(timezone="Europe/London")
    moment = datetime(2026, 12, 4, 20, 30, tzinfo=timezone.utc)  # 01:30 on 5 Dec in Karachi
    assert academy_today(karachi, moment) == date(2026, 12, 5)
    assert academy_today(london, moment) == date(2026, 12, 4)
    assert academy_today(None, moment) == date(2026, 12, 5)  # default zone
    assert academy_today(Academy(timezone="garbage"), moment) == date(2026, 12, 5)  # a bad value never breaks a page
    assert local_day_start_utc(date(2026, 12, 5), "Asia/Karachi") == datetime(2026, 12, 4, 19, 0, tzinfo=timezone.utc)


def test_a_new_academy_has_the_default_zone(db_session):
    db_session.add(Academy(name="Z Academy"))
    db_session.commit()
    assert db_session.query(Academy).one().timezone == "Asia/Karachi"
