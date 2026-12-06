"""/api/platform/users and /api/platform/health (contract 25). Platform Admin only; every other role gets 403."""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.models import Role, User
from app.platform import users_service

router = APIRouter(prefix="/platform", tags=["platform: users and health"])
platform_admin_required = require_roles(Role.PLATFORM_ADMIN)


@router.get("/users")
def users(q: str | None = Query(None, max_length=100),
          role: Literal["platform_admin", "academy_admin", "tutor", "student", "parent"] | None = None,
          academy_id: int | None = Query(None, ge=1, le=2**31 - 1),
          status: Literal["active", "pending", "deactivated"] | None = None,
          limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=1_000_000),
          _: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return users_service.list_users(db, q, role, academy_id, status, limit, offset)


@router.get("/health")
def health(_: User = Depends(platform_admin_required), db: Session = Depends(get_db)):
    return users_service.health(db)
