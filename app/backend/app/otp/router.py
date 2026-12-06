from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.email.service import EmailService, get_email_service
from app.auth.router import redirect_for, user_payload
from app.core.security import session_token_for
from app.deps import ensure_academy_open, set_session_cookie
from app.models.base_mixins import utcnow
from app.otp import service
from app.otp.iplimit import resend_ip_limit, verify_ip_limit

router = APIRouter(prefix="/otp", tags=["otp"])

class VerifyBody(BaseModel):
    email: str
    code: str


class ResendBody(BaseModel):
    email: str


@router.post("/verify", dependencies=[Depends(verify_ip_limit)])
def verify(body: VerifyBody, response: Response, db: Session = Depends(get_db)):
    user = service.verify_otp(db, body.email, body.code)
    ensure_academy_open(user)  # suspended academy (S2-04): the email is verified, but no session is started
    user.last_login_at = utcnow()
    db.commit()
    set_session_cookie(response, session_token_for(user))  # same cookie as /auth/login (contract 4)
    return {"verified": True, "user": user_payload(user), "redirect_to": redirect_for(user)}


@router.post("/resend", status_code=202, dependencies=[Depends(resend_ip_limit)])
def resend(body: ResendBody, background: BackgroundTasks, db: Session = Depends(get_db),
           mailer: EmailService = Depends(get_email_service)):
    # S2-23: as in forgot-password, the lookup and the email happen after the answer has gone out, so an address
    # with an unfinished account does not answer later than an unknown one when the mail provider is slow.
    background.add_task(service.resend_otp_later, db.get_bind(), body.email, mailer)
    return {"resend_available_in_seconds": service.RESEND_COOLDOWN_SECONDS}
