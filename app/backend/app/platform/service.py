"""Onboard, list, view, suspend academies (FR-8.1). Only the Platform Admin reaches these (see router)."""
from datetime import timedelta

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.email.service import EmailService
from app.email.templates import invite_email
from app.invites.security import as_utc, hash_token, iso, new_token
from app.invites.service import INVITE_VALID_DAYS, frontend_url
from app.models import Academy, Class, Invitation, Role, User, UserStatus
from app.models.base_mixins import utcnow
from app.platform.schemas import AcademyOnboard, AdminInvite


def _name_taken(db: Session, name: str) -> bool:
    return db.scalar(select(Academy.id).where(func.lower(Academy.name) == name.lower()).limit(1)) is not None


def _academy_exists() -> ApiError:
    return ApiError(409, "academy_exists", "An academy with this name already exists.")


def _has_open_invitation(db: Session, email: str, replacing_admin_of: int | None = None) -> bool:
    """An unused, unexpired link to this address. One email is one account, so whoever accepted second of two links
    would be refused and that academy would have no admin. `replacing_admin_of`: that academy's own admin links do not
    count, a resend replaces them."""
    query = select(Invitation.id).where(Invitation.email == email, Invitation.used_at.is_(None),
                                        Invitation.expires_at > utcnow())
    if replacing_admin_of is not None:
        query = query.where(or_(Invitation.academy_id != replacing_admin_of,
                                Invitation.role != Role.ACADEMY_ADMIN))
    return db.scalar(query.limit(1)) is not None


def _already_invited() -> ApiError:
    # Same code as an existing account, so the pages show it under the email field.
    return ApiError(409, "email_exists", "This email already has an open invitation. Use another address.")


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
    if _has_open_invitation(db, data.admin_email):
        raise _already_invited()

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

    sent = _send_admin_invite(invite, academy, token, mailer)
    return {"academy": academy_payload(academy), "admin_invitation": _invite_payload(invite),
            "invitation_email_sent": sent}


def _invite_payload(invite: Invitation) -> dict:
    return {"id": invite.id, "email": invite.email, "full_name": invite.full_name,
            "expires_at": iso(invite.expires_at)}


def _send_admin_invite(invite: Invitation, academy: Academy, token: str, mailer: EmailService) -> bool:
    message = invite_email(invite.email, invite.full_name, academy.name, "Academy Admin",
                           f"{frontend_url()}/invite/accept?token={token}")
    message.meta["role"] = Role.ACADEMY_ADMIN.value  # the body says "Academy Admin", the meta keeps the API value
    return mailer.send_safe(message)


def get_academy(db: Session, academy_id: int) -> Academy:
    academy = db.get(Academy, academy_id)
    if academy is None:
        raise ApiError(404, "not_found", "We could not find that academy.")
    return academy


def academy_detail(db: Session, academy_id: int) -> dict:
    """Screen 57. Counts are of what is in use: active classes; active, verified, approved students and tutors."""
    academy = get_academy(db, academy_id)
    by_role = dict(db.execute(select(User.role, func.count()).where(
        User.academy_id == academy.id, User.is_active.is_(True), User.email_verified.is_(True),
        User.status == UserStatus.ACTIVE).group_by(User.role)).all())
    classes = db.scalar(select(func.count()).select_from(Class).where(
        Class.academy_id == academy.id, Class.is_active.is_(True)))
    users = db.scalar(select(func.count()).select_from(User).where(User.academy_id == academy.id))
    return {**academy_payload(academy), "user_count": users, "admin": _first_admin(db, academy.id),
            "class_count": classes, "student_count": by_role.get(Role.STUDENT, 0),
            "tutor_count": by_role.get(Role.TUTOR, 0)}


def set_active(db: Session, academy_id: int, active: bool) -> dict:
    """Suspend (False) or reactivate (True). Nothing is deleted; repeating the call changes nothing."""
    academy = get_academy(db, academy_id)
    academy.is_active = active
    db.commit()
    return academy_payload(academy)


def resend_admin_invite(db: Session, actor: User, academy_id: int, data: AdminInvite,
                        mailer: EmailService) -> dict:
    """A new link for the FIRST Academy Admin (expired, lost, or sent to the wrong address). Older open admin links of
    this academy stop working once the new email has gone out. Refused once an admin account exists."""
    academy = get_academy(db, academy_id)
    if not academy.is_active:
        raise ApiError(409, "academy_inactive", "This academy is suspended. Reactivate it before inviting its admin.")
    if db.scalar(select(User.id).where(User.academy_id == academy.id, User.role == Role.ACADEMY_ADMIN).limit(1)):
        raise ApiError(409, "admin_exists", "This academy's admin account already exists. They can sign in, or reset "
                                            "the password from the login page.")
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise ApiError(409, "email_exists", "This email already has an account. Use another address.")
    if _has_open_invitation(db, data.email, replacing_admin_of=academy.id):
        raise _already_invited()
    now = utcnow()
    token = new_token()
    invite = Invitation(academy_id=academy.id, invited_by_id=actor.id, email=data.email, full_name=data.full_name,
                        role=Role.ACADEMY_ADMIN, token_hash=hash_token(token),
                        expires_at=now + timedelta(days=INVITE_VALID_DAYS))
    db.add(invite)
    db.commit()
    sent = _send_admin_invite(invite, academy, token, mailer)
    if sent:  # after a failed send a link that arrived earlier still works (as in app/invites/service.py)
        db.execute(update(Invitation).where(
            Invitation.academy_id == academy.id, Invitation.role == Role.ACADEMY_ADMIN, Invitation.id < invite.id,
            Invitation.used_at.is_(None)).values(used_at=now))
        db.commit()
    return {"admin_invitation": _invite_payload(invite), "invitation_email_sent": sent}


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
