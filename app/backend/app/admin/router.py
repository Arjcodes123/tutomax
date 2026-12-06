"""/api/admin: dashboard (contract 12.1), tutors, classes and schedule (12.3). Academy Admin only, own academy only.

Students and enrollments under /api/admin are in app/enrollment/ (contract 12.4)."""
from datetime import date

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.admin import classes as class_service
from app.admin import dashboard as dashboard_service
from app.admin import students as student_service
from app.admin import terms as term_service
from app.admin.schemas import ClassIn, LeaveIn, ScheduleIn, SubjectsIn, TutorIn
from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.models import Role, User
from app.terms.schemas import TermIn

router = APIRouter(prefix="/admin", tags=["admin"])

admin_required = require_roles(Role.ACADEMY_ADMIN)
ClassId = Path(ge=1, le=MAX_ID)


@router.get("/dashboard")
def dashboard(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return dashboard_service.dashboard(db, admin, today_for(db, admin))


@router.get("/tutors")
def tutors(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"tutors": class_service.list_tutors(db, admin)}


@router.put("/tutors/{tutor_id}/subjects")
def tutor_subjects(body: SubjectsIn, tutor_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                   db: Session = Depends(get_db)):
    return class_service.set_subjects(db, admin, tutor_id, body.subjects)


@router.get("/classes")
def classes(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"classes": class_service.list_classes(db, admin)}


@router.get("/classes/{class_id}")
def get_class(class_id: int = ClassId, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return class_service.get_class(db, admin, class_id)


@router.post("/classes", status_code=201)
def create_class(body: ClassIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return class_service.create_class(db, admin, body)


@router.put("/classes/{class_id}")
def update_class(body: ClassIn, class_id: int = ClassId, admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    return class_service.update_class(db, admin, class_id, body)


@router.put("/classes/{class_id}/tutor")
def assign_tutor(body: TutorIn, class_id: int = ClassId, admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    return class_service.assign_tutor(db, admin, class_id, body.tutor_user_id)


@router.put("/classes/{class_id}/schedule")
def set_schedule(body: ScheduleIn, class_id: int = ClassId, admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    return class_service.set_schedule(db, admin, class_id, body)


@router.post("/classes/{class_id}/deactivate")
def deactivate_class(class_id: int = ClassId, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return class_service.deactivate_class(db, admin, class_id)


@router.put("/terms/{term_id}")
def update_term(body: TermIn, term_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                db: Session = Depends(get_db)):
    return term_service.update_term(db, admin, term_id, body, today_for(db, admin))


@router.get("/students/{student_id}")
def student_detail(student_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return student_service.detail(db, admin, student_id, today_for(db, admin))


@router.post("/students/{student_id}/leave")
def student_leave(body: LeaveIn, student_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                  db: Session = Depends(get_db)):
    return student_service.release(db, admin, student_id, body.leave_date, today_for(db, admin))
