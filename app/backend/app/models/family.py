"""Parent-child links (S2-08, FR-1.3, FR-5.1). Written by Javeria with the invitation of a parent (contract 12.2);
Abdul Rehman Javaid owns the models package and may move or rename this."""
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base_mixins import TimestampMixin


class ParentChild(TimestampMixin, Base):
    """A parent account and one child (a student account) of the same academy. A parent may have several children
    and a child several parents. Never deleted by the app in Sprint 2."""
    __tablename__ = "parent_children"
    __table_args__ = (UniqueConstraint("parent_user_id", "child_user_id", name="uq_parent_child"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    child_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
