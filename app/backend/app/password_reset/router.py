from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.email.service import EmailService, get_email_service
from app.otp.iplimit import forgot_ip_limit
from app.password_reset import service

router = APIRouter(prefix="/auth", tags=["password-reset"])


class ForgotBody(BaseModel):
    email: str


class ResetBody(BaseModel):
    token: str
    password: str
    confirm_password: str


@router.post("/forgot-password", status_code=202, dependencies=[Depends(forgot_ip_limit)])
def forgot_password(body: ForgotBody, background: BackgroundTasks, db: Session = Depends(get_db),
                    mailer: EmailService = Depends(get_email_service)):
    # S2-23: the lookup and the email happen after the answer has gone out, so a known address does not answer later.
    background.add_task(service.request_reset_later, db.get_bind(), body.email, mailer)
    return {"message": "Reset link emailed"}  # identical for known and unknown emails


@router.get("/reset-password/{token}")
def check_reset_token(token: str, db: Session = Depends(get_db)):
    service.find_open_token(db, token)
    return {"valid": True}


@router.post("/reset-password")
def reset_password(body: ResetBody, db: Session = Depends(get_db)):
    service.reset_password(db, body.token, body.password, body.confirm_password)
    return {"message": "Password updated"}
