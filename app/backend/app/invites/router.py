from __future__ import annotations

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.email.service import EmailService, get_email_service
from app.enrollment.schemas import MAX_ID
from app.invites import service
from app.invites.deps import academy_admin_required
from app.invites.schemas import AcceptInvitation, InvitationCreate
from app.invites.security import iso
from app.models import User
from app.otp.service import send_otp

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.post("", status_code=201)
def create_invitation(body: InvitationCreate, admin: User = Depends(academy_admin_required),
                      db: Session = Depends(get_db), mailer: EmailService = Depends(get_email_service)):
    inv, sent = service.create_invitation(db, admin, body.email, body.full_name, body.role, mailer,
                                          class_id=body.class_id, child_user_id=body.child_user_id)
    return {"id": inv.id, "email": inv.email, "role": inv.role.value, "expires_at": iso(inv.expires_at),
            "email_sent": sent}


def _created(inv, sent: bool) -> dict:
    return {"id": inv.id, "email": inv.email, "role": inv.role.value, "expires_at": iso(inv.expires_at),
            "email_sent": sent}


@router.get("")
def list_invitations(admin: User = Depends(academy_admin_required), db: Session = Depends(get_db)):
    return {"invitations": service.list_invitations(db, admin)}


@router.post("/{invitation_id}/resend", status_code=201)
def resend_invitation(invitation_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(academy_admin_required),
                      db: Session = Depends(get_db), mailer: EmailService = Depends(get_email_service)):
    return _created(*service.resend_invitation(db, admin, invitation_id, mailer))


@router.get("/{token}")
def get_invitation(token: str, db: Session = Depends(get_db)):
    return service.invitation_details(db, token)


@router.post("/{token}/accept", status_code=201)
def accept_invitation(token: str, body: AcceptInvitation, db: Session = Depends(get_db),
                      mailer: EmailService = Depends(get_email_service)):
    user = service.accept_invitation(db, token, body.password, body.confirm_password, body.linkedin_url)
    sent = send_otp(db, user, mailer)  # False: the account exists, the code page's Resend sends a new code
    out = {"email": user.email, "otp_required": True, "email_sent": sent}
    applied = getattr(user, "link_applied", None)  # only when the invitation named a class or a child (12.2)
    if applied is not None:
        out["link_applied"] = applied
    return out
