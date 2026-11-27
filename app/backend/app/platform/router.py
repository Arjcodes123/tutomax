"""/api/platform (contract section 9). Platform Admin only; every other role gets 403."""
from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.models import Role, User
from app.platform import service
from app.platform.schemas import AcademyOnboard, AdminInvite

router = APIRouter(prefix="/platform", tags=["platform"])

platform_admin_required = require_roles(Role.PLATFORM_ADMIN)
AcademyId = Path(ge=1, le=2**31 - 1)  # a huge number must be a 422, not a database overflow


@router.post("/academies", status_code=201)
def onboard(body: AcademyOnboard, user: User = Depends(platform_admin_required), db: Session = Depends(get_db),
            mailer: EmailService = Depends(get_email_service)):
    return service.onboard_academy(db, user, body, mailer)


@router.get("/academies")
def academies(_: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return {"academies": service.list_academies(db)}


@router.get("/academies/{academy_id}")
def academy(academy_id: int = AcademyId, _: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return service.academy_detail(db, academy_id)


@router.post("/academies/{academy_id}/suspend")
def suspend(academy_id: int = AcademyId, _: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return service.set_active(db, academy_id, False)


@router.post("/academies/{academy_id}/reactivate")
def reactivate(academy_id: int = AcademyId, _: User = Depends(platform_admin_required),
               db: Session = Depends(get_db)):
    return service.set_active(db, academy_id, True)


@router.post("/academies/{academy_id}/admin-invitation", status_code=201)
def resend_admin_invitation(body: AdminInvite, academy_id: int = AcademyId,
                            user: User = Depends(platform_admin_required), db: Session = Depends(get_db),
                            mailer: EmailService = Depends(get_email_service)):
    return service.resend_admin_invite(db, user, academy_id, body, mailer)
