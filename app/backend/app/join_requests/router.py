"""/api/join-requests (contract 11, S2-07). Academy Admin only, always the admin's own academy."""
from fastapi import APIRouter, Depends, Path, Response
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.enrollment.schemas import MAX_ID
from app.join_requests import service
from app.models import Role, User

router = APIRouter(prefix="/join-requests", tags=["join requests"])

admin_required = require_roles(Role.ACADEMY_ADMIN)
RequestId = Path(ge=1, le=MAX_ID)


@router.get("")
def list_requests(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"requests": service.list_requests(db, admin)}


@router.get("/code")
def get_code(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"join_code": service.join_code(db, admin)}


@router.post("/code/regenerate")
def regenerate_code(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"join_code": service.regenerate_code(db, admin)}


@router.post("/{request_id}/approve")
def approve(request_id: int = RequestId, admin: User = Depends(admin_required), db: Session = Depends(get_db),
            mailer: EmailService = Depends(get_email_service)):
    return service.approve(db, admin, request_id, mailer)


@router.post("/{request_id}/reject", status_code=204, response_class=Response)
def reject(request_id: int = RequestId, admin: User = Depends(admin_required), db: Session = Depends(get_db),
           mailer: EmailService = Depends(get_email_service)):
    service.reject(db, admin, request_id, mailer)
