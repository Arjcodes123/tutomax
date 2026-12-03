"""GET /api/admin/grades?student_user_id= (contract 15.4, FR-3.5, screens 40 and 45). Academy Admin, own academy only."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.grades.history import grade_history
from app.models import Role, User

router = APIRouter(prefix="/admin", tags=["admin: grades"])

admin_required = require_roles(Role.ACADEMY_ADMIN)


@router.get("/grades")
def admin_grades(student_user_id: int = Query(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    student = db.get(User, student_user_id)  # a deactivated student's history stays readable, like their invoices
    if student is None or student.academy_id != admin.academy_id or student.role != Role.STUDENT:
        raise ApiError(404, "not_found", "We could not find that student.")
    return grade_history(db, student)
