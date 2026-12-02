"""Class, Session, Enrollment (S1-12), tutor subjects (S2-09). Owner: Qurat ul Ain.

Academy scope comes through Class.academy_id (SRS 4.1); Session and Enrollment carry no academy column.
Ids are integers like Abdul Rehman Javaid's models. Only portable SQLAlchemy types, so it moves to PostgreSQL later.
"""
import json
from datetime import date, datetime, time

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, String, Text, Time,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base_mixins import TimestampMixin

SESSION_SCHEDULED = "scheduled"
SESSION_CANCELLED = "cancelled"


class Class(TimestampMixin, Base):
    """A course run by one tutor in one academy (FR-2.1, 2.3, 2.6)."""
    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint("academy_id", "code", name="uq_class_academy_code"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_class_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    tutor_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))  # display name, e.g. Math 101
    subject: Mapped[str] = mapped_column(String(120))  # e.g. Mathematics
    code: Mapped[str] = mapped_column(String(30))  # e.g. MATH-101
    # Weekly pattern as JSON text: [{"weekday": 0, "start": "09:00", "end": "10:00"}], Monday = 0
    schedule: Mapped[str] = mapped_column(Text, default="[]")
    room: Mapped[str | None] = mapped_column(String(60))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    sessions: Mapped[list["ClassSession"]] = relationship(
        back_populates="class_", cascade="all, delete-orphan")
    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="class_", cascade="all, delete-orphan")

    @property
    def schedule_slots(self) -> list[dict]:
        return json.loads(self.schedule or "[]")

    @staticmethod
    def dump_schedule(slots: list[dict]) -> str:
        return json.dumps(slots)


class ClassSession(TimestampMixin, Base):
    """One concrete occurrence of a class. Python name ClassSession so it never clashes with
    SQLAlchemy's Session or Abdul Rehman Javaid's SessionSetting; the table is called `sessions`."""
    __tablename__ = "sessions"
    __table_args__ = (
        UniqueConstraint("class_id", "session_date", "start_time", name="uq_session_slot"),
        CheckConstraint("end_time > start_time", name="ck_session_times"),
        CheckConstraint("status IN ('scheduled', 'cancelled')", name="ck_session_status"),
        Index("ix_sessions_session_date", "session_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"), index=True)
    session_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    status: Mapped[str] = mapped_column(String(20), default=SESSION_SCHEDULED)

    class_: Mapped[Class] = relationship(back_populates="sessions")


class Enrollment(TimestampMixin, Base):
    """Student in a class for a date range (FR-2.4, 2.5, 2.8). Active/ended is derived from the dates."""
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("class_id", "student_user_id", "start_date", name="uq_enrollment"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_enrollment_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"), index=True)
    student_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    # FR-2.8: set on the enrollment a transfer creates. Unique, so one enrollment can be transferred only once.
    transferred_from_id: Mapped[int | None] = mapped_column(ForeignKey("enrollments.id"), unique=True)

    class_: Mapped[Class] = relationship(back_populates="enrollments")

    def is_active_on(self, day: date) -> bool:
        return self.start_date <= day and (self.end_date is None or day <= self.end_date)


class TutorSubject(TimestampMixin, Base):
    """A subject a tutor teaches (FR-2.2). The academy is the tutor's own (`users.academy_id`)."""
    __tablename__ = "tutor_subjects"
    __table_args__ = (UniqueConstraint("tutor_user_id", "name", name="uq_tutor_subject"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tutor_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))  # same length as Class.subject


ATTENDANCE_STATUSES = ("present", "absent")


class Attendance(TimestampMixin, Base):
    """Current mark of one student for one session (FR-3.1). One row per (session, student); changing a
    mark updates this row AND appends to AttendanceHistory, so nothing is ever lost (FR-3.4)."""
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("session_id", "student_user_id", name="uq_attendance_slot"),
        CheckConstraint("status IN ('present', 'absent')", name="ck_attendance_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), index=True)
    student_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))  # history stays with the enrollment (FR-2.8)
    status: Mapped[str] = mapped_column(String(10))
    marked_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class AttendanceHistory(Base):
    """Append-only log: one row each time a mark is first set or changed."""
    __tablename__ = "attendance_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"), index=True)
    student_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(10))
    previous_status: Mapped[str | None] = mapped_column(String(10))  # None = first mark
    changed_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
