"""Audit trail (S2-21, FR-8.3, FR-8.4, NFR-11): who changed a fee structure or an academy setting, and when.

Append-only. The application has no update or delete route for it; the ORM refuses an update or delete of a row, and the
database itself refuses them with triggers (SQLite here, PostgreSQL in migration 0009). The person is stored as a
snapshot (name, role) next to the id, with no foreign key, so a later change or removal of the account cannot alter or
erase the entry.
"""
from datetime import datetime

from sqlalchemy import DDL, JSON, DateTime, ForeignKey, Index, Integer, String, event
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base_mixins import utcnow

ENTITY_FEE = "fee_structure"
ENTITY_SETTING = "academy_setting"
ENTITY_TYPES = (ENTITY_FEE, ENTITY_SETTING)
ACTIONS = ("created", "updated", "deactivated", "suspended", "reactivated")

SQLITE_TRIGGERS = (
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_update BEFORE UPDATE ON audit_log "
    "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END",
    "CREATE TRIGGER IF NOT EXISTS audit_log_no_delete BEFORE DELETE ON audit_log "
    "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END",
)


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_academy_created", "academy_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    actor_user_id: Mapped[int | None] = mapped_column(Integer)  # no foreign key on purpose (see module text)
    actor_name: Mapped[str] = mapped_column(String(200))
    actor_role: Mapped[str] = mapped_column(String(20))
    entity_type: Mapped[str] = mapped_column(String(20), index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer)
    entity_label: Mapped[str] = mapped_column(String(200))  # fee name, or the academy name, as it was then
    action: Mapped[str] = mapped_column(String(20))
    summary: Mapped[str] = mapped_column(String(500))
    changes: Mapped[dict] = mapped_column(JSON)  # {"field": [old, new]}, values as text


for _statement in SQLITE_TRIGGERS:  # tables made by create_all (dev, tests); migrations run the same on SQLite
    event.listen(AuditLog.__table__, "after_create", DDL(_statement).execute_if(dialect="sqlite"))
