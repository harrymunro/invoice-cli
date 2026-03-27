"""Tests for domain models.

Covers creation, immutability (frozen), default values, and full Invoice assembly.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from invoice_maker.models import Bank, Client, Company, Expense, Invoice, LineItem

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def company() -> Company:
    return Company(
        name="Acme Ltd",
        number="12345678",
        address="1 Test Street\nLondon, UK",
        email="billing@acme.example",
    )


@pytest.fixture()
def bank() -> Bank:
    return Bank(account_name="Acme Ltd")


@pytest.fixture()
def client() -> Client:
    return Client(
        name="BigCorp Inc",
        currency="USD",
        default_rate=200.0,
        default_description="Consulting Services",
    )


@pytest.fixture()
def line_item() -> LineItem:
    return LineItem(
        description="Consulting Services",
        quantity=20.0,
        rate=200.0,
        amount=4000.0,
    )


@pytest.fixture()
def expense() -> Expense:
    return Expense(description="Travel", amount=150.0)


# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------


class TestCompany:
    def test_create_with_required_fields(self, company: Company) -> None:
        assert company.name == "Acme Ltd"
        assert company.number == "12345678"
        assert company.address == "1 Test Street\nLondon, UK"
        assert company.email == "billing@acme.example"

    def test_optional_vat_defaults_to_none(self, company: Company) -> None:
        assert company.vat is None

    def test_create_with_vat(self) -> None:
        c = Company(
            name="Acme Ltd",
            number="12345678",
            address="1 Test Street",
            email="billing@acme.example",
            vat="GB123456789",
        )
        assert c.vat == "GB123456789"

    def test_frozen_immutability(self, company: Company) -> None:
        with pytest.raises(AttributeError):
            company.name = "Changed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Bank
# ---------------------------------------------------------------------------


class TestBank:
    def test_create_with_required_fields(self, bank: Bank) -> None:
        assert bank.account_name == "Acme Ltd"

    def test_optional_fields_default_to_none(self, bank: Bank) -> None:
        assert bank.bank_name is None
        assert bank.sort_code is None
        assert bank.account_number is None
        assert bank.iban is None
        assert bank.bic is None
        assert bank.bank_address is None
        assert bank.payment_note is None

    def test_create_with_all_fields(self) -> None:
        b = Bank(
            account_name="Acme Ltd",
            bank_name="Example Bank",
            sort_code="00-00-00",
            account_number="12345678",
            iban="GB00EXMP00000099988877",
            bic="EXMPGB2L",
            bank_address="1 Test Street, London",
            payment_note="Please reference invoice number",
        )
        assert b.bank_name == "Example Bank"
        assert b.sort_code == "00-00-00"
        assert b.account_number == "12345678"
        assert b.iban == "GB00EXMP00000099988877"
        assert b.bic == "EXMPGB2L"
        assert b.bank_address == "1 Test Street, London"
        assert b.payment_note == "Please reference invoice number"

    def test_frozen_immutability(self, bank: Bank) -> None:
        with pytest.raises(AttributeError):
            bank.account_name = "Changed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class TestClient:
    def test_create_with_required_fields(self, client: Client) -> None:
        assert client.name == "BigCorp Inc"
        assert client.currency == "USD"
        assert client.default_rate == 200.0
        assert client.default_description == "Consulting Services"

    def test_optional_fields_default_to_none(self, client: Client) -> None:
        assert client.address is None
        assert client.contact is None
        assert client.email is None
        assert client.convert_to is None
        assert client.po is None
        assert client.bank is None
        assert client.payment_terms is None
        assert client.vat_rate is None

    def test_create_with_all_fields(self) -> None:
        c = Client(
            name="BigCorp Inc",
            currency="USD",
            default_rate=200.0,
            default_description="Consulting Services",
            address="123 Corp Ave\nNew York, US",
            contact="Jane Smith",
            email="accounts@bigcorp.example",
            convert_to="GBP",
            po="PO-9999",
            bank="monzo",
            payment_terms="net60",
            vat_rate=20.0,
        )
        assert c.address == "123 Corp Ave\nNew York, US"
        assert c.contact == "Jane Smith"
        assert c.email == "accounts@bigcorp.example"
        assert c.convert_to == "GBP"
        assert c.po == "PO-9999"
        assert c.bank == "monzo"
        assert c.payment_terms == "net60"
        assert c.vat_rate == 20.0

    def test_frozen_immutability(self, client: Client) -> None:
        with pytest.raises(AttributeError):
            client.currency = "GBP"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# LineItem
# ---------------------------------------------------------------------------


class TestLineItem:
    def test_create_with_required_fields(self, line_item: LineItem) -> None:
        assert line_item.description == "Consulting Services"
        assert line_item.quantity == 20.0
        assert line_item.rate == 200.0
        assert line_item.amount == 4000.0

    def test_default_discount_is_zero(self, line_item: LineItem) -> None:
        assert line_item.discount == 0.0

    def test_default_unit_is_days(self, line_item: LineItem) -> None:
        assert line_item.unit == "days"

    def test_create_with_custom_defaults(self) -> None:
        item = LineItem(
            description="Workshop",
            quantity=2.0,
            rate=500.0,
            amount=750.0,
            discount=25.0,
            unit="sessions",
        )
        assert item.discount == 25.0
        assert item.unit == "sessions"

    def test_frozen_immutability(self, line_item: LineItem) -> None:
        with pytest.raises(AttributeError):
            line_item.rate = 300.0  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Expense
# ---------------------------------------------------------------------------


class TestExpense:
    def test_create(self, expense: Expense) -> None:
        assert expense.description == "Travel"
        assert expense.amount == 150.0

    def test_frozen_immutability(self, expense: Expense) -> None:
        with pytest.raises(AttributeError):
            expense.amount = 999.0  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Invoice
# ---------------------------------------------------------------------------


class TestInvoice:
    def test_create_minimal_invoice(
        self,
        company: Company,
        bank: Bank,
        client: Client,
        line_item: LineItem,
    ) -> None:
        inv = Invoice(
            company=company,
            bank=bank,
            client=client,
            line_item=line_item,
            invoice_number="INV-2026-001",
            invoice_date=datetime(2026, 3, 1),
            due_date=datetime(2026, 3, 31),
            payment_terms="net30",
            currency="USD",
            currency_symbol="$",
            subtotal=4000.0,
            vat_amount=0.0,
            total=4000.0,
        )
        assert inv.invoice_number == "INV-2026-001"
        assert inv.company.name == "Acme Ltd"
        assert inv.bank.account_name == "Acme Ltd"
        assert inv.client.name == "BigCorp Inc"
        assert inv.line_item.amount == 4000.0
        assert inv.payment_terms == "net30"
        assert inv.currency == "USD"
        assert inv.currency_symbol == "$"
        assert inv.subtotal == 4000.0
        assert inv.vat_amount == 0.0
        assert inv.total == 4000.0

    def test_optional_fields_default_correctly(
        self,
        company: Company,
        bank: Bank,
        client: Client,
        line_item: LineItem,
    ) -> None:
        inv = Invoice(
            company=company,
            bank=bank,
            client=client,
            line_item=line_item,
            invoice_number="INV-2026-001",
            invoice_date=datetime(2026, 3, 1),
            due_date=datetime(2026, 3, 31),
            payment_terms="net30",
            currency="USD",
            currency_symbol="$",
            subtotal=4000.0,
            vat_amount=0.0,
            total=4000.0,
        )
        assert inv.expenses == ()
        assert inv.vat_rate is None
        assert inv.fx_rate is None
        assert inv.convert_to is None
        assert inv.converted_total is None
        assert inv.converted_symbol is None
        assert inv.po is None
        assert inv.service_start is None
        assert inv.service_end is None

    def test_create_full_invoice_with_all_fields(
        self,
        company: Company,
        bank: Bank,
        client: Client,
        line_item: LineItem,
    ) -> None:
        expenses = (
            Expense(description="Travel", amount=150.0),
            Expense(description="Software License", amount=50.0),
        )
        inv = Invoice(
            company=company,
            bank=bank,
            client=client,
            line_item=line_item,
            invoice_number="INV-2026-002",
            invoice_date=datetime(2026, 3, 1),
            due_date=datetime(2026, 4, 30),
            payment_terms="net60",
            currency="USD",
            currency_symbol="$",
            subtotal=4000.0,
            vat_amount=800.0,
            total=5000.0,
            expenses=expenses,
            vat_rate=20.0,
            fx_rate=0.79,
            convert_to="GBP",
            converted_total=3950.0,
            converted_symbol="\u00a3",
            po="PO-1058",
            service_start=datetime(2026, 3, 1),
            service_end=datetime(2026, 3, 31),
        )
        assert inv.expenses == expenses
        assert len(inv.expenses) == 2
        assert inv.expenses[0].description == "Travel"
        assert inv.vat_rate == 20.0
        assert inv.fx_rate == 0.79
        assert inv.convert_to == "GBP"
        assert inv.converted_total == 3950.0
        assert inv.converted_symbol == "\u00a3"
        assert inv.po == "PO-1058"
        assert inv.service_start == datetime(2026, 3, 1)
        assert inv.service_end == datetime(2026, 3, 31)

    def test_frozen_immutability(
        self,
        company: Company,
        bank: Bank,
        client: Client,
        line_item: LineItem,
    ) -> None:
        inv = Invoice(
            company=company,
            bank=bank,
            client=client,
            line_item=line_item,
            invoice_number="INV-2026-001",
            invoice_date=datetime(2026, 3, 1),
            due_date=datetime(2026, 3, 31),
            payment_terms="net30",
            currency="USD",
            currency_symbol="$",
            subtotal=4000.0,
            vat_amount=0.0,
            total=4000.0,
        )
        with pytest.raises(AttributeError):
            inv.total = 9999.0  # type: ignore[misc]

    def test_nested_model_immutability(
        self,
        company: Company,
        bank: Bank,
        client: Client,
        line_item: LineItem,
    ) -> None:
        """Verify that nested frozen models inside Invoice are also immutable."""
        inv = Invoice(
            company=company,
            bank=bank,
            client=client,
            line_item=line_item,
            invoice_number="INV-2026-001",
            invoice_date=datetime(2026, 3, 1),
            due_date=datetime(2026, 3, 31),
            payment_terms="net30",
            currency="USD",
            currency_symbol="$",
            subtotal=4000.0,
            vat_amount=0.0,
            total=4000.0,
        )
        with pytest.raises(AttributeError):
            inv.company.name = "Hacked"  # type: ignore[misc]
        with pytest.raises(AttributeError):
            inv.line_item.rate = 0.0  # type: ignore[misc]
