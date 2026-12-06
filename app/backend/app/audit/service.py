"""Academy settings and the audit search (contract 24)."""
from datetime import date, timedelta

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.schemas import SettingsIn
from app.core.errors import ApiError
from app.core.timezone import local_day_start_utc, zone_for
from app.deps import idle_timeout_minutes
from app.invites.security import iso
from app.models import Academy, AuditLog, SessionSetting, User

PAGE_MAX = 200


def _academy(db: Session, admin: User) -> Academy:
    return db.get(Academy, admin.academy_id)


def settings_payload(db: Session, admin: User) -> dict:
    academy = _academy(db, admin)
    return {"name": academy.name, "currency": academy.currency, "tax_rate": float(academy.tax_rate),
            "timezone": academy.timezone, "idle_timeout_minutes": idle_timeout_minutes(db, admin),
            "academy_code": academy.join_code}


def update_settings(db: Session, admin: User, data: SettingsIn) -> dict:
    academy = _academy(db, admin)
    if data.name is not None and data.name.lower() != academy.name.lower():
        taken = db.scalar(select(Academy.id).where(func.lower(Academy.name) == data.name.lower(),
                                                   Academy.id != academy.id).limit(1))
        if taken is not None:
            raise ApiError(409, "academy_exists", "An academy with this name already exists.",
                           fields={"name": "An academy with this name already exists."})
    for field in ("name", "currency", "tax_rate", "timezone"):
        value = getattr(data, field)
        if value is not None:
            setattr(academy, field, value)
    if data.idle_timeout_minutes is not None:
        row = db.scalar(select(SessionSetting).where(SessionSetting.academy_id == academy.id))
        if row is None:
            db.add(SessionSetting(academy_id=academy.id, idle_timeout_minutes=data.idle_timeout_minutes))
        else:
            row.idle_timeout_minutes = data.idle_timeout_minutes
    try:
        db.commit()
    except IntegrityError:  # the same name sent at the same moment by someone else
        db.rollback()
        raise ApiError(409, "academy_exists", "An academy with this name already exists.",
                       fields={"name": "An academy with this name already exists."})
    return settings_payload(db, admin)


def _like(text: str) -> str:
    return "%" + text.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def entry_payload(row: AuditLog) -> dict:
    return {"id": row.id, "created_at": iso(row.created_at),
            "actor": {"id": row.actor_user_id, "name": row.actor_name, "role": row.actor_role},
            "entity_type": row.entity_type, "entity_id": row.entity_id, "entity_label": row.entity_label,
            "action": row.action, "summary": row.summary,
            "changes": [{"field": k, "old": v[0], "new": v[1]} for k, v in (row.changes or {}).items()]}


def search(db: Session, admin: User, q: str | None, entity_type: str | None, action: str | None,
           start: date | None, end: date | None, limit: int, offset: int) -> dict:
    """Newest first, own academy only. `q` matches the summary, the name of the fee or setting, who did it, and the
    field names. Dates are calendar days at the academy (its time zone), both ends included."""
    academy = _academy(db, admin)
    where = [AuditLog.academy_id == admin.academy_id]
    if q and q.strip():
        pattern = _like(q.strip())
        where.append(or_(func.lower(AuditLog.summary).like(pattern, escape="\\"),
                         func.lower(AuditLog.entity_label).like(pattern, escape="\\"),
                         func.lower(AuditLog.actor_name).like(pattern, escape="\\"),
                         func.lower(cast(AuditLog.changes, String)).like(pattern, escape="\\")))
    if entity_type:
        where.append(AuditLog.entity_type == entity_type)
    if action:
        where.append(AuditLog.action == action)
    if start:
        where.append(AuditLog.created_at >= local_day_start_utc(start, academy.timezone))
    if end:
        where.append(AuditLog.created_at < local_day_start_utc(end + timedelta(days=1), academy.timezone))
    total = db.scalar(select(func.count()).select_from(AuditLog).where(*where)) or 0
    rows = db.scalars(select(AuditLog).where(*where).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                      .limit(min(limit, PAGE_MAX)).offset(offset)).all()
    return {"total": total, "limit": min(limit, PAGE_MAX), "offset": offset,
            "entries": [entry_payload(r) for r in rows], "timezone": zone_for(academy.timezone).key}
