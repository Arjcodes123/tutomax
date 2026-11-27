"""POST /api/signup/tutor (contract section 10). The only public endpoint that creates an account."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.email.service import EmailService, get_email_service
from app.otp.iplimit import signup_ip_limit
from app.signup import service
from app.signup.schemas import TutorSignup

router = APIRouter(prefix="/signup", tags=["signup"])


# The limit is a dependency, so it runs (and counts) before the fields and the academy code are checked (NFR-14).
@router.post("/tutor", status_code=202, dependencies=[Depends(signup_ip_limit)])
def sign_up_tutor(body: TutorSignup, db: Session = Depends(get_db),
                  mailer: EmailService = Depends(get_email_service)):
    return service.sign_up_tutor(db, body, mailer)
