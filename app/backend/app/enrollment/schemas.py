from datetime import date

from pydantic import BaseModel, ConfigDict, StrictInt, field_validator

# Same bounds as the tutor API: date arithmetic must never overflow.
MIN_DATE, MAX_DATE = date(2000, 1, 1), date(2100, 12, 31)
MAX_ID = 2**31 - 1


def _iso_date(v):
    """Only "YYYY-MM-DD" text. Without this a number would be read as a Unix time."""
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


def _id(v: int) -> int:
    if not 1 <= v <= MAX_ID:
        raise ValueError("Choose an item from the list.")
    return v


class EnrollIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "class_id": 1, "student_user_id": 8, "start_date": "2026-11-30", "end_date": None}]})

    class_id: StrictInt
    student_user_id: StrictInt
    start_date: date
    end_date: date | None = None

    _ids = field_validator("class_id", "student_user_id")(_id)
    _dates = field_validator("start_date", "end_date", mode="before")(_iso_date)


class TransferIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "new_class_id": 2, "transfer_date": "2026-11-30"}]})

    new_class_id: StrictInt
    transfer_date: date

    _ids = field_validator("new_class_id")(_id)
    _dates = field_validator("transfer_date", mode="before")(_iso_date)
