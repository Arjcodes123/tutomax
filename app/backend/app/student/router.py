"""GET /api/student/dashboard (contract 19). The signed-in student only."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.grades.history import grade_history
from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.models import Role, User
from app.student import service

router = APIRouter(prefix="/student", tags=["student"])

student_required = require_roles(Role.STUDENT)


@router.get("/dashboard")
def dashboard(student: User = Depends(student_required), db: Session = Depends(get_db)):
    return service.dashboard(db, student, today_for(db, student))


@router.get("/grades")
def grades(student: User = Depends(student_required), db: Session = Depends(get_db)):
    """Every grade row of the signed-in student, older values included (contract 15.4)."""
    return grade_history(db, student)
