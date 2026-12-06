"""GET /api/terms and POST /api/admin/terms (contract 15.2, FR-3.4). Always the signed-in user's own academy."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.models import ACADEMY_ROLES, Role, User
from app.terms import service
from app.terms.schemas import TermIn

router = APIRouter(tags=["terms"])

member_required = require_roles(*ACADEMY_ROLES)
admin_required = require_roles(Role.ACADEMY_ADMIN)


@router.get("/terms")
def terms(user: User = Depends(member_required), db: Session = Depends(get_db)):
    return {"terms": service.list_terms(db, user.academy_id, today_for(db, user))}


@router.post("/admin/terms", status_code=201)
def create_term(body: TermIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.create_term(db, admin.academy_id, body, today_for(db, admin))
