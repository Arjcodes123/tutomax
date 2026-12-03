"""Invitation business logic (FR-1.3, FR-1.4, UC-1)."""
from __future__ import annotations

import logging
import os
from datetime import date, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import SUSPENDED_MESSAGE
from app.email.service import EmailService
from app.email.templates import invite_email
from app.invites.errors import ApiError, invalid_link, validation
from app.invites.security import as_utc, hash_password, hash_token, iso, new_token, password_problem
from app.models import Academy, Class, Enrollment, Invitation, ParentChild, Role, User
from app.models.base_mixins import utcnow
from app.signup.linkedin import LINKEDIN_MESSAGE, normalise_linkedin_url

INVITE_VALID_DAYS = 7
INVITABLE_ROLES = {Role.TUTOR, Role.PARENT, Role.STUDENT}
log = logging.getLogger(__name__)


def frontend_url() -> str:
    return os.environ.get("TUTOMAX_FRONTEND_URL", "http://localhost:5173").rstrip("/")


def create_invitation(db: Session, admin: User, email: str, full_name: str, role: Role,
                      mailer: EmailService, class_id: int | None = None,
                      child_user_id: int | None = None) -> tuple[Invitation, bool]:
    """Returns the invitation and whether its email went out (S2-20). `class_id` (student) and `child_user_id`
    (parent) are checked now and applied when the invitation is accepted (S2-08, contract 12.2)."""
    if role not in INVITABLE_ROLES:
        raise validation({"role": "Role must be tutor, parent or student."})
    _check_links(db, admin, role, class_id, child_user_id)
    return _issue(db, admin, email, full_name, role, mailer, class_id, child_user_id)


def _check_links(db: Session, admin: User, role: Role, class_id: int | None, child_user_id: int | None) -> None:
    problems = {}
    if class_id is not None and role != Role.STUDENT:
        problems["class_id"] = "Only a student can be added to a class."
    if child_user_id is not None and role != Role.PARENT:
        problems["child_user_id"] = "Only a parent can be linked to a child."
    if problems:
        raise validation(problems)
    if class_id is not None:
        cls = db.get(Class, class_id)
        if cls is None or cls.academy_id != admin.academy_id:
            raise ApiError(404, "not_found", "We could not find that class.")
        if not cls.is_active:
            raise ApiError(409, "class_inactive", "This class is deactivated. Choose an active class.")
        if cls.end_date is not None and cls.end_date < date.today():
            raise validation({"class_id": f"{cls.name} ended on {cls.end_date.isoformat()}."})
    if child_user_id is not None:
        child = db.get(User, child_user_id)
        if (child is None or child.academy_id != admin.academy_id or child.role != Role.STUDENT
                or not child.is_active):
            raise ApiError(404, "not_found", "We could not find that student.")


EMAIL_EXISTS = "This email cannot be invited. Check the address or contact support."  # generic on purpose: PO decision Day 5


def _issue(db: Session, admin: User, email: str, full_name: str, role: Role,
           mailer: EmailService, class_id: int | None = None,
           child_user_id: int | None = None) -> tuple[Invitation, bool]:
    """New link for an address, shared by invite and resend."""
    if db.scalar(select(User).where(User.email == email)):
        raise ApiError(409, "email_exists", EMAIL_EXISTS)
    now = utcnow()
    # An open Academy Admin link (platform onboarding, S2-04 P1 remainder) must not be killed or taken over by a second
    # invitation of the same address. Same generic answer as above, so nothing about other academies leaks.
    if db.scalar(select(Invitation.id).where(
            Invitation.email == email, Invitation.role == Role.ACADEMY_ADMIN, Invitation.used_at.is_(None),
            Invitation.expires_at > now).limit(1)) is not None:
        raise ApiError(409, "email_exists", EMAIL_EXISTS)
    token = new_token()
    inv = Invitation(academy_id=admin.academy_id, invited_by_id=admin.id, email=email, full_name=full_name,
                     role=role, token_hash=hash_token(token), expires_at=now + timedelta(days=INVITE_VALID_DAYS),
                     class_id=class_id, child_user_id=child_user_id)
    db.add(inv)
    db.commit()
    academy = db.get(Academy, admin.academy_id)
    link = f"{frontend_url()}/invite/accept?token={token}"
    sent = mailer.send_safe(invite_email(email, full_name, academy.name, role.value, link))
    if sent:
        # A new invite for the same email replaces any older open one (acts as "resend"), but only once it has gone
        # out: after a failed send a link that arrived earlier still works.
        db.execute(update(Invitation).where(
            Invitation.email == email, Invitation.academy_id == admin.academy_id, Invitation.id < inv.id,
            Invitation.used_at.is_(None)).values(used_at=now))
        db.commit()
    return inv, sent


def list_invitations(db: Session, admin: User) -> list[dict]:
    """Invitations of this academy that nobody has accepted or replaced (contract 12.2, screen 11 area), newest first.
    One row per address: after a resend whose email failed there are two rows, and the newest one is shown. Academy
    Admin invitations belong to the Platform Admin and are not listed."""
    now = utcnow()
    rows = db.scalars(select(Invitation).where(
        Invitation.academy_id == admin.academy_id, Invitation.role != Role.ACADEMY_ADMIN,
        Invitation.used_at.is_(None)).order_by(Invitation.id.desc())).all()
    class_names = dict(db.execute(select(Class.id, Class.name).where(
        Class.id.in_({r.class_id for r in rows if r.class_id}))).all()) if rows else {}
    child_names = dict(db.execute(select(User.id, User.full_name).where(
        User.id.in_({r.child_user_id for r in rows if r.child_user_id}))).all()) if rows else {}
    seen, out = set(), []
    for inv in rows:
        if inv.email in seen:
            continue
        seen.add(inv.email)
        out.append({"id": inv.id, "email": inv.email, "full_name": inv.full_name, "role": inv.role.value,
                    "created_at": iso(inv.created_at), "expires_at": iso(inv.expires_at),
                    "state": "expired" if as_utc(inv.expires_at) <= now else "open",
                    "class_id": inv.class_id, "class_name": class_names.get(inv.class_id),
                    "child_user_id": inv.child_user_id, "child_name": child_names.get(inv.child_user_id)})
    return out


