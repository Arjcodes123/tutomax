"""FastAPI dependencies shared by every router.

    from app.deps import get_db, get_current_user, require_roles
    @router.get("/x")
    def x(user: User = Depends(require_roles(Role.TUTOR))): ...

`user.academy_id` is the ONLY source of academy scoping (never a request parameter).
A pending tutor (CR-01) gets 403 `account_pending` from every `require_roles` route. A route that uses only
`get_current_user` is open to pending users, so it must not return academy data.
Records of another academy / another owner: raise ApiError(404, "not_found", ...) so we do not reveal they exist.
"""
from datetime import datetime, timezone

import jwt
from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.security import decode_session_token, pwd_stamp, session_token_for
from app.db.session import get_db  # re-exported
from app.models import Role, SessionSetting, User

__all__ = ["get_db", "get_current_user", "require_roles", "set_session_cookie", "clear_session_cookie",
           "idle_timeout_minutes", "ensure_academy_open", "SUSPENDED_MESSAGE"]

SUSPENDED_MESSAGE = "Your academy's access to Tutomax is suspended. Contact your academy."


def ensure_academy_open(user: User) -> None:
    """403 `academy_suspended` for an account of a suspended academy (FR-8.1, screen 58). Used at login, at OTP verify
    and on every authenticated request. A pending sign-up is not checked: it has no access anyway, and the answer
    would tell the applicant something about the academy before approval (CR-01 rule 6)."""
    if not user.is_pending and user.academy is not None and not user.academy.is_active:
        raise ApiError(403, "academy_suspended", SUSPENDED_MESSAGE)


def set_session_cookie(response: Response, token: str) -> None:
    s = get_settings()
    response.set_cookie(s.cookie_name, token, max_age=s.absolute_session_hours * 3600, httponly=True,
                        samesite="lax", secure=s.cookie_secure, path="/")


def clear_session_cookie(response: Response) -> None:
    s = get_settings()
    response.delete_cookie(s.cookie_name, path="/", httponly=True, samesite="lax", secure=s.cookie_secure)


def idle_timeout_minutes(db: Session, user: User) -> int:
    """Academy override, else platform default row (academy_id NULL), else config default (NFR-13).
    A pending user gets the platform value: nothing about the academy may show before approval (CR-01 rule 6)."""
    if user.academy_id is not None and not user.is_pending:
        row = db.query(SessionSetting).filter(SessionSetting.academy_id == user.academy_id).first()
        if row:
            return row.idle_timeout_minutes
    row = db.query(SessionSetting).filter(SessionSetting.academy_id.is_(None)).first()
    return row.idle_timeout_minutes if row else get_settings().idle_timeout_minutes


def get_current_user(request: Request, response: Response, db: Session = Depends(get_db)) -> User:
    s = get_settings()
    token = request.cookies.get(s.cookie_name)
    if not token:
        raise ApiError(401, "not_authenticated", "Please log in to continue.")
    try:
        claims = decode_session_token(token)
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "session_expired", "Your session has expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "not_authenticated", "Please log in to continue.")

    user = db.get(User, int(claims["sub"]))
    if user is None:
        raise ApiError(401, "not_authenticated", "Please log in to continue.")
    if not user.is_active:
        raise ApiError(403, "account_disabled", "This account has been deactivated.")

    # Session revocation (S1-16): a password change after this token was issued ends the session.
    if claims.get("pwd", 0) != pwd_stamp(user):
        raise ApiError(401, "session_revoked", "Your password was changed. Please log in again.")

    now = datetime.now(timezone.utc)
    if now.timestamp() - claims["last"] > idle_timeout_minutes(db, user) * 60:
        raise ApiError(401, "session_expired", "Your session has expired. Please log in again.")

    ensure_academy_open(user)  # suspension ends live sessions at their next request; the cookie is not renewed

    # Sliding window: every authenticated request renews the activity time. `iat` (login time) is kept so
    # the absolute cap still applies.
    issued = datetime.fromtimestamp(claims.get("iat", claims["last"]), timezone.utc)
    set_session_cookie(response, session_token_for(user, now=now, issued_at=issued))
    from app.audit.hooks import set_actor  # who is asking: the audit trail (S2-21) names them
    set_actor(db, user)
    return user


def require_roles(*roles: Role):
    allowed = set(roles)

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.is_pending:  # before the role check: a pending account has no access at all (FR-1.10)
            raise ApiError(403, "account_pending", "Your account is waiting for approval.")
        if user.role not in allowed:
            raise ApiError(403, "forbidden", "You do not have access to this page.")
        return user

    return checker
