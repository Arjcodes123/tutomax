from datetime import date

from pydantic import BaseModel, ConfigDict, field_validator

from app.enrollment.schemas import _iso_date  # same date text rule and bounds


class TermIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "name": "Term 1 2027", "start_date": "2027-01-11", "end_date": "2027-04-02"}]})

    name: str
    start_date: date
    end_date: date

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Enter a name for the term.")
        if len(v) > 60:
            raise ValueError("Must be at most 60 characters.")
        return v

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _dates(cls, v):
        parsed = _iso_date(v)
        if parsed is None:
            raise ValueError("Enter a date.")
        return parsed
