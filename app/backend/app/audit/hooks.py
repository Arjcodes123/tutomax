"""Writes the audit trail (S2-21) from the session itself, so no route has to remember to do it.

A listener on every Session looks at what a flush is about to save. A new or changed FeeStructure, a changed Academy
setting or a changed per-academy session timeout becomes one `audit_log` row in the SAME transaction: if the change is
rolled back the entry goes with it, and a change cannot be committed without its entry.

"Who" comes from `session.info["audit_actor"]`, set by `get_current_user` for the signed-in request. A change made
with no signed-in person (the seed, the setup command, a script) is not recorded.
"""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from app.models import Academy, AuditLog, FeeStructure, SessionSetting
from app.models.audit import ENTITY_FEE, ENTITY_SETTING

ACTOR_KEY = "audit_actor"
PENDING_KEY = "_audit_pending"

FEE_FIELDS = {"name": "name", "amount": "amount", "billing_cycle": "billing cycle", "class_id": "class",
              "is_active": "active"}
ACADEMY_FIELDS = {"name": "academy name", "currency": "currency", "tax_rate": "tax rate", "timezone": "time zone",
                  "is_active": "active", "join_code": "academy code"}
SECRET_FIELDS = {"join_code"}  # recorded as "changed", the code itself is never written to the trail


def _text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def _diff(obj, fields: dict[str, str], created: bool) -> dict[str, list]:
    state, out = inspect(obj), {}
    for attr in fields:
        hist = state.attrs[attr].history
        if created:
            new = hist.added[0] if hist.added else getattr(obj, attr)
            if new is not None:
                out[attr] = [None, _text(new)]
        elif hist.has_changes() and hist.added:
            old = hist.deleted[0] if hist.deleted else None
            if _text(old) != _text(hist.added[0]):
                out[attr] = [_text(old), _text(hist.added[0])]
    for attr in SECRET_FIELDS & out.keys():
        out[attr] = ["(hidden)", "(hidden)"]
    return out


def _describe(label: str, changes: dict, names: dict[str, str], created: bool) -> str:
    if created:
        parts = [f"{names[k]} {v[1]}" for k, v in changes.items() if k in ("name", "amount", "billing_cycle")]
        return f'Fee "{label}" created: ' + ", ".join(parts)
    parts = [f"{names[k]} {v[0]} to {v[1]}" if k not in SECRET_FIELDS else f"{names[k]} changed"
             for k, v in changes.items()]
    return f'{label}: ' + "; ".join(parts)


def _action(entity: str, changes: dict, created: bool) -> str:
    if created:
        return "created"
    if "is_active" in changes and len(changes) == 1:
        turned_on = changes["is_active"][1] == "yes"
        if entity == ENTITY_FEE:
            return "reactivated" if turned_on else "deactivated"
        return "reactivated" if turned_on else "suspended"
    return "updated"


def _collect(session: Session, actor: dict) -> list[dict]:
    pending = []
    for obj in list(session.new) + list(session.dirty):
        created = obj in session.new
        if isinstance(obj, FeeStructure):
            entity, fields, label, academy_id = ENTITY_FEE, FEE_FIELDS, obj.name, obj.academy_id
        elif isinstance(obj, Academy) and not created:
            entity, fields, label, academy_id = ENTITY_SETTING, ACADEMY_FIELDS, obj.name, obj.id
        elif isinstance(obj, SessionSetting) and obj.academy_id is not None:
            entity, fields, label, academy_id = ENTITY_SETTING, {"idle_timeout_minutes": "session timeout (minutes)"}, \
                "Session timeout", obj.academy_id
        else:
            continue
        changes = _diff(obj, fields, created)
        if not changes:
            continue
        names = fields
        if isinstance(obj, FeeStructure) and not created and "name" in changes:
            label = changes["name"][1]
        pending.append({"obj": obj, "academy_id": academy_id, "entity_type": entity, "entity_label": label[:200],
                        "action": _action(entity, changes, created), "changes": changes,
                        "summary": _describe(label, changes, names, created)[:500], "actor": actor})
    return pending


def _before_flush(session: Session, _ctx, _instances) -> None:
    actor = session.info.get(ACTOR_KEY)
    if not actor:
        return
    found = _collect(session, actor)
    if found:
        session.info.setdefault(PENDING_KEY, []).extend(found)


def _after_flush(session: Session, _ctx) -> None:
    pending = session.info.pop(PENDING_KEY, None)
    if not pending:
        return
    connection = session.connection()
    for entry in pending:
        obj = entry["obj"]
        connection.execute(AuditLog.__table__.insert().values(
            academy_id=entry["academy_id"], actor_user_id=entry["actor"]["id"],
            actor_name=entry["actor"]["name"][:200], actor_role=entry["actor"]["role"],
            entity_type=entry["entity_type"], entity_id=getattr(obj, "id", None), entity_label=entry["entity_label"],
            action=entry["action"], summary=entry["summary"], changes=entry["changes"], created_at=_now()))


def _now():
    from app.models.base_mixins import utcnow
    return utcnow()


def _forget(session: Session, _previous) -> None:
    session.info.pop(PENDING_KEY, None)  # a failed flush or a rollback leaves nothing to write


def _refuse_change(_mapper, _connection, _target):
    raise RuntimeError("The audit trail is append-only: entries cannot be changed or deleted.")


def install() -> None:
    """Idempotent: importing the package twice must not write every entry twice."""
    if not event.contains(Session, "before_flush", _before_flush):
        event.listen(Session, "before_flush", _before_flush)
        event.listen(Session, "after_flush", _after_flush)
        event.listen(Session, "after_soft_rollback", _forget)
        event.listen(AuditLog, "before_update", _refuse_change)
        event.listen(AuditLog, "before_delete", _refuse_change)


def set_actor(session: Session, user) -> None:
    session.info[ACTOR_KEY] = {"id": user.id, "name": user.full_name, "role": user.role.value}
