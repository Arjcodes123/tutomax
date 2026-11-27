from datetime import date

from pydantic import BaseModel, ConfigDict, StrictInt, ValidationInfo, field_validator

from app.enrollment.schemas import MAX_DATE, MAX_ID, MIN_DATE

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