def resend_invitation(db: Session, admin: User, invitation_id: int, mailer: EmailService) -> tuple[Invitation, bool]:
    """A new link for the same address, name and role; the old link stops working once the new email has gone out.
    Only for an unused invitation of the admin's own academy (other academy, unknown, Academy Admin role: 404; used: 409)."""
    old = db.get(Invitation, invitation_id)
    if old is None or old.academy_id != admin.academy_id or old.role not in INVITABLE_ROLES:
        raise ApiError(404, "not_found", "We could not find that invitation.")
    if old.used_at is not None:
        raise ApiError(409, "invitation_used", "This invitation was already used or replaced.")
    # The class or child of the old link goes with it; it is checked again when the link is accepted.
    return _issue(db, admin, old.email, old.full_name, old.role, mailer, old.class_id, old.child_user_id)


def find_open_invitation(db: Session, token: str) -> Invitation:
    inv = db.scalar(select(Invitation).where(Invitation.token_hash == hash_token(token)))
    if inv is None or inv.used_at is not None or as_utc(inv.expires_at) <= utcnow():
        raise invalid_link()
    academy = db.get(Academy, inv.academy_id)
    if not academy.is_active:  # S2-04: nobody joins a suspended academy; the link works again after reactivation
        raise ApiError(403, "academy_suspended", SUSPENDED_MESSAGE)
    return inv


def invitation_details(db: Session, token: str) -> dict:
    inv = find_open_invitation(db, token)
    academy = db.get(Academy, inv.academy_id)
    inviter = db.get(User, inv.invited_by_id)
    return {"full_name": inv.full_name, "email": inv.email, "role": inv.role.value,
            "academy_name": academy.name, "invited_by_name": inviter.full_name if inviter else None}


def accept_invitation(db: Session, token: str, password: str, confirm: str,
                      linkedin_url: object = None) -> User:
    """Creates the user (unverified) and burns the invite. The caller then sends the OTP."""
    inv = find_open_invitation(db, token)
    problems = password_problem(password, confirm)
    profile = None
    if inv.role == Role.TUTOR:  # FR-1.12: every tutor; ignored for the other roles
        profile = normalise_linkedin_url(linkedin_url)
        if profile is None:
            problems["linkedin_url"] = LINKEDIN_MESSAGE
    if problems:
        raise validation(problems)
    now = utcnow()
    # Atomic claim (S1-16): two simultaneous accepts of one link both pass find_open_invitation, but only one UPDATE
    # can match used_at IS NULL. The loser gets the same 410 as a used link.
    claimed = db.execute(update(Invitation).where(Invitation.id == inv.id, Invitation.used_at.is_(None))
                         .values(used_at=now))
    if claimed.rowcount != 1:
        db.rollback()
        raise invalid_link()
    user = User(academy_id=inv.academy_id, email=inv.email, full_name=inv.full_name, role=inv.role,
                password_hash=hash_password(password), is_active=True, email_verified=False,
                linkedin_url=profile)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # the email became a user meanwhile (unique constraint): link is dead, no 500
        db.rollback()
        db.execute(update(Invitation).where(Invitation.id == inv.id).values(used_at=now))
        db.commit()
        raise invalid_link()
    if inv.class_id is not None or inv.child_user_id is not None:
        user.link_applied = _apply_links(db, inv, user)  # plain attribute for the router, not a column
    return user


def _apply_links(db: Session, inv: Invitation, user: User) -> bool:
    """S2-08: the account exists now, so put the student into the class (from today, or from the class start if it
    has not begun) or link the parent to the child. The checks of the invite day are made again, because a class can
    be deactivated or end, and a child deactivated, in the 7 days between. If one fails the account still exists and the
    answer says `link_applied: false`; the admin does the link by hand (enrollment page). Never raises."""
    try:
        if user.role == Role.STUDENT and inv.class_id is not None:
            cls = db.get(Class, inv.class_id)
            start = max(date.today(), cls.start_date) if cls is not None else None
            if (cls is None or cls.academy_id != inv.academy_id or not cls.is_active
                    or (cls.end_date is not None and cls.end_date < start)):
                return False
            db.add(Enrollment(class_id=cls.id, student_user_id=user.id, start_date=start))
            db.commit()
            return True
        if user.role == Role.PARENT and inv.child_user_id is not None:
            child = db.get(User, inv.child_user_id)
            if (child is None or child.academy_id != inv.academy_id or child.role != Role.STUDENT
                    or not child.is_active):
                return False
            db.add(ParentChild(parent_user_id=user.id, child_user_id=child.id))
            db.commit()
            return True
    except Exception:  # noqa: BLE001 - the account must survive whatever the link does
        db.rollback()
        log.exception("Could not apply the link of invitation %s", inv.id)
    return False
