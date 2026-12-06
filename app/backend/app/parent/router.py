"""Parent routes and the Academy Admin's link routes (contract 20)."""
from datetime import date

from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, StrictInt, field_validator
from sqlalchemy.orm import Session

from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.models import Role, User
from app.parent import service

admin_router = APIRouter(prefix="/admin", tags=["parent links"])
parent_router = APIRouter(prefix="/parent", tags=["parent"])

admin_required = require_roles(Role.ACADEMY_ADMIN)
parent_required = require_roles(Role.PARENT)


class LinkIn(BaseModel):
    parent_user_id: StrictInt
    child_user_id: StrictInt

    @field_validator("parent_user_id", "child_user_id")
    @classmethod
    def _id(cls, v: int) -> int:
        if not 1 <= v <= MAX_ID:
            raise ValueError("Choose one from the list.")
        return v


@admin_router.get("/parents")
def parents(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"parents": service.list_parents(db, admin)}


@admin_router.get("/parent-links")
def links(admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return {"links": service.list_links(db, admin)}


@admin_router.post("/parent-links", status_code=201)
def create_link(body: LinkIn, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return service.create_link(db, admin, body.parent_user_id, body.child_user_id)


@admin_router.delete("/parent-links/{link_id}", status_code=204, response_class=Response)
def remove_link(link_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                db: Session = Depends(get_db)):
    service.remove_link(db, admin, link_id)


@parent_router.get("/children")
def children(parent: User = Depends(parent_required), db: Session = Depends(get_db)):
    return {"children": service.list_children(db, parent, today_for(db, parent))}


@parent_router.get("/children/{child_id}/dashboard")
def child_dashboard(child_id: int = Path(ge=1, le=MAX_ID), parent: User = Depends(parent_required),
                    db: Session = Depends(get_db)):
    return service.child_dashboard(db, parent, child_id, today_for(db, parent))
