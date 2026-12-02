"""S2-14: fee structure API and invoice list / detail (contract 13.4, FR-4.1, 4.3, 4.7, NFR-9).

Generation does not exist yet, so the invoices here are inserted by the test."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.billing.calc import invoice_totals
from app.models import Academy, Class, Enrollment, FeeStructure, Invoice, InvoiceLine, Role
from app.models.base_mixins import utcnow
from test_auth_api import login, make_user

FEES = "/api/admin/fee-structures"
INVOICES = "/api/admin/invoices"
TODAY = date.today()


def add_user(db, academy, email, role, full_name="Sana Khan"):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, full_name
    db.commit()
    return user


def add_class(db, academy, tutor, code):
    cls = Class(academy_id=academy.id, tutor_user_id=tutor.id, name="Math 101", subject="Mathematics", code=code,
                start_date=date(2026, 9, 1))
    db.add(cls)
    db.commit()
    return cls


@pytest.fixture()
def world(db_session):
    out = {}
    for key, rate in (("mine", "16.50"), ("other", "0")):
        academy = Academy(name=f"{key.title()} Academy", currency="PKR", tax_rate=Decimal(rate))
        db_session.add(academy)
        db_session.commit()
        add_user(db_session, academy, f"admin@{key}.test", Role.ACADEMY_ADMIN)
        tutor = add_user(db_session, academy, f"tutor@{key}.test", Role.TUTOR)
        out[key] = academy
        out[f"{key}_class"] = add_class(db_session, academy, tutor, f"{key}-MATH")
        out[f"{key}_student"] = add_user(db_session, academy, f"s@{key}.test", Role.STUDENT, full_name="Zain Malik")
    return out


@pytest.fixture()
def admin(client, world):
    assert login(client, "admin@mine.test").status_code == 200
    return client


def body(**changes):
    return {"name": "Tuition", "class_id": None, "amount": "4500", "billing_cycle": "monthly", **changes}


def add_invoice(db, world, key="mine", fee=None, student=None, due=30, paid=False, start=date(2026, 11, 1),
                amount="1000.00"):
    academy, cls = world[key], world[f"{key}_class"]
    student = student or world[f"{key}_student"]
    if fee is None:
        fee = FeeStructure(academy_id=academy.id, class_id=cls.id, name="Math fee", amount=Decimal(amount))
        db.add(fee)
        db.flush()
    enrollment = db.query(Enrollment).filter_by(class_id=cls.id, student_user_id=student.id).first()
    if enrollment is None:
        enrollment = Enrollment(class_id=cls.id, student_user_id=student.id, start_date=date(2026, 9, 1))
        db.add(enrollment)
        db.flush()
    totals = invoice_totals([amount], academy.tax_rate)
    row = Invoice(academy_id=academy.id, enrollment_id=enrollment.id, student_user_id=student.id,
                  fee_structure_id=fee.id, period_start=start, period_end=start + timedelta(days=29),
                  due_date=TODAY + timedelta(days=due), currency=academy.currency, tax_rate=academy.tax_rate,
                  subtotal=totals.subtotal, tax_amount=totals.tax_amount, total=totals.total,
                  paid_at=utcnow() if paid else None,
                  lines=[InvoiceLine(description=f"{fee.name}, {start:%b %Y}", amount=totals.subtotal)])
    db.add(row)
    db.commit()
    return row


# --- fee structures ---

def test_empty_list_has_the_academys_currency_and_tax(admin):
    r = admin.get(FEES)
    assert r.status_code == 200
    assert r.json() == {"currency": "PKR", "tax_rate": "16.50", "fee_structures": []}


def test_create_academy_wide_and_class_fee(admin, world, db_session):
    cls = world["mine_class"]
    wide = admin.post(FEES, json={"name": "  Registration ", "amount": 120.1, "billing_cycle": "quarterly"})
    assert wide.status_code == 201, wide.text
    assert wide.json() == {"id": wide.json()["id"], "name": "Registration", "class_id": None, "class_name": None,
                           "amount": "120.10", "billing_cycle": "quarterly", "is_active": True}
    per_class = admin.post(FEES, json=body(class_id=cls.id, amount="4500.5"))
    assert per_class.status_code == 201
    assert per_class.json()["class_name"] == "Math 101" and per_class.json()["amount"] == "4500.50"
    assert [f["name"] for f in admin.get(FEES).json()["fee_structures"]] == ["Registration", "Tuition"]
    row = db_session.get(FeeStructure, per_class.json()["id"])
    assert row.academy_id == world["mine"].id and row.amount == Decimal("4500.50")


@pytest.mark.parametrize("amount", ["0", 0, "-5", "1.005", 0.30000000000000004, "abc", "", None, True, [], "NaN",
                                    "Infinity", "1e999999", "1000000000", 1e300])
def test_bad_amounts_are_field_errors(admin, amount):
    r = admin.post(FEES, json=body(amount=amount))
    assert r.status_code == 422, r.text
    assert list(r.json()["error"]["fields"]) == ["amount"]
    assert admin.get(FEES).json()["fee_structures"] == []


@pytest.mark.parametrize("amount,shown", [("0.01", "0.01"), (7, "7.00"), (" 12.50 ", "12.50"), ("1.100", "1.10"),
                                          ("999999999.99", "999999999.99")])
def test_good_amounts(admin, amount, shown):
    r = admin.post(FEES, json=body(amount=amount))
    assert r.status_code == 201 and r.json()["amount"] == shown


def test_every_missing_field_gets_a_message(admin):
    r = admin.post(FEES, json={})
    assert r.status_code == 422
    assert set(r.json()["error"]["fields"]) == {"name", "amount", "billing_cycle"}


@pytest.mark.parametrize("changes,field", [
    ({"name": "   "}, "name"), ({"name": "x" * 121}, "name"), ({"billing_cycle": "weekly"}, "billing_cycle"),
    ({"class_id": 0}, "class_id"), ({"class_id": "1"}, "class_id"), ({"class_id": 2**31}, "class_id")])
def test_other_field_errors(admin, changes, field):
    r = admin.post(FEES, json=body(**changes))
    assert r.status_code == 422 and list(r.json()["error"]["fields"]) == [field]


def test_class_must_be_own_and_active(admin, world, db_session):
    for class_id in (world["other_class"].id, 999999):
        assert admin.post(FEES, json=body(class_id=class_id)).status_code == 404
    world["mine_class"].is_active = False
    db_session.commit()
    r = admin.post(FEES, json=body(class_id=world["mine_class"].id))
    assert r.status_code == 409 and r.json()["error"]["code"] == "class_inactive"
    assert db_session.query(FeeStructure).count() == 0


def test_same_name_twice_for_the_same_target_is_refused(admin, world):
    cls = world["mine_class"].id
    first = admin.post(FEES, json=body()).json()
    again = admin.post(FEES, json=body(name="TUITION"))
    assert again.status_code == 409 and again.json()["error"]["code"] == "fee_exists"
    assert again.json()["error"]["fields"]["name"]
    assert admin.post(FEES, json=body(class_id=cls)).status_code == 201  # another target
    # saving a fee under its own name is fine; after deactivating, the name is free again
    assert admin.put(f"{FEES}/{first['id']}", json=body(amount="5000")).status_code == 200
    admin.post(f"{FEES}/{first['id']}/deactivate")
    assert admin.post(FEES, json=body()).status_code == 201


def test_edit_and_deactivate(admin, world):
    fee = admin.post(FEES, json=body()).json()
    url = f"{FEES}/{fee['id']}"
    changed = admin.put(url, json=body(name="New", class_id=world["mine_class"].id, amount="10",
                                       billing_cycle="quarterly"))
    assert changed.status_code == 200
    assert changed.json() == {"id": fee["id"], "name": "New", "class_id": world["mine_class"].id,
                              "class_name": "Math 101", "amount": "10.00", "billing_cycle": "quarterly",
                              "is_active": True}
    for _ in range(2):
        off = admin.post(f"{url}/deactivate")
        assert off.status_code == 200 and off.json()["is_active"] is False
    r = admin.put(url, json=body())
    assert r.status_code == 409 and r.json()["error"]["code"] == "fee_inactive"
    assert admin.get(FEES).json()["fee_structures"][0]["is_active"] is False
    assert admin.delete(url).status_code in (404, 405)  # there is no delete


def test_a_deactivated_class_may_stay_on_its_fee(admin, world, db_session):
    cls = world["mine_class"]
    fee = admin.post(FEES, json=body(class_id=cls.id)).json()
    cls.is_active = False
    db_session.commit()
    assert admin.put(f"{FEES}/{fee['id']}", json=body(class_id=cls.id, amount="1")).status_code == 200


def test_invoiced_fee_keeps_class_and_cycle_and_old_invoices_keep_their_amounts(admin, world, db_session):
    invoice = add_invoice(db_session, world)
    url = f"{FEES}/{invoice.fee_structure_id}"
    same = {"name": "Math fee", "class_id": world["mine_class"].id, "billing_cycle": "monthly"}
    for changes, field in (({"class_id": None}, "class_id"), ({"billing_cycle": "quarterly"}, "billing_cycle")):
        r = admin.put(url, json={**same, "amount": "1000", **changes})
        assert r.status_code == 409 and r.json()["error"]["code"] == "fee_in_use"
        assert list(r.json()["error"]["fields"]) == [field]
    r = admin.put(url, json={**same, "name": "Renamed", "amount": "2000"})
    assert r.status_code == 200 and r.json()["amount"] == "2000.00"
    world["mine"].tax_rate = Decimal("50")
    db_session.commit()
    shown = admin.get(f"{INVOICES}/{invoice.id}").json()
    assert (shown["subtotal"], shown["tax_rate"], shown["tax_amount"], shown["total"]) == (
        "1000.00", "16.50", "165.00", "1165.00")
    assert shown["description"] == "Math fee, Nov 2026"


def test_another_academys_fee_is_404_and_unchanged(admin, world, db_session):
    fee = FeeStructure(academy_id=world["other"].id, name="Theirs", amount=Decimal("5"))
    db_session.add(fee)
    db_session.commit()
    for r in (admin.put(f"{FEES}/{fee.id}", json=body()), admin.post(f"{FEES}/{fee.id}/deactivate"),
              admin.put(f"{FEES}/999999", json=body())):
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    db_session.refresh(fee)
    assert fee.name == "Theirs" and fee.is_active
    assert admin.get(FEES).json()["fee_structures"] == []
    assert admin.put(f"{FEES}/0", json=body()).status_code == 422


# --- invoices ---

def test_empty_invoice_list(admin):
    assert admin.get(INVOICES).json() == {"counts": {"paid": 0, "unpaid": 0, "overdue": 0}, "invoices": []}


def test_list_statuses_counts_order_and_filters(admin, world, db_session):
    second = add_user(db_session, world["mine"], "b@mine.test", Role.STUDENT, full_name="Amna Ali")
    overdue = add_invoice(db_session, world, due=-1, start=date(2026, 9, 1))
    due_today = add_invoice(db_session, world, due=0, start=date(2026, 10, 1))
    paid_late = add_invoice(db_session, world, due=-40, paid=True, start=date(2026, 11, 1))
    other_student = add_invoice(db_session, world, student=second, start=date(2026, 10, 1))
    add_invoice(db_session, world, key="other", due=-5)

    r = admin.get(INVOICES).json()
    assert r["counts"] == {"paid": 1, "unpaid": 2, "overdue": 1}
    assert [i["id"] for i in r["invoices"]] == [paid_late.id, other_student.id, due_today.id, overdue.id]
    assert [i["status"] for i in r["invoices"]] == ["paid", "unpaid", "unpaid", "overdue"]
    assert r["invoices"][0]["paid_at"].endswith("Z") and r["invoices"][3]["paid_at"] is None

    only = admin.get(INVOICES, params={"status": "overdue"}).json()
    assert [i["id"] for i in only["invoices"]] == [overdue.id] and only["counts"] == r["counts"]
    mine = admin.get(INVOICES, params={"student_user_id": second.id, "status": "paid"}).json()
    assert mine == {"counts": {"paid": 0, "unpaid": 1, "overdue": 0}, "invoices": []}
    second.is_active = False  # history stays visible
    db_session.commit()
    assert len(admin.get(INVOICES, params={"student_user_id": second.id}).json()["invoices"]) == 1


def test_invoice_object_and_detail(admin, world, db_session):
    invoice = add_invoice(db_session, world, amount="1000.03")
    expected = {
        "id": invoice.id, "number": f"INV-{invoice.id:05d}",
        "student": {"id": world["mine_student"].id, "full_name": "Zain Malik"}, "class_name": "Math 101",
        "description": "Math fee, Nov 2026", "period_start": "2026-11-01", "period_end": "2026-11-30",
        "due_date": (TODAY + timedelta(days=30)).isoformat(), "currency": "PKR", "subtotal": "1000.03",
        "tax_rate": "16.50", "tax_amount": "165.00", "total": "1165.03", "status": "unpaid", "paid_at": None}
    listed = admin.get(INVOICES).json()["invoices"][0]
    assert listed.pop("issued_at").endswith("Z")
    assert listed == expected
    detail = admin.get(f"{INVOICES}/{invoice.id}").json()
    detail.pop("issued_at")
    assert detail == {**expected, "lines": [{"description": "Math fee, Nov 2026", "amount": "1000.03"}],
                      "payments": []}


def test_academy_wide_invoice_has_no_class_name(admin, world, db_session):
    fee = FeeStructure(academy_id=world["mine"].id, class_id=None, name="Library", amount=Decimal("1000"))
    db_session.add(fee)
    db_session.commit()
    add_invoice(db_session, world, fee=fee)
    assert admin.get(INVOICES).json()["invoices"][0]["class_name"] is None


def test_invoice_scoping_and_bad_input(admin, world, db_session):
    theirs = add_invoice(db_session, world, key="other")
    for url in (f"{INVOICES}/{theirs.id}", f"{INVOICES}/999999",
                f"{INVOICES}?student_user_id={world['other_student'].id}", f"{INVOICES}?student_user_id=999999"):
        r = admin.get(url)
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found", url
    tutor_id = db_session.query(Class).filter_by(id=world["mine_class"].id).one().tutor_user_id
    assert admin.get(f"{INVOICES}?student_user_id={tutor_id}").status_code == 404
    for url in (f"{INVOICES}/0", f"{INVOICES}/abc", f"{INVOICES}?status=late", f"{INVOICES}?student_user_id=0"):
        assert admin.get(url).status_code == 422, url


# --- guards ---

ROUTES = [("get", FEES), ("post", FEES), ("put", f"{FEES}/1"), ("post", f"{FEES}/1/deactivate"), ("get", INVOICES),
          ("get", f"{INVOICES}/1")]


@pytest.mark.parametrize("who,status", [(None, 401), ("tutor@mine.test", 403), ("s@mine.test", 403)])
def test_only_the_academy_admin(client, world, db_session, who, status):
    if who:
        assert login(client, who).status_code == 200
    for method, url in ROUTES:
        r = client.request(method.upper(), url, json=body() if method != "get" else None)
        assert r.status_code == status, (method, url)
    assert db_session.query(FeeStructure).count() == 0
