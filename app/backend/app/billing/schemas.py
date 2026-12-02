"""Request bodies of the billing API (contract 13.4). Owner: Javeria."""
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, ConfigDict, StrictInt, field_validator

from app.billing.calc import money
from app.enrollment.schemas import MAX_ID
from app.models import BILLING_CYCLES

NAME_LENGTH = 120  # FeeStructure.name
# The column holds 12 digits and the invoice total can be twice the amount (tax up to 100 %).
MAX_AMOUNT = Decimal("999999999.99")
AMOUNT_MESSAGE = "Enter an amount above 0 with at most 2 decimals, for example 4500 or 4500.50."


class FeeIn(BaseModel):
    """Body of create and edit. Edit replaces every field. A missing field gets our message, not the framework's."""
    model_config = ConfigDict(validate_default=True, json_schema_extra={"examples": [{
        "name": "Monthly tuition", "class_id": None, "amount": "4500.00", "billing_cycle": "monthly"}]})

    name: str = ""
    class_id: StrictInt | None = None  # None or left out = academy-wide
    amount: Decimal = None
    billing_cycle: str = ""

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Enter a name for the fee.")
        if len(v) > NAME_LENGTH:
            raise ValueError(f"Must be at most {NAME_LENGTH} characters.")
        return v

    @field_validator("class_id")
    @classmethod
    def _class_id(cls, v: int | None) -> int | None:
        if v is not None and not 1 <= v <= MAX_ID:
            raise ValueError("Choose a class from the list.")
        return v

    @field_validator("amount", mode="before")
    @classmethod
    def _amount(cls, v) -> Decimal:
        """A string or a JSON number. More than 2 decimals is refused, never silently rounded."""
        if isinstance(v, bool) or not isinstance(v, (str, int, float)):
            raise ValueError(AMOUNT_MESSAGE)
        try:
            amount = Decimal(str(v).strip())  # str() of a float is its shortest form: 120.1 stays "120.1"
        except InvalidOperation:
            raise ValueError(AMOUNT_MESSAGE) from None
        # Range first: rounding something like 1e999999 would itself fail.
        if not (amount.is_finite() and 0 < amount <= MAX_AMOUNT):
            if amount.is_finite() and amount > MAX_AMOUNT:
                raise ValueError(f"The amount cannot be more than {MAX_AMOUNT}.")
            raise ValueError(AMOUNT_MESSAGE)
        if amount != money(amount):
            raise ValueError(AMOUNT_MESSAGE)
        return money(amount)

    @field_validator("billing_cycle")
    @classmethod
    def _cycle(cls, v: str) -> str:
        if v not in BILLING_CYCLES:
            raise ValueError("Choose monthly or quarterly.")
        return v
