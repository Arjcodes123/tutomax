"""S2-14: money rounding, tax on the invoice total (FR-4.3) and paid / unpaid / overdue (FR-4.7)."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.billing.calc import invoice_status, invoice_totals, money

D = Decimal


@pytest.mark.parametrize("given,expected", [("2.345", "2.35"), ("2.344", "2.34"), ("2.675", "2.68"), (120, "120.00"),
                                            (D("0.005"), "0.01"), ("0", "0.00")])
def test_money_is_two_decimals_half_up(given, expected):
    assert str(money(given)) == expected


@pytest.mark.parametrize("bad,error", [(2.5, TypeError), ("NaN", ValueError), ("Infinity", ValueError)])
def test_money_refuses_floats_and_non_numbers(bad, error):
    with pytest.raises(error):
        money(bad)


def test_tax_is_applied_to_the_total_not_to_each_line():
    # 10 % of each 0.05 line rounds to 0.01, three times 0.03; 10 % of the 0.15 total is 0.015, so 0.02.
    totals = invoice_totals(["0.05", "0.05", "0.05"], "10")
    assert totals == (D("0.15"), D("0.02"), D("0.17"))
    assert totals.total == totals.subtotal + totals.tax_amount


@pytest.mark.parametrize("lines,rate,expected", [
    ([D("120.00")], D("16.50"), ("120.00", "19.80", "139.80")),
    (["120"], 0, ("120.00", "0.00", "120.00")),
    (["99.99"], 100, ("99.99", "99.99", "199.98")),
    (["1.005", "1.005"], "0", ("2.02", "0.00", "2.02")),  # the shown lines (1.01 each) add up
])
def test_totals(lines, rate, expected):
    assert [str(v) for v in invoice_totals(lines, rate)] == list(expected)


@pytest.mark.parametrize("lines,rate,error", [([], 0, ValueError), (["-1"], 0, ValueError), (["1"], "-0.01", ValueError),
                                              (["1"], "100.01", ValueError), (["1"], "NaN", ValueError),
                                              (["1"], 16.5, TypeError)])
def test_bad_input_is_refused(lines, rate, error):
    with pytest.raises(error):
        invoice_totals(lines, rate)


def test_status():
    due = date(2026, 12, 14)
    paid = datetime(2027, 1, 5, tzinfo=timezone.utc)
    assert invoice_status(None, due, due - timedelta(days=1)) == "unpaid"
    assert invoice_status(None, due, due) == "unpaid"
    assert invoice_status(None, due, due + timedelta(days=1)) == "overdue"
    assert invoice_status(paid, due, date(2027, 2, 1)) == "paid"
