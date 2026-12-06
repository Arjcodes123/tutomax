from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.timezone import valid_timezone


class SettingsIn(BaseModel):
    """Academy settings (contract 24.1). Every field is optional; only the ones sent change."""
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"tax_rate": 16, "timezone": "Asia/Karachi"}]})

    name: str | None = None
    currency: str | None = None
    tax_rate: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    timezone: str | None = None
    idle_timeout_minutes: int | None = Field(default=None, ge=5, le=480)

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v or len(v) > 200:
            raise ValueError("Enter a name of at most 200 characters.")
        return v

    @field_validator("currency")
    @classmethod
    def _currency(cls, v):
        if v is None:
            return v
        v = v.strip().upper()
        if len(v) != 3 or not (v.isascii() and v.isalpha()):
            raise ValueError("Use a 3-letter currency code, for example PKR.")
        return v

    @field_validator("timezone")
    @classmethod
    def _timezone(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not valid_timezone(v):
            raise ValueError("Use a time zone name such as Asia/Karachi.")
        return v

    @model_validator(mode="after")
    def _something(self):
        if all(getattr(self, f) is None for f in ("name", "currency", "tax_rate", "timezone", "idle_timeout_minutes")):
            raise ValueError("Send at least one setting to change.")
        return self
