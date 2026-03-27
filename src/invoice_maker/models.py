"""Domain models for invoice generation.

All models are frozen dataclasses — immutable after creation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Company:
    """The invoicing company (seller)."""

    name: str
    number: str
    address: str
    email: str
    vat: str | None = None


@dataclass(frozen=True)
class Bank:
    """Bank account details for payment."""

    account_name: str
    bank_name: str | None = None
    sort_code: str | None = None
    account_number: str | None = None
    iban: str | None = None
    bic: str | None = None
    bank_address: str | None = None
    payment_note: str | None = None


@dataclass(frozen=True)
class Client:
    """A client (buyer) with their defaults."""

    name: str
    currency: str
    default_rate: float
    default_description: str
    address: str | None = None
    contact: str | None = None
    email: str | None = None
    convert_to: str | None = None
    po: str | None = None
    bank: str | None = None
    payment_terms: str | None = None
    vat_rate: float | None = None


@dataclass(frozen=True)
class LineItem:
    """A single invoice line item."""

    description: str
    quantity: float
    rate: float
    amount: float
    discount: float = 0.0
    unit: str = "days"


@dataclass(frozen=True)
class Expense:
    """An expense line item."""

    description: str
    amount: float


@dataclass(frozen=True)
class Invoice:
    """A complete invoice with all computed values."""

    company: Company
    bank: Bank
    client: Client
    line_item: LineItem
    invoice_number: str
    invoice_date: datetime
    due_date: datetime
    payment_terms: str
    currency: str
    currency_symbol: str
    subtotal: float
    vat_amount: float
    total: float
    expenses: tuple[Expense, ...] = ()
    vat_rate: float | None = None
    fx_rate: float | None = None
    convert_to: str | None = None
    converted_total: float | None = None
    converted_symbol: str | None = None
    po: str | None = None
    service_start: datetime | None = None
    service_end: datetime | None = None
