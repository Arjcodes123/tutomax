"""Onboard and list academies (FR-8.1). Only the Platform Admin reaches these (see router)."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.email.service import EmailService
from app.email.templates import invite_email
from app.invites.security import as_utc, hash_token, iso, new_token
from app.invites.service import INVITE_VALID_DAYS, frontend_url
from app.models import Academy, Invitation, Role, User
from app.models.base_mixins import utcnow
from app.platform.schemas import AcademyOnboard


def _name_taken(db: Session, name: str) -> bool:
    return db.scalar(select(Academy.id).where(func.lower(Academy.name) == name.lower()).limit(1)) is not None


def _academy_exists() -> ApiError:
    return ApiError(409, "academy_exists", "An academy with this name already exists.")


def academy_payload(academy: Academy) -> dict:
    return {"id": academy.id, "name": academy.name, "currency": academy.currency,
            "tax_rate": float(academy.tax_rate), "join_code": academy.join_code,
            "is_active": academy.is_active, "created_at": iso(academy.created_at)}


def onboard_academy(db: Session, actor: User, data: AcademyOnboard, mailer: EmailService) -> dict:
    """Academy and first Academy Admin invitation in ONE commit, then the email."""
    if _name_taken(db, data.name):
        raise _academy_exists()
    if db.scalar(select(User.id).where(User.email == data.admin_email)) is not None:
        # Unlike the academy admin's invite (generic text), the Platform Admin may see all users (FR-8.1).
        raise ApiError(409, "email_exists", "This email already has an account. Use another address.")

    academy = Academy(name=data.name, currency=data.currency, tax_rate=data.tax_rate)
    token = new_token()
    try:
        db.add(academy)
        db.flush()
        invite = Invitation(academy_id=academy.id, invited_by_id=actor.id, email=data.admin_email,
                            full_name=data.admin_full_name, role=Role.ACADEMY_ADMIN, token_hash=hash_token(token),
                            expires_at=utcnow() + timedelta(days=INVITE_VALID_DAYS))
        db.add(invite)
        db.commit()
    except IntegrityError:  # two requests with the same name at the same moment
        db.rollback()
        if _name_taken(db, data.name):
            raise _academy_exists()
        raise ApiError(409, "conflict", "The academy could not be created. Please try again.")

    message = invite_email(invite.email, invite.full_name, academy.name, "Academy Admin",
                           f"{frontend_url()}/invite/accept?token={token}")
    message.meta["role"] = Role.ACADEMY_ADMIN.value  # the body says "Academy Admin", the meta keeps the API value
    sent = mailer.send_safe(message)
    return {"academy": academy_payload(academy),
            "admin_invitation": {"id": invite.id, "email": invite.email, "full_name": invite.full_name,
                                 "expires_at": iso(invite.expires_at)},
            "invitation_email_sent": sent}


def _first_admin(db: Session, academy_id: int) -> dict | None:
    """The first Academy Admin account, else the newest unused admin invitation."""
    user = db.scalar(select(User).where(User.academy_id == academy_id, User.role == Role.ACADEMY_ADMIN)
                     .order_by(User.id).limit(1))
    if user is not None:
        # An accepted invite that has not passed the OTP step is not "joined" yet.
        return {"full_name": user.full_name, "email": user.email,
                "state": "joined" if user.email_verified else "invited"}
    invite = db.scalar(select(Invitation).where(
        Invitation.academy_id == academy_id, Invitation.role == Role.ACADEMY_ADMIN,
        Invitation.used_at.is_(None)).order_by(Invitation.id.desc()).limit(1))
    if invite is None:
        return None
    state = "invited" if as_utc(invite.expires_at) > utcnow() else "invite_expired"
    return {"full_name": invite.full_name, "email": invite.email, "state": state}


def list_academies(db: Session) -> list[dict]:
    """Alphabetical. One or two small queries per academy for the admin: fine for tens of academies."""
    counts = dict(db.execute(select(User.academy_id, func.count()).where(User.academy_id.is_not(None))
                             .group_by(User.academy_id)).all())
    return [{**academy_payload(a), "user_count": counts.get(a.id, 0), "admin": _first_admin(db, a.id)}
            for a in db.scalars(select(Academy).order_by(func.lower(Academy.name)))]
