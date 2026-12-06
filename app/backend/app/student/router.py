"""GET /api/student/dashboard (contract 19). The signed-in student only."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.models import Role, User
from app.student import service

router = APIRouter(prefix="/student", tags=["student"])

student_required = require_roles(Role.STUDENT)


@router.get("/dashboard")
def dashboard(student: User = Depends(student_required), db: Session = Depends(get_db)):
    return service.dashboard(db, student, date.today())
