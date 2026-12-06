"""Platform Admin: users of every academy and the system health (S2-22, FR-8.1, FR-8.2; contract 25)."""
import os
from datetime import timedelta

from sqlalchemy import String, cast, func, or_, select, text
from sqlalchemy.orm import Session

from app.auth.lockout import LOCK_SECONDS, MAX_FAILED_LOGINS
from app.core.config import DEV_SECRET_KEY, get_settings
from app.invites.security import iso
from app.models import (Academy, Invoice, LoginFailure, Notification, Payment, Role, User, UserStatus)
from app.models.base_mixins import utcnow

PAGE_MAX = 200


def _like(value: str) -> str:
    return "%" + value.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def user_payload(user: User, academy_name: str | None) -> dict:
    """No password hash, no token, no one-time code: only what a person sees in a list."""
    return {"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role.value,
            "status": user.status.value, "is_active": user.is_active, "email_verified": user.email_verified,
            "academy_id": user.academy_id, "academy_name": academy_name,
            "last_login_at": iso(user.last_login_at) if user.last_login_at else None,
            "created_at": iso(user.created_at)}


def list_users(db: Session, q: str | None, role: str | None, academy_id: int | None, status: str | None,
               limit: int, offset: int) -> dict:
    where = []
    if q and q.strip():
        pattern = _like(q.strip())
        where.append(or_(func.lower(User.full_name).like(pattern, escape="\\"),
                         func.lower(User.email).like(pattern, escape="\\")))
    if role:
        where.append(User.role == Role(role))
    if academy_id is not None:
        where.append(User.academy_id == academy_id)
    if status == "active":
        where.append(User.is_active.is_(True))
        where.append(User.status == UserStatus.ACTIVE)
    elif status == "deactivated":
        where.append(User.is_active.is_(False))
    elif status == "pending":
        where.append(User.status == UserStatus.PENDING)
    total = db.scalar(select(func.count()).select_from(User).where(*where)) or 0
    rows = db.execute(select(User, Academy.name).outerjoin(Academy, Academy.id == User.academy_id).where(*where)
                      .order_by(User.id).limit(min(limit, PAGE_MAX)).offset(offset)).all()
    return {"total": total, "limit": min(limit, PAGE_MAX), "offset": offset,
            "users": [user_payload(u, name) for u, name in rows]}


def _head_revision() -> str | None:
    from alembic.script import ScriptDirectory
    from app.db.devdb import alembic_config
    try:
        return ScriptDirectory.from_config(alembic_config("sqlite://")).get_current_head()
    except Exception:
        return None


def _db_revision(db: Session) -> str | None:
    try:
        return db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception:
        db.rollback()
        return None


def health(db: Session) -> dict:
    """What an operator needs on one screen. Counts and yes/no flags only: no key, address or password is ever shown."""
    settings = get_settings()
    checks = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    try:
        db.execute(text("SELECT 1"))
        add("database", True, f"{db.get_bind().dialect.name} reachable")
    except Exception:
        db.rollback()
        add("database", False, "the database did not answer")
    head, current = _head_revision(), _db_revision(db)
    if current is None:
        add("migrations", True, "no version table (a development database made by the app)") if \
            db.get_bind().dialect.name == "sqlite" else add("migrations", False, "no version table: run alembic upgrade head")
    else:
        add("migrations", current == head, f"database at {current}, code expects {head}")
    add("secret_key", settings.secret_key != DEV_SECRET_KEY, "set" if settings.secret_key != DEV_SECRET_KEY
        else "still the public development key")
    add("demo_mode", not settings.demo_mode, "off" if not settings.demo_mode else "ON: requests may choose today")
    add("secure_cookie", settings.cookie_secure, "on" if settings.cookie_secure else "off (needed for HTTPS)")
    email = (os.getenv("EMAIL_BACKEND") or "console").strip().lower()
    add("email", email != "console", email if email != "console" else "console: emails are written to files, none sent")
    gateway = (os.getenv("TUTOMAX_PAYMENT_GATEWAY") or "fake").strip().lower()
    add("payments", gateway != "fake", gateway if gateway != "fake" else "fake gateway: payments are not real")

    now = utcnow()
    day_ago = now - timedelta(hours=24)
    counts = {
        "academies_active": db.scalar(select(func.count()).select_from(Academy).where(Academy.is_active.is_(True))),
        "academies_suspended": db.scalar(select(func.count()).select_from(Academy).where(Academy.is_active.is_(False))),
        "users": db.scalar(select(func.count()).select_from(User)),
        "users_pending": db.scalar(select(func.count()).select_from(User).where(User.status == UserStatus.PENDING)),
        "users_deactivated": db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(False))),
        "logins_last_24h": db.scalar(select(func.count()).select_from(User).where(User.last_login_at > day_ago)),
        "locked_addresses": len(db.scalars(select(LoginFailure.email).where(
            LoginFailure.created_at > now - timedelta(seconds=LOCK_SECONDS)).group_by(LoginFailure.email)
            .having(func.count() >= MAX_FAILED_LOGINS)).all()),
        "notifications_failed": db.scalar(select(func.count()).select_from(Notification)
                                          .where(Notification.status == "failed")),
        "notifications_pending": db.scalar(select(func.count()).select_from(Notification)
                                           .where(Notification.status == "pending")),
        "invoices_unpaid": db.scalar(select(func.count()).select_from(Invoice).where(Invoice.paid_at.is_(None))),
        "payments_failed_24h": db.scalar(select(func.count()).select_from(Payment).where(
            Payment.status == "failed", Payment.created_at > day_ago)),
    }
    counts = {k: int(v or 0) for k, v in counts.items()}
    by_role = {r.value: 0 for r in Role}
    for role, n in db.execute(select(User.role, func.count()).group_by(User.role)).all():
        by_role[role.value] = int(n)
    problems = [c for c in checks if not c["ok"]]
    return {"status": "ok" if not problems else "attention", "checked_at": iso(now), "version": "0.1.0",
            "checks": checks, "counts": counts, "users_by_role": by_role}
