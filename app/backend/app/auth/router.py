"""Login, logout, me (contract section 2)."""
import time

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import burn_password_check, session_token_for, verify_password
from app.deps import (clear_session_cookie, ensure_academy_open, get_current_user, get_db, idle_timeout_minutes,
                      set_session_cookie)
from app.models import Role, User
from app.models.base_mixins import utcnow

router = APIRouter(prefix="/auth", tags=["auth"])

REDIRECTS = {
    Role.ACADEMY_ADMIN: "/admin/dashboard",
    Role.TUTOR: "/teacher/dashboard",
    Role.PARENT: "/home",
    Role.STUDENT: "/home",
    Role.PLATFORM_ADMIN: "/platform",
}

# Wireframe screen 02 text.
INVALID_CREDENTIALS_MSG = "Incorrect email or password. Please try again."

MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60
_failures: dict[str, list[float]] = {}  # per email, in memory (one process; fine for Sprint 1)


def reset_rate_limits() -> None:
    _failures.clear()


MAX_TRACKED_EMAILS = 5000  # bound on memory: attackers can try unlimited unknown emails


def _purge_expired() -> None:
    cutoff = time.time() - LOCK_SECONDS
    for key in [k for k, v in _failures.items() if not v or v[-1] <= cutoff]:
        del _failures[key]


def _recent_failures(key: str) -> list[float]:
    cutoff = time.time() - LOCK_SECONDS
    kept = [t for t in _failures.get(key, []) if t > cutoff]
    if kept:
        _failures[key] = kept
    else:
        _failures.pop(key, None)  # do not keep empty lists around
    if len(_failures) > MAX_TRACKED_EMAILS:
        _purge_expired()
    return kept


PENDING_REDIRECT = "/pending"


def redirect_for(user: User) -> str:
    """Landing page after login or OTP verify."""
    return PENDING_REDIRECT if user.is_pending else REDIRECTS[user.role]


def user_payload(user: User) -> dict:
    """The user object of login, /me and OTP verify. For a pending user both academy keys are null
    (CR-01 rule 6); the keys stay so the shape does not change."""
    academy = None if user.is_pending else user.academy
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role.value,
            "status": user.status.value,
            "academy_id": academy.id if academy else None, "academy_name": academy.name if academy else None,
            "email_verified": user.email_verified}


class LoginIn(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not v or "@" not in v:
            raise ValueError("Enter a valid email address.")
        return v

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        if not v:
            raise ValueError("Enter your password.")
        return v


@router.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    failures = _recent_failures(body.email)
    if len(failures) >= MAX_FAILED_LOGINS:
        wait = max(1, int(failures[0] + LOCK_SECONDS - time.time()))
        raise ApiError(429, "rate_limited", "Too many attempts. Please try again later.",
                       headers={"Retry-After": str(wait)}, retry_after_seconds=wait)

    user = db.query(User).filter(User.email == body.email).first()
    if user is None or not user.password_hash:
        burn_password_check(body.password)
        ok = False
    else:
        ok = verify_password(body.password, user.password_hash)
    # A sign-up that has not passed the code step answers exactly like a wrong password (and counts towards the
    # lockout like one). Otherwise "sign up, then log in" tells whether the address already had an account
    # (CR-01 rule 9). The applicant continues on the code page, or signs up again.
    if ok and user.is_pending and not user.email_verified:
        ok = False
    if not ok:
        _failures.setdefault(body.email, []).append(time.time())
        raise ApiError(401, "invalid_credentials", INVALID_CREDENTIALS_MSG)

    if not user.is_active:
        raise ApiError(403, "account_disabled", "This account has been deactivated. Contact your academy.")
    ensure_academy_open(user)  # after the password check, so a guesser learns nothing
    if not user.email_verified:
        # Password is right but the OTP step is not done: no cookie (contract 2.1).
        raise ApiError(403, "email_not_verified", "Please verify your email to continue.", email=user.email)

    _failures.pop(body.email, None)
    user.last_login_at = utcnow()
    db.commit()
    set_session_cookie(response, session_token_for(user))
    return {"user": user_payload(user), "redirect_to": redirect_for(user)}


@router.post("/logout", status_code=204)
def logout():
    resp = Response(status_code=204)
    clear_session_cookie(resp)
    return resp


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {**user_payload(user), "idle_timeout_minutes": idle_timeout_minutes(db, user)}
