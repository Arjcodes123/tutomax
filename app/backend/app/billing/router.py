"""/api/admin/fee-structures and /api/admin/invoices (contract 13.4, S2-14). Academy Admin only, own academy only.
Owner: Javeria."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.billing import service
from app.billing.schemas import FeeIn
from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.enrollment.schemas import MAX_ID
from app.models import Role, User

router = APIRouter(prefix="/admin", tags=["admin: billing"])

admin_required = require_roles(Role.ACADEMY_ADMIN)
FeeId = Path(ge=1, le=MAX_ID)


@router.get("/fee-structures")
def fee_structures(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.list_fees(db, admin)


@router.post("/fee-structures", status_code=201)
def create_fee(body: FeeIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.create_fee(db, admin, body)


@router.put("/fee-structures/{fee_id}")
def update_fee(body: FeeIn, fee_id: int = FeeId, admin: User = Depends(admin_required),
               db: Session = Depends(get_db)):
    return service.update_fee(db, admin, fee_id, body)


@router.post("/fee-structures/{fee_id}/deactivate")
def deactivate_fee(fee_id: int = FeeId, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.deactivate_fee(db, admin, fee_id)


@router.get("/invoices")
def invoices(status: Literal["paid", "unpaid", "overdue"] | None = Query(None),
             student_user_id: int | None = Query(None, ge=1, le=MAX_ID),
             admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.list_invoices(db, admin, today_for(db, admin), status, student_user_id)


@router.get("/invoices/{invoice_id}")
def invoice(invoice_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
            db: Session = Depends(get_db)):
    return service.get_invoice(db, admin, invoice_id, today_for(db, admin))


@router.post("/invoices/{invoice_id}/reminder")
def reminder(invoice_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
             db: Session = Depends(get_db), mailer: EmailService = Depends(get_email_service)):
    return service.send_reminder(db, admin, invoice_id, today_for(db, admin), mailer)
