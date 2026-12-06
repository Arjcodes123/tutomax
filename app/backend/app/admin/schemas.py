import re
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationInfo, field_validator

from app.enrollment.schemas import MAX_DATE, MAX_ID, MIN_DATE, _iso_date

# Lengths of the Class model (contract 12.3).
LENGTHS = {"name": 120, "subject": 120, "code": 30, "room": 60}
REQUIRED = {"name": "Enter a class name.", "subject": "Enter a subject.", "code": "Enter a class code."}


class TutorIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"tutor_user_id": 2}]})

    tutor_user_id: StrictInt

    @field_validator("tutor_user_id")
    @classmethod
    def _id(cls, v: int) -> int:
        if not 1 <= v <= MAX_ID:
            raise ValueError("Choose a tutor from the list.")
        return v


class ClassIn(TutorIn):
    """Body of create and edit. Edit replaces every field, so all are sent again."""
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "name": "Physics 201", "subject": "Physics", "code": "PHY-201", "room": "Room 4",
        "start_date": "2026-11-30", "end_date": "2027-03-26", "tutor_user_id": 2}]})

    name: str
    subject: str
    code: str
    room: str | None = None
    start_date: date
    end_date: date | None = None

    @field_validator("name", "subject", "code", "room")
    @classmethod
    def _text(cls, v: str | None, info: ValidationInfo) -> str | None:
        v = (v or "").strip()
        if not v:
            if info.field_name in REQUIRED:
                raise ValueError(REQUIRED[info.field_name])
            return None  # an empty room means no room
        limit = LENGTHS[info.field_name]
        if len(v) > limit:
            raise ValueError(f"Must be at most {limit} characters.")
        return v

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _iso_date(cls, v):
        """Only "YYYY-MM-DD" text (a number would be read as a Unix time), within the same bounds as enrollment."""
        if v is None:
            return None
        if isinstance(v, str) and len(v) == 10:
            try:
                parsed = date.fromisoformat(v)
            except ValueError:
                pass
            else:
                if MIN_DATE <= parsed <= MAX_DATE:
                    return parsed
        raise ValueError("Use a date like 2026-11-30, between 2000 and 2100.")


MAX_SUBJECTS, MAX_SLOTS = 20, 21


class SubjectsIn(BaseModel):
    """The whole list is sent each time; an empty list removes every subject."""
    model_config = ConfigDict(json_schema_extra={"examples": [{"subjects": ["Mathematics", "Physics"]}]})

    subjects: list[str]

    @field_validator("subjects")
    @classmethod
    def _names(cls, v: list[str]) -> list[str]:
        names: dict[str, str] = {}
        for raw in v:
            name = raw.strip()
            if not name:
                raise ValueError("A subject cannot be empty.")
            if len(name) > LENGTHS["subject"]:
                raise ValueError(f"A subject can be at most {LENGTHS['subject']} characters.")
            names.setdefault(name.casefold(), name)  # "maths" and "Maths" are one subject; the first spelling stays
        if len(names) > MAX_SUBJECTS:
            raise ValueError(f"At most {MAX_SUBJECTS} subjects.")
        return list(names.values())


class SlotIn(BaseModel):
    weekday: StrictInt  # Monday = 0
    start: str
    end: str

    @field_validator("weekday")
    @classmethod
    def _day(cls, v: int) -> int:
        if not 0 <= v <= 6:
            raise ValueError("Choose a day from the list.")
        return v

    @field_validator("start", "end")
    @classmethod
    def _clock(cls, v: str) -> str:
        if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", v):
            raise ValueError("Use a time like 16:30.")
        return v

    @field_validator("end")
    @classmethod
    def _after_start(cls, v: str, info: ValidationInfo) -> str:
        start = info.data.get("start")
        if start is not None and v <= start:
            raise ValueError("The end time must be after the start time.")
        return v


class ScheduleIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "slots": [{"weekday": 0, "start": "16:00", "end": "17:00"}, {"weekday": 2, "start": "16:00", "end": "17:00"}]}]})

    slots: list[SlotIn] = Field(max_length=MAX_SLOTS)


class LeaveIn(BaseModel):
    """POST /api/admin/students/{id}/leave (contract 12.5): the last day of the student in this academy."""
    model_config = ConfigDict(json_schema_extra={"examples": [{"leave_date": "2026-12-20"}]})

    leave_date: date

    _dates = field_validator("leave_date", mode="before")(_iso_date)
