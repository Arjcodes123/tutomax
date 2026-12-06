"""The Academy Admin's side of tutor sign-up (contract 11, CR-01 rules 11 and 12).

Who is a join request is defined once, in `pending_join_requests_query` (admin dashboard): the list, the dashboard
count and the approve and reject claims all use that condition, so they cannot drift apart.

Approve and reject claim the row with one conditional UPDATE or DELETE and check the row count, so of two clicks, or
of approve against reject, only one wins. The loser, like another academy's id, gets 404.
"""
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.admin.dashboard import pending_join_requests_query
from app.core.errors import ApiError
from app.email.service import EmailService
from app.email.templates import join_approved_email, join_rejected_email
from app.invites.security import iso
from app.invites.service import frontend_url
from app.models import Academy, OtpCode, PasswordResetToken, User, UserStatus
from app.models.academy import unused_join_code


def _not_found() -> ApiError:
    return ApiError(404, "not_found", "We could not find that request. It may already have been decided.")


def _claim(admin: User, request_id: int):
    """WHERE clause: this id, still a join request of the admin's own academy."""
    return pending_join_requests_query(admin.academy_id).where(User.id == request_id).whereclause


def list_requests(db: Session, admin: User) -> list[dict]:
    """Oldest first."""
    query = pending_join_requests_query(admin.academy_id).order_by(User.created_at, User.id)
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "linkedin_url": u.linkedin_url,
             "requested_at": iso(u.created_at)} for u in db.scalars(query)]


def approve(db: Session, admin: User, request_id: int, mailer: EmailService) -> dict:
    academy_name = admin.academy.name
    claimed = db.execute(update(User).where(_claim(admin, request_id)).values(status=UserStatus.ACTIVE))
    if claimed.rowcount != 1:
        db.rollback()
        raise _not_found()
    email, full_name = db.execute(select(User.email, User.full_name).where(User.id == request_id)).one()
    db.commit()
    # After the commit: a failed email does not undo the decision, the admin is told instead.
    sent = mailer.send_safe(join_approved_email(email, full_name, academy_name, f"{frontend_url()}/login"))
    return {"id": request_id, "status": UserStatus.ACTIVE.value, "email_sent": sent}


def reject(db: Session, admin: User, request_id: int, mailer: EmailService) -> None:
    """Delete the account (CR-01 rule 12): codes and reset links first (foreign keys), then the user, one transaction."""
    claim = _claim(admin, request_id)
    # FOR UPDATE keeps a server database from adding a reset link between the deletes. SQLite ignores it and lets one
    # writer in at a time.
    email = db.scalar(select(User.email).where(claim).with_for_update())
    if email is None:
        db.rollback()
        raise _not_found()
    db.execute(delete(OtpCode).where(OtpCode.user_id == request_id))
    db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == request_id))
    # The claim: if someone decided the request since the read above, nothing matches and the deletes are undone.
    claimed = db.execute(delete(User).where(claim))
    if claimed.rowcount != 1:
        db.rollback()
        raise _not_found()
    db.commit()
    mailer.send_safe(join_rejected_email(email, admin.academy_id))


def join_code(db: Session, admin: User) -> str:
    return db.scalar(select(Academy.join_code).where(Academy.id == admin.academy_id))


def regenerate_code(db: Session, admin: User) -> str:
    """The old code stops working at once (it is simply gone). Requests already made stay."""
    academy = db.get(Academy, admin.academy_id)
    academy.join_code = new = unused_join_code(db)  # no academy holds it, so it differs from the old one
    db.commit()
    return new
