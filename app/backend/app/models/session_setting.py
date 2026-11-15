from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SessionSetting(Base):
    """Configurable inactivity timeout (NFR-13). academy_id NULL = platform-wide default."""
    __tablename__ = "session_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int | None] = mapped_column(ForeignKey("academies.id"), unique=True)
    idle_timeout_minutes: Mapped[int] = mapped_column(Integer, default=30)
