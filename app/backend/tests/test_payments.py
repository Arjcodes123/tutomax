"""S2-15: pay an invoice in test mode behind the PaymentGateway interface, with the keyless FakeGateway
(contract 16, FR-4.4 to 4.6, 5.3, NFR-12). Every outcome of a payment arrives as a signed webhook message."""
import json
import time
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import Invoice, ParentChild, Payment, PaymentEvent, Role
from app.models.base_mixins import utcnow
from app.payments.fake import FakeGateway
from app.payments.gateway import PaymentGateway, set_gateway
from test_auth_api import login, make_user
from test_billing_api import add_invoice, add_user, world  # noqa: F401  (world is a fixture)

OK_CARD = {"card_number": "4242 4242 4242 4242", "expiry": "12/30", "cvc": "123"}
DECLINED = {**OK_CARD, "card_number": "4000 0000 0000 0002"}
ME = "/api/me/invoices"


@pytest.fixture()
def gateway():
    fake = FakeGateway(secret="test-secret")
    set_gateway(fake)
    yield fake
    set_gateway(None)


@pytest.fixture()
def family(db_session, world):  # noqa: F811
    """A student with an unpaid invoice, a parent linked to them, another parent and student, and an invoice of the
    other academy."""
    mine = world["mine"]
    parent = add_user(db_session, mine, "mum@mine.test", Role.PARENT, full_name="Mum Malik")
    stranger = add_user(db_session, mine, "other.parent@mine.test", Role.PARENT, full_name="Not Related")
    sibling = add_user(db_session, mine, "sib@mine.test", Role.STUDENT, full_name="Sib Malik")
    db_session.add(ParentChild(parent_user_id=parent.id, child_user_id=world["mine_student"].id))
    db_session.commit()
    world.update(parent=parent, stranger=stranger, sibling=sibling)
    world["invoice"] = add_invoice(db_session, world)
    world["sib_invoice"] = add_invoice(db_session, world, student=sibling, start=world["invoice"].period_start.replace(month=10))
    world["other_invoice"] = add_invoice(db_session, world, key="other")
    return world


def as_user(client, email):
    client.post("/api/auth/logout")
    assert login(client, email).status_code == 200
    return client


def start(client, invoice):
    return client.post(f"{ME}/{invoice.id}/payments")


def pay(client, payment, card=OK_CARD):
    return client.post(payment["checkout"]["charge_url"], json=card)


def message(gateway, reference, kind="payment.succeeded", amount="1165.00", currency="PKR", event_id=None, **extra):
    body = json.dumps({"id": event_id or f"evt_{time.time_ns()}", "type": kind, "reference": reference,
                       "amount": amount, "currency": currency, **extra}).encode()
    return body, gateway.sign(body)


def post_webhook(client, body, signature, provider="fake"):
    headers = {"tutomax-signature": signature} if signature is not None else {}
    return client.post(f"/api/payments/webhook/{provider}", content=body, headers=headers)


def reload(db, invoice):
    db.expire_all()
    return db.get(Invoice, invoice.id)


# --- who sees what ---

def test_student_lists_own_invoices_with_amount_owed(client, family, gateway):
    as_user(client, "s@mine.test")
    r = client.get(ME)
    assert r.status_code == 200
    body = r.json()
    assert [row["id"] for row in body["invoices"]] == [family["invoice"].id]  # not the sibling's, not the other academy's
    assert body["currency"] == "PKR" and body["amount_owed"] == "1165.00"
    assert body["invoices"][0]["payable"] is True and body["invoices"][0]["status"] == "unpaid"


def test_parent_sees_only_linked_children_and_can_filter(client, family, gateway):
    as_user(client, "mum@mine.test")
    assert [row["id"] for row in client.get(ME).json()["invoices"]] == [family["invoice"].id]
    assert client.get(f"{ME}?child_user_id={family['mine_student'].id}").status_code == 200
    unlinked = client.get(f"{ME}?child_user_id={family['sibling'].id}")
    assert unlinked.status_code == 404 and unlinked.json()["error"]["code"] == "not_found"
    assert client.get(f"{ME}/{family['sib_invoice'].id}").status_code == 404


