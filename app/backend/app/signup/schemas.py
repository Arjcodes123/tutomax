from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TutorSignup(BaseModel):
    """Contract 10.1. Every field defaults to empty so that a missing one gets our field message, not the framework's
    "Field required". All checks are in the service, to report every wrong field at once.
    Extra keys (`role`, `academy_id`, `status`, ...) are dropped by pydantic: the applicant cannot choose them."""
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "full_name": "Ali Raza", "email": "ali.raza@example.test", "password": "Choose-a-password-1",
        "confirm_password": "Choose-a-password-1", "linkedin_url": "linkedin.com/in/example-ali-raza",
        "academy_code": "ABCD2345"}]})

    full_name: str = ""
    email: str = ""
    password: str = ""
    confirm_password: str = ""
    linkedin_url: str = ""
    academy_code: str = ""
