"""Billing arithmetic (S2-14, contract 13.2, FR-4.3, 4.7). Owner: Abdul Rehman Javaid.

No database and no clock here: pass in the values, including "today". All money is `Decimal` with 2 decimals, half up.
In API replies send money as `str(money(value))`, e.g. "120.00".
"""
from collections.abc import Iterable
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

CENT = Decimal("0.01")

PAID, UNPAID, OVERDUE = "paid", "unpaid", "overdue"
INVOICE_STATUSES = (PAID, UNPAID, OVERDUE)


class InvoiceTotals(NamedTuple):
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal


def money(value: Decimal | int | str) -> Decimal:
    """2 decimals, half up (2.345 -> 2.35). A float is refused: 2.675 as a float is already 2.67499..."""
    if isinstance(value, float):
        raise TypeError("Money must be a Decimal, an int or a string, not a float.")
    amount = Decimal(value)
    if not amount.is_finite():
        raise ValueError("Money must be a number.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def invoice_totals(line_amounts: Iterable[Decimal | int | str], tax_rate: Decimal | int | str) -> InvoiceTotals:
    """FR-4.3: the tax is computed once, on the invoice total before tax, never per line.

    `tax_rate` is a percent from 0 to 100 (`academy.tax_rate`). Each line is rounded first, so the lines shown on the
    invoice add up to the subtotal. ValueError for no lines, a negative line or a rate outside the range.
    """
    lines = [money(a) for a in line_amounts]
    if not lines:
        raise ValueError("An invoice needs at least one line.")
    if any(a < 0 for a in lines):
        raise ValueError("A line amount cannot be negative.")
    if isinstance(tax_rate, float):
        raise TypeError("The tax rate must be a Decimal, an int or a string, not a float.")
    rate = Decimal(tax_rate)
    if not (rate.is_finite() and 0 <= rate <= 100):
        raise ValueError("The tax rate must be between 0 and 100.")
    subtotal = money(sum(lines, Decimal(0)))
    tax = money(subtotal * rate / 100)
    return InvoiceTotals(subtotal, tax, subtotal + tax)


def invoice_status(paid_at: datetime | None, due_date: date, today: date) -> str:
    """FR-4.7. Paid once `paid_at` is set, however late; otherwise overdue from the day AFTER the due date."""
    if paid_at is not None:
        return PAID
    return OVERDUE if today > due_date else UNPAID