def test_parent_without_children_has_an_empty_list(client, family, gateway):
    as_user(client, "other.parent@mine.test")
    assert client.get(ME).json() == {"currency": "PKR", "amount_owed": "0.00", "invoices": []}


def test_other_peoples_invoices_are_404_for_detail_and_pay(client, family, gateway):
    as_user(client, "s@mine.test")
    for invoice in (family["sib_invoice"], family["other_invoice"]):
        assert client.get(f"{ME}/{invoice.id}").status_code == 404
        assert start(client, invoice).status_code == 404
    assert client.get(f"{ME}/99999").status_code == 404


def test_roles_and_sessions(client, family, gateway):
    assert client.get(ME).status_code == 401
    for email in ("admin@mine.test", "tutor@mine.test"):
        as_user(client, email)
        assert client.get(ME).status_code == 403
        assert start(client, family["invoice"]).status_code == 403


def test_detail_has_lines_and_attempts(client, family, gateway):
    as_user(client, "s@mine.test")
    detail = client.get(f"{ME}/{family['invoice'].id}").json()
    assert detail["lines"][0]["description"].startswith("Math fee") and detail["payments"] == []


# --- the payment flow ---

def test_success_marks_the_invoice_paid_and_the_admin_sees_the_attempt(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    started = start(client, family["invoice"])
    assert started.status_code == 201
    payment = started.json()
    assert payment["status"] == "pending" and payment["amount"] == "1165.00" and payment["currency"] == "PKR"
    assert payment["checkout"]["provider"] == "fake" and payment["checkout"]["reference"].startswith("FAKE-")
    assert reload(db_session, family["invoice"]).paid_at is None  # starting changes nothing
    done = pay(client, payment)
    assert done.status_code == 200
    assert done.json()["status"] == "succeeded" and done.json()["invoice_status"] == "paid"
    assert reload(db_session, family["invoice"]).paid_at is not None
    assert client.get(f"{ME}/{family['invoice'].id}").json()["status"] == "paid"
    assert client.get(f"{ME}").json()["amount_owed"] == "0.00"
    assert client.get(f"/api/me/payments/{payment['id']}").json()["status"] == "succeeded"
    as_user(client, "admin@mine.test")
    detail = client.get(f"/api/admin/invoices/{family['invoice'].id}").json()
    assert detail["status"] == "paid"
    assert [(p["result"], p["gateway"], p["amount"]) for p in detail["payments"]] == [("succeeded", "fake", "1165.00")]
    assert client.get("/api/admin/invoices").json()["counts"] == {"paid": 1, "unpaid": 1, "overdue": 0}


def test_decline_then_retry_pays(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    first = start(client, family["invoice"]).json()
    failed = pay(client, first, DECLINED)
    assert failed.status_code == 200 and failed.json()["status"] == "failed"
    assert failed.json()["failure_code"] == "card_declined" and "declined" in failed.json()["failure_message"]
    assert failed.json()["invoice_status"] == "unpaid"  # screen 51: the invoice stays unpaid
    assert reload(db_session, family["invoice"]).paid_at is None
    again = start(client, family["invoice"])
    assert again.status_code == 201 and again.json()["id"] != first["id"]  # retry: a new attempt
    assert pay(client, again.json()).json()["status"] == "succeeded"
    as_user(client, "admin@mine.test")
    payments = client.get(f"/api/admin/invoices/{family['invoice'].id}").json()["payments"]
    assert [p["result"] for p in payments] == ["succeeded", "failed"]  # newest first, the failure is kept
    assert payments[1]["failure_message"].startswith("Your card was declined")


@pytest.mark.parametrize("number, code", [("4000000000009995", "insufficient_funds"), ("4000000000000069", "expired_card"),
                                          ("4000000000000127", "incorrect_cvc"), ("4111111111111111", "not_a_test_card")])
def test_other_test_cards_fail_with_a_reason(client, family, gateway, number, code):
    as_user(client, "s@mine.test")
    result = pay(client, start(client, family["invoice"]).json(), {**OK_CARD, "card_number": number}).json()
    assert result["status"] == "failed" and result["failure_code"] == code


def test_badly_filled_card_form_is_422_and_the_attempt_stays_open(client, family, gateway):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    bad = pay(client, payment, {"card_number": "12", "expiry": "13/30", "cvc": "1"})
    assert bad.status_code == 422 and set(bad.json()["error"]["fields"]) == {"card_number", "expiry", "cvc"}
    old = pay(client, payment, {**OK_CARD, "expiry": "01/20"})
    assert old.status_code == 422 and old.json()["error"]["fields"]["expiry"] == "This card has expired."
    assert pay(client, payment, {}).status_code == 422
    assert client.get(f"/api/me/payments/{payment['id']}").json()["status"] == "pending"
    assert pay(client, payment).json()["status"] == "succeeded"


def test_pressing_pay_twice_returns_the_open_attempt(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    first = start(client, family["invoice"])
    second = start(client, family["invoice"])
    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"] and second.json()["checkout"] == first.json()["checkout"]
    assert db_session.query(Payment).count() == 1


def test_a_paid_invoice_cannot_be_paid_again_and_a_closed_attempt_cannot_be_charged(client, family, gateway):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    assert pay(client, payment).status_code == 200
    again = start(client, family["invoice"])
    assert again.status_code == 409 and again.json()["error"]["code"] == "invoice_paid"
    closed = pay(client, payment)
    assert closed.status_code == 409 and closed.json()["error"]["code"] == "payment_closed"


def test_an_overdue_invoice_can_be_paid(client, db_session, family, gateway):
    family["invoice"].due_date = utcnow().date() - timedelta(days=5)
    db_session.commit()
    as_user(client, "s@mine.test")
    assert client.get(f"{ME}/{family['invoice'].id}").json()["status"] == "overdue"
    assert pay(client, start(client, family["invoice"]).json()).json()["invoice_status"] == "paid"


def test_parent_pays_for_a_child_and_only_the_payer_can_use_the_attempt(client, db_session, family, gateway):
    as_user(client, "mum@mine.test")
    payment = start(client, family["invoice"]).json()
    as_user(client, "s@mine.test")  # the child cannot take over the parent's attempt
    assert client.get(f"/api/me/payments/{payment['id']}").status_code == 404
    assert pay(client, payment).status_code == 404
    as_user(client, "other.parent@mine.test")
    assert pay(client, payment).status_code == 404
    as_user(client, "mum@mine.test")
    assert pay(client, payment).json()["status"] == "succeeded"
    assert db_session.get(Payment, payment["id"]).payer_user_id == family["parent"].id
    as_user(client, "s@mine.test")
    assert client.get(f"{ME}/{family['invoice'].id}").json()["status"] == "paid"


def test_a_stale_open_attempt_expires_and_a_new_one_starts(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    old = start(client, family["invoice"]).json()
    row = db_session.get(Payment, old["id"])
    row.created_at = utcnow() - timedelta(minutes=45)
    db_session.commit()
    new = start(client, family["invoice"])
    assert new.status_code == 201 and new.json()["id"] != old["id"]
    db_session.expire_all()
    assert db_session.get(Payment, old["id"]).status == "failed" and db_session.get(Payment, old["id"]).failure_code == "expired"


# --- the webhook ---

def test_webhook_rejects_wrong_missing_and_old_signatures(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    body, good = message(gateway, payment["checkout"]["reference"])
    for signature in (None, "", "garbage", "ts=1;h1=abc", good.replace("h1=", "h1=0")):
        r = post_webhook(client, body, signature)
        assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_signature", signature
    forged = FakeGateway(secret="somebody-else").sign(body)
    assert post_webhook(client, body, forged).status_code == 400
    assert post_webhook(client, body + b" ", good).status_code == 400  # body changed after signing
    old = gateway.sign(body, stamp=int(time.time()) - 3600)
    assert post_webhook(client, body, old).status_code == 400
    assert db_session.query(PaymentEvent).count() == 0 and reload(db_session, family["invoice"]).paid_at is None


def test_webhook_without_a_session_marks_the_invoice_paid(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    client.post("/api/auth/logout")
    body, signature = message(gateway, payment["checkout"]["reference"])
    r = post_webhook(client, body, signature)
    assert r.status_code == 200 and r.json()["status"] == "applied"
    assert reload(db_session, family["invoice"]).paid_at is not None


def test_the_same_message_twice_changes_nothing(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    body, signature = message(gateway, payment["checkout"]["reference"], event_id="evt_same")
    assert post_webhook(client, body, signature).json()["status"] == "applied"
    first_paid = reload(db_session, family["invoice"]).paid_at
    again = post_webhook(client, body, signature)
    assert again.status_code == 200 and again.json() == {"status": "duplicate"}
    assert reload(db_session, family["invoice"]).paid_at == first_paid
    assert db_session.query(PaymentEvent).count() == 1


def test_unknown_reference_is_ignored_with_200(client, db_session, family, gateway):
    body, signature = message(gateway, "FAKE-DOES-NOT-EXIST")
    r = post_webhook(client, body, signature)
    assert r.status_code == 200 and r.json()["outcome"] == "ignored_unknown_reference"


def test_failure_after_success_and_success_after_failure(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    ok = start(client, family["invoice"]).json()
    reference = ok["checkout"]["reference"]
    assert post_webhook(client, *message(gateway, reference)).json()["status"] == "applied"
    late = post_webhook(client, *message(gateway, reference, "payment.failed", failure_code="card_declined"))
    assert late.json()["outcome"] == "ignored_payment_succeeded"  # a stray failure cannot undo a payment
    db_session.expire_all()
    assert db_session.get(Payment, ok["id"]).status == "succeeded" and reload(db_session, family["invoice"]).paid_at


def test_late_success_for_an_expired_attempt_is_applied(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    old = start(client, family["invoice"]).json()
    db_session.get(Payment, old["id"]).created_at = utcnow() - timedelta(minutes=45)
    db_session.commit()
    start(client, family["invoice"])  # expires the old one
    r = post_webhook(client, *message(gateway, old["checkout"]["reference"]))
    assert r.json()["outcome"] == "applied_succeeded"  # the money was taken: the invoice is paid
    assert reload(db_session, family["invoice"]).paid_at is not None


@pytest.mark.parametrize("amount, currency", [("1.00", "PKR"), ("1165.01", "PKR"), ("1165.00", "USD"), (None, "PKR")])
def test_money_that_does_not_match_never_pays(client, db_session, family, gateway, amount, currency):
    as_user(client, "s@mine.test")
    payment = start(client, family["invoice"]).json()
    r = post_webhook(client, *message(gateway, payment["checkout"]["reference"], amount=amount, currency=currency))
    assert r.status_code == 200 and r.json()["outcome"] == "rejected_amount_mismatch"
    assert reload(db_session, family["invoice"]).paid_at is None
    state = client.get(f"/api/me/payments/{payment['id']}").json()
    assert state["status"] == "failed" and state["failure_code"] == "amount_mismatch"


def test_two_successes_keep_the_first_paid_time_and_show_both(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    first = start(client, family["invoice"]).json()
    db_session.get(Payment, first["id"]).created_at = utcnow() - timedelta(minutes=45)
    db_session.commit()
    second = start(client, family["invoice"]).json()  # the first one expired
    assert post_webhook(client, *message(gateway, first["checkout"]["reference"])).json()["outcome"] == "applied_succeeded"
    paid_at = reload(db_session, family["invoice"]).paid_at
    r = post_webhook(client, *message(gateway, second["checkout"]["reference"]))
    assert r.json()["outcome"] == "applied_duplicate_payment"
    assert reload(db_session, family["invoice"]).paid_at == paid_at
    as_user(client, "admin@mine.test")
    results = [p["result"] for p in client.get(f"/api/admin/invoices/{family['invoice'].id}").json()["payments"]]
    assert results == ["succeeded", "succeeded"]


def test_bad_bodies_and_unknown_providers(client, family, gateway):
    for body in (b"not json", b"[]", b'{"id": 1}', json.dumps({"id": "e", "type": "payment.refunded", "reference": "x"}).encode()):
        r = post_webhook(client, body, gateway.sign(body))
        assert r.status_code == 400 and r.json()["error"]["code"] in ("invalid_payload", "unsupported_event"), body
    assert post_webhook(client, b"{}", "x", provider="paddle").status_code == 404
    assert client.get("/api/payments/webhook/fake").status_code == 405


def test_events_are_recorded_with_their_outcome(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    pay(client, start(client, family["invoice"]).json(), DECLINED)
    event = db_session.scalar(select(PaymentEvent))
    assert event.event_type == "payment.failed" and event.outcome == "applied_failed" and event.payment_id


# --- the interface ---

def test_another_gateway_name_is_unavailable_not_a_crash(client, family, monkeypatch):
    set_gateway(None)
    monkeypatch.setenv("TUTOMAX_PAYMENT_GATEWAY", "paddle")
    as_user(client, "s@mine.test")
    r = start(client, family["invoice"])
    assert r.status_code == 503 and r.json()["error"]["code"] == "gateway_unavailable"
    assert client.post("/api/payments/fake/FAKE-X/charge", json=OK_CARD).status_code == 503


def test_the_card_page_exists_only_for_the_fake_gateway(client, db_session, family):
    class Other(PaymentGateway):
        name = "other"

        def create_checkout(self, *, amount, currency, description):
            from app.payments.gateway import Checkout
            return Checkout("other", "OTHER-1", {"url": "https://example.test/pay"})

        def parse_webhook(self, body, signature):
            raise NotImplementedError

    set_gateway(Other())
    try:
        as_user(client, "s@mine.test")
        started = start(client, family["invoice"])
        assert started.status_code == 201 and started.json()["checkout"]["url"] == "https://example.test/pay"
        assert client.post("/api/payments/fake/OTHER-1/charge", json=OK_CARD).status_code == 404
    finally:
        set_gateway(None)


def test_default_gateway_is_the_fake_one_without_keys(monkeypatch):
    from app.payments.gateway import get_gateway
    monkeypatch.delenv("TUTOMAX_PAYMENT_GATEWAY", raising=False)
    assert get_gateway().name == "fake"


def test_money_is_kept_as_decimal_and_a_reminder_is_refused_after_payment(client, db_session, family, gateway):
    as_user(client, "s@mine.test")
    pay(client, start(client, family["invoice"]).json())
    assert db_session.scalar(select(Payment.amount)) == Decimal("1165.00")
    as_user(client, "admin@mine.test")
    r = client.post(f"/api/admin/invoices/{family['invoice'].id}/reminder")
    assert r.status_code == 409 and r.json()["error"]["code"] == "invoice_paid"


def test_two_starts_at_the_same_moment_leave_one_attempt(client, db_session, family, gateway):
    """Maneeha's Day 6 finding. The other request's row appears between our look and our write."""
    invoice_id = family["invoice"].id

    class Racing(FakeGateway):
        def create_checkout(self, **kwargs):
            payer = family["mine_student"]
            db_session.add(Payment(academy_id=payer.academy_id, invoice_id=invoice_id, payer_user_id=payer.id,
                                   gateway="fake", reference="FAKE-WINNER", amount=Decimal("1165.00"),
                                   currency="PKR", status="pending"))
            db_session.commit()
            return super().create_checkout(**kwargs)

    set_gateway(Racing(secret="test-secret"))
    as_user(client, "s@mine.test")
    r = start(client, family["invoice"])
    assert r.status_code == 200 and r.json()["reference"] == "FAKE-WINNER"
    assert len(db_session.scalars(select(Payment)).all()) == 1


def test_student_and_parent_each_get_their_own_attempt(client, db_session, family, gateway):
    """Day 6 bug: the open attempt of the other payer was handed out, and charging it answered 404."""
    as_user(client, "s@mine.test")
    mine = start(client, family["invoice"]).json()
    as_user(client, "mum@mine.test")
    r = start(client, family["invoice"])
    assert r.status_code == 201 and r.json()["reference"] != mine["reference"]
    assert pay(client, r.json()).json()["invoice_status"] == "paid"
    # the student's older attempt is still open, but the invoice is paid: the card must not be charged a second time
    as_user(client, "s@mine.test")
    late = pay(client, mine)
    assert late.status_code == 409 and late.json()["error"]["code"] == "invoice_paid"
    assert [p.status for p in db_session.scalars(select(Payment).order_by(Payment.id))] == ["pending", "succeeded"]
