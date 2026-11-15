from __future__ import annotations

from pydantic import BaseModel, field_validator

from app.models import Role


class InvitationCreate(BaseModel):
    email: str
    full_name: str
    role: Role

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
