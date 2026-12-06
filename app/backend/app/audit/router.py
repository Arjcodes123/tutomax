"""/api/admin/academy/settings and /api/admin/audit (contract 24). Academy Admin only, own academy only.
There is no route that edits or deletes an audit entry."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.audit import service
from app.audit.schemas import SettingsIn
from app.deps import get_db, require_roles
from app.models import Role, User

router = APIRouter(prefix="/admin", tags=["admin: settings and audit"])
admin_required = require_roles(Role.ACADEMY_ADMIN)


@router.get("/academy/settings")
def get_settings(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.settings_payload(db, admin)


@router.put("/academy/settings")
def put_settings(body: SettingsIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.update_settings(db, admin, body)


@router.get("/audit")
def audit(q: str | None = Query(None, max_length=100),
          entity_type: Literal["fee_structure", "academy_setting"] | None = None,
          action: Literal["created", "updated", "deactivated", "suspended", "reactivated"] | None = None,
          start_date: date | None = None, end_date: date | None = None,
          limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=1_000_000),
          admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.search(db, admin, q, entity_type, action, start_date, end_date, limit, offset)
