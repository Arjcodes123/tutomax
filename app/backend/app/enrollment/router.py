"""/api/admin/students and /api/admin/enrollments (contract 12.4). Academy Admin only, own academy only.

Classes, tutor subjects and schedules under /api/admin are Qurat ul Ain's (contract 12.3)."""
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.enrollment import service
from app.enrollment.schemas import MAX_ID, EnrollIn, TransferIn
from app.models import Role, User

router = APIRouter(prefix="/admin", tags=["admin: enrollment"])

admin_required = require_roles(Role.ACADEMY_ADMIN)


@router.get("/students")
def students(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"students": service.list_students(db, admin)}


@router.get("/enrollments")
def enrollments(class_id: int | None = Query(None, ge=1, le=MAX_ID),
                student_user_id: int | None = Query(None, ge=1, le=MAX_ID),
                admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"enrollments": service.list_enrollments(db, admin, class_id, student_user_id)}


@router.post("/enrollments", status_code=201)
def enroll(body: EnrollIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.enroll(db, admin, body)


@router.post("/enrollments/{enrollment_id}/transfer")
def transfer(body: TransferIn, enrollment_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
             db: Session = Depends(get_db)):
    return service.transfer(db, admin, enrollment_id, body)
