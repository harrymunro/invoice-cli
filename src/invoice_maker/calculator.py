"""Pure calculation functions for invoice totals.

All functions are pure — no side effects, no I/O.
"""

from __future__ import annotations

from invoice_maker.models import Expense

CURRENCIES: dict[str, str] = {"GBP": "\u00a3", "EUR": "\u20ac", "USD": "$"}

PAYMENT_TERMS: dict[str, tuple[str, int]] = {
    "receipt": ("Due on receipt", 0),
    "net7": ("Net 7", 7),
    "net14": ("Net 14", 14),
    "net30": ("Net 30", 30),
    "net60": ("Net 60", 60),
    "net90": ("Net 90", 90),
}


def calculate_line_amount(*, quantity: float, rate: float, discount: float) -> float:
    """Calculate line item amount after discount."""
    effective_rate = rate * (1 - discount / 100)
    return quantity * effective_rate


def calculate_expenses_total(expenses: tuple[Expense, ...]) -> float:
    """Sum all expense amounts."""
    return sum(e.amount for e in expenses)


def calculate_subtotal(*, line_amount: float, expenses_total: float) -> float:
    """Calculate subtotal from line item and expenses."""
    return line_amount + expenses_total


def calculate_vat(*, subtotal: float, vat_rate: float | None) -> float:
    """Calculate VAT amount. Returns 0.0 if no VAT rate."""
    if vat_rate is None or vat_rate == 0.0:
        return 0.0
    return subtotal * (vat_rate / 100)


def calculate_total(*, subtotal: float, vat_amount: float) -> float:
    """Calculate final total including VAT."""
    return subtotal + vat_amount


def convert_currency(*, total: float, fx_rate: float | None) -> float | None:
    """Convert total to another currency. Returns None if no FX rate."""
    if fx_rate is None:
        return None
    return total * fx_rate
