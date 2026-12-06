"""Payment API (S2-15, contract 16). Payer side: student and parent. Webhook: public, signature checked.
Owner: Javeria."""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Body, Depends, Path, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.enrollment.schemas import MAX_ID
from app.models import Role, User
from app.payments import service
from app.payments.fake import FakeGateway
from app.payments.gateway import PaymentGateway, get_gateway

router = APIRouter(tags=["payments"])

payer_required = require_roles(Role.STUDENT, Role.PARENT)


def gateway_in_use() -> PaymentGateway:
    try:
        return get_gateway()
    except LookupError as exc:
        raise ApiError(503, "gateway_unavailable", "Online payment is not available right now.") from exc


@router.get("/me/invoices")
def my_invoices(child_user_id: int | None = Query(None, ge=1, le=MAX_ID), user: User = Depends(payer_required),
                db: Session = Depends(get_db)):
    return service.list_invoices(db, user, today_for(db, user), child_user_id)


@router.get("/me/invoices/{invoice_id}")
def my_invoice(invoice_id: int = Path(ge=1, le=MAX_ID), user: User = Depends(payer_required),
               db: Session = Depends(get_db)):
    return service.get_invoice(db, user, invoice_id, today_for(db, user))


@router.post("/me/invoices/{invoice_id}/payments")
def start_payment(invoice_id: int = Path(ge=1, le=MAX_ID), user: User = Depends(payer_required),
                  db: Session = Depends(get_db), gateway: PaymentGateway = Depends(gateway_in_use)):
    payment, created = service.start_payment(db, user, invoice_id, gateway)
    return JSONResponse(payment, status_code=201 if created else 200)


@router.get("/me/payments/{payment_id}")
def my_payment(payment_id: int = Path(ge=1, le=MAX_ID), user: User = Depends(payer_required),
               db: Session = Depends(get_db)):
    return service.get_payment(db, user, payment_id, today_for(db, user))


@router.post("/payments/fake/{reference}/charge")
def fake_charge(reference: str = Path(min_length=1, max_length=64), body: dict[str, Any] = Body(default_factory=dict),
                user: User = Depends(payer_required), db: Session = Depends(get_db),
                gateway: PaymentGateway = Depends(gateway_in_use),
                mailer: EmailService = Depends(get_email_service)):
    """The fake gateway's card page (screen 49): not there when another gateway is configured."""
    if not isinstance(gateway, FakeGateway):
        raise ApiError(404, "not_found", "We could not find that page.")
    return service.fake_charge(db, user, reference, body, today_for(db, user), gateway, mailer)


@router.post("/payments/webhook/{provider}")
async def webhook(request: Request, provider: str = Path(min_length=1, max_length=20), db: Session = Depends(get_db),
                  mailer: EmailService = Depends(get_email_service)):
    """Called by the gateway, not by a browser: no cookie. The raw body and the signature header decide."""
    try:
        gateway = get_gateway(provider.lower())
    except LookupError as exc:
        raise ApiError(404, "not_found", "We could not find that page.") from exc
    body = await request.body()
    return service.handle_webhook(db, gateway, body, request.headers.get("tutomax-signature"), mailer)
