"""GET /api/email/outbox (contract 21): the demo's way to see every email. Academy Admin and Platform Admin only."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.email import outbox
from app.models import Role, User

router = APIRouter(prefix="/email", tags=["email"])


@router.get("/outbox")
def read_outbox(kind: str | None = Query(None, max_length=40), to: str | None = Query(None, max_length=254),
                limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=100_000),
                viewer: User = Depends(require_roles(Role.ACADEMY_ADMIN, Role.PLATFORM_ADMIN)),
                db: Session = Depends(get_db)):
    return outbox.list_outbox(db, viewer, kind, to, limit, offset)
