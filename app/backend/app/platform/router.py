"""/api/platform (contract section 9). Platform Admin only; every other role gets 403."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.models import Role, User
from app.platform import service
from app.platform.schemas import AcademyOnboard

router = APIRouter(prefix="/platform", tags=["platform"])

platform_admin_required = require_roles(Role.PLATFORM_ADMIN)


@router.post("/academies", status_code=201)
def onboard(body: AcademyOnboard, user: User = Depends(platform_admin_required), db: Session = Depends(get_db),
            mailer: EmailService = Depends(get_email_service)):
    return service.onboard_academy(db, user, body, mailer)


@router.get("/academies")
def academies(_: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return {"academies": service.list_academies(db)}
