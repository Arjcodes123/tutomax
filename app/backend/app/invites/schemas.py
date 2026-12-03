from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, StrictInt, field_validator

from app.enrollment.schemas import MAX_ID
from app.models import Role


class InvitationCreate(BaseModel):
    # Swagger pre-fills the request body with this: a valid one, so Execute does not answer 422 in a demo.
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "email": "new.tutor@brightminds.test", "full_name": "New Tutor", "role": "tutor"}]})

    email: str
    full_name: str
    role: Role
    # S2-08 (contract 12.2): a student can be put into a class, a parent linked to a child, when the invitation is accepted.
    class_id: StrictInt | None = None
    child_user_id: StrictInt | None = None

    @field_validator("class_id", "child_user_id")
    @classmethod
    def _id(cls, v):
        if v is not None and not 1 <= v <= MAX_ID:
            raise ValueError("Choose one from the list.")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or v.startswith("@") or v.endswith("@") or " " in v or len(v) > 254:
            raise ValueError("Enter a valid email address.")
        return v

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name is required.")
        return v[:200]


class AcceptInvitation(BaseModel):
    password: str
    confirm_password: str
    # Required for tutor invitations only (FR-1.12); ignored, whatever its type, for every other role.
    linkedin_url: Any = None
