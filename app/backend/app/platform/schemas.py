from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _required_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("This field is required.")
    if len(v) > 200:
        raise ValueError("Must be at most 200 characters.")
    return v


def _email_address(v: str) -> str:
    v = v.strip().lower()
    local, _, domain = v.partition("@")
    if not local or not domain or "@" in domain or " " in v or len(v) > 254:
        raise ValueError("Enter a valid email address.")
    return v


class AdminInvite(BaseModel):
    """Send the first Academy Admin's invitation again (contract 9.4)."""
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "email": "head@crescent.test", "full_name": "Hina Shah"}]})

    email: str
    full_name: str

    _name = field_validator("full_name")(_required_name)
    _email = field_validator("email")(_email_address)


class AcademyOnboard(BaseModel):
    """Screen 56, plus the first admin's name (an invitation needs one)."""
    # Swagger pre-fills the request body with this: a valid one, so Execute does not answer 422 in a demo.
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "name": "Crescent Tutors", "currency": "PKR", "tax_rate": 16.5,
        "admin_email": "head@crescent.test", "admin_full_name": "Hina Shah"}]})

    name: str
    currency: str
    tax_rate: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    admin_email: str
    admin_full_name: str

    _required_text = field_validator("name", "admin_full_name")(_required_name)
    @field_validator("currency")
    @classmethod
    def _currency(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) != 3 or not (v.isascii() and v.isalpha()):
            raise ValueError("Use a 3-letter currency code, for example PKR.")
        return v

    _email = field_validator("admin_email")(_email_address)
