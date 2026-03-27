"""Tests for pure calculation functions.

Covers: line amounts, expenses, subtotals, VAT, totals, and FX conversion.
"""

from __future__ import annotations

import pytest

from invoice_maker.calculator import (
    calculate_expenses_total,
    calculate_line_amount,
    calculate_subtotal,
    calculate_total,
    calculate_vat,
    convert_currency,
)
from invoice_maker.models import Expense

# ---------------------------------------------------------------------------
# calculate_line_amount
# ---------------------------------------------------------------------------


class TestCalculateLineAmount:
    def test_simple(self) -> None:
        result = calculate_line_amount(quantity=20, rate=240, discount=0)
        assert result == pytest.approx(4800.0)

    def test_with_50_percent_discount(self) -> None:
        result = calculate_line_amount(quantity=10, rate=100, discount=50)
        assert result == pytest.approx(500.0)

    def test_fractional_quantity(self) -> None:
        result = calculate_line_amount(quantity=2.5, rate=200, discount=0)
        assert result == pytest.approx(500.0)

    def test_zero_quantity(self) -> None:
        result = calculate_line_amount(quantity=0, rate=240, discount=0)
        assert result == pytest.approx(0.0)

    def test_full_discount(self) -> None:
        result = calculate_line_amount(quantity=20, rate=240, discount=100)
        assert result == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# calculate_expenses_total
# ---------------------------------------------------------------------------


class TestCalculateExpensesTotal:
    def test_no_expenses(self) -> None:
        result = calculate_expenses_total(())
        assert result == pytest.approx(0.0)

    def test_single_expense(self) -> None:
        expenses = (Expense(description="Software license", amount=99.99),)
        result = calculate_expenses_total(expenses)
        assert result == pytest.approx(99.99)

    def test_multiple_expenses(self) -> None:
        expenses = (
            Expense(description="Travel", amount=150.0),
            Expense(description="Hardware", amount=349.50),
            Expense(description="Hosting", amount=20.00),
        )
        result = calculate_expenses_total(expenses)
        assert result == pytest.approx(519.50)


# ---------------------------------------------------------------------------
# calculate_subtotal
# ---------------------------------------------------------------------------


class TestCalculateSubtotal:
    def test_line_amount_only(self) -> None:
        result = calculate_subtotal(line_amount=4800.0, expenses_total=0.0)
        assert result == pytest.approx(4800.0)

    def test_with_expenses(self) -> None:
        result = calculate_subtotal(line_amount=4800.0, expenses_total=200.0)
        assert result == pytest.approx(5000.0)


# ---------------------------------------------------------------------------
# calculate_vat
# ---------------------------------------------------------------------------


class TestCalculateVat:
    def test_no_vat_none(self) -> None:
        result = calculate_vat(subtotal=1000.0, vat_rate=None)
        assert result == pytest.approx(0.0)

    def test_zero_vat(self) -> None:
        result = calculate_vat(subtotal=1000.0, vat_rate=0.0)
        assert result == pytest.approx(0.0)

    def test_20_percent(self) -> None:
        result = calculate_vat(subtotal=1000.0, vat_rate=20.0)
        assert result == pytest.approx(200.0)

    def test_5_percent(self) -> None:
        result = calculate_vat(subtotal=1000.0, vat_rate=5.0)
        assert result == pytest.approx(50.0)


# ---------------------------------------------------------------------------
# calculate_total
# ---------------------------------------------------------------------------


class TestCalculateTotal:
    def test_without_vat(self) -> None:
        result = calculate_total(subtotal=4800.0, vat_amount=0.0)
        assert result == pytest.approx(4800.0)

    def test_with_vat(self) -> None:
        result = calculate_total(subtotal=4800.0, vat_amount=960.0)
        assert result == pytest.approx(5760.0)


# ---------------------------------------------------------------------------
# convert_currency
# ---------------------------------------------------------------------------


class TestConvertCurrency:
    def test_with_rate(self) -> None:
        result = convert_currency(total=1000.0, fx_rate=0.79)
        assert result == pytest.approx(790.0)

    def test_without_rate(self) -> None:
        result = convert_currency(total=1000.0, fx_rate=None)
        assert result is None

    def test_one_to_one_rate(self) -> None:
        result = convert_currency(total=1000.0, fx_rate=1.0)
        assert result == pytest.approx(1000.0)
