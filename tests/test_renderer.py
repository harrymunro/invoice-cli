"""Tests for PDF renderer.

Covers basic PDF creation, magic bytes, VAT, expenses, discounts,
FX conversion, PO/service period, and IBAN bank details.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from invoice_maker.models import Bank, Client, Company, Expense, Invoice, LineItem
from invoice_maker.renderer import render_pdf


def _make_invoice(**overrides: object) -> Invoice:
    """Build a default test Invoice, merging *overrides* on top."""
    defaults: dict[str, object] = {
        "company": Company(
            name="Test Co Ltd",
            number="12345678",
            address="1 Test St\nLondon, EC1A 1BB",
            email="test@example.com",
            vat="GB123456789",
        ),
        "bank": Bank(
            account_name="Test Co Ltd",
            sort_code="00-00-00",
            account_number="12345678",
        ),
        "client": Client(
            name="Acme Corp",
            currency="USD",
            default_rate=200.0,
            default_description="Consulting Services",
        ),
        "line_item": LineItem(
            description="Consulting Services",
            quantity=20.0,
            rate=200.0,
            amount=4000.0,
        ),
        "invoice_number": "INV-2026-001",
        "invoice_date": datetime(2026, 3, 1),
        "due_date": datetime(2026, 3, 31),
        "payment_terms": "net30",
        "currency": "USD",
        "currency_symbol": "$",
        "subtotal": 4000.0,
        "vat_amount": 0.0,
        "total": 4000.0,
    }
    defaults.update(overrides)
    return Invoice(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Basic PDF creation
# ---------------------------------------------------------------------------


class TestBasicPdf:
    def test_creates_file(self, tmp_path: Path) -> None:
        output = tmp_path / "invoice.pdf"
        render_pdf(invoice=_make_invoice(), output_path=output)
        assert output.exists()

    def test_file_has_nonzero_size(self, tmp_path: Path) -> None:
        output = tmp_path / "invoice.pdf"
        render_pdf(invoice=_make_invoice(), output_path=output)
        assert output.stat().st_size > 0

    def test_pdf_magic_bytes(self, tmp_path: Path) -> None:
        output = tmp_path / "invoice.pdf"
        render_pdf(invoice=_make_invoice(), output_path=output)
        raw = output.read_bytes()
        assert raw[:5] == b"%PDF-"


# ---------------------------------------------------------------------------
# VAT
# ---------------------------------------------------------------------------


class TestWithVat:
    def test_pdf_with_vat(self, tmp_path: Path) -> None:
        output = tmp_path / "vat.pdf"
        invoice = _make_invoice(
            vat_rate=20.0,
            vat_amount=800.0,
            total=4800.0,
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# Expenses
# ---------------------------------------------------------------------------


class TestWithExpenses:
    def test_pdf_with_expenses(self, tmp_path: Path) -> None:
        output = tmp_path / "expenses.pdf"
        expenses = (
            Expense(description="Travel", amount=150.0),
            Expense(description="Software License", amount=50.0),
        )
        invoice = _make_invoice(
            expenses=expenses,
            subtotal=4200.0,
            total=4200.0,
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# Discount
# ---------------------------------------------------------------------------


class TestWithDiscount:
    def test_pdf_with_discount(self, tmp_path: Path) -> None:
        output = tmp_path / "discount.pdf"
        line_item = LineItem(
            description="Consulting Services",
            quantity=20.0,
            rate=200.0,
            amount=3000.0,
            discount=25.0,
        )
        invoice = _make_invoice(
            line_item=line_item,
            subtotal=3000.0,
            total=3000.0,
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# FX conversion
# ---------------------------------------------------------------------------


class TestWithFxConversion:
    def test_pdf_with_fx(self, tmp_path: Path) -> None:
        output = tmp_path / "fx.pdf"
        invoice = _make_invoice(
            fx_rate=0.79,
            convert_to="GBP",
            converted_total=3160.0,
            converted_symbol="£",
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# PO and service period
# ---------------------------------------------------------------------------


class TestWithPoAndServicePeriod:
    def test_pdf_with_po_and_period(self, tmp_path: Path) -> None:
        output = tmp_path / "po.pdf"
        invoice = _make_invoice(
            po="PO-1058",
            service_start=datetime(2026, 3, 1),
            service_end=datetime(2026, 3, 31),
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# IBAN bank (no sort code)
# ---------------------------------------------------------------------------


class TestWithIbanBank:
    def test_pdf_with_iban_bank(self, tmp_path: Path) -> None:
        output = tmp_path / "iban.pdf"
        iban_bank = Bank(
            account_name="Test Co Ltd",
            bank_name="Example Bank",
            iban="GB00 EXMP 0000 0099 9888 77",
            bic="EXMPGB2L",
            bank_address="1 Test Street, London EC1A 1BB",
        )
        invoice = _make_invoice(bank=iban_bank)
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0


# ---------------------------------------------------------------------------
# Full featured invoice
# ---------------------------------------------------------------------------


class TestFullFeaturedInvoice:
    def test_all_features_combined(self, tmp_path: Path) -> None:
        """An invoice exercising every optional field simultaneously."""
        output = tmp_path / "full.pdf"
        client = Client(
            name="BigCorp Inc",
            currency="USD",
            default_rate=200.0,
            default_description="Consulting Services",
            address="123 Corp Ave\nNew York, US",
            contact="Jane Smith",
            email="accounts@bigcorp.example",
        )
        line_item = LineItem(
            description="Principal Consultant",
            quantity=20.0,
            rate=200.0,
            amount=3000.0,
            discount=25.0,
        )
        expenses = (
            Expense(description="Travel", amount=150.0),
            Expense(description="Software License", amount=50.0),
        )
        iban_bank = Bank(
            account_name="Test Co Ltd",
            bank_name="Example Bank",
            iban="GB00 EXMP 0000 0099 9888 77",
            bic="EXMPGB2L",
            bank_address="1 Test Street, London EC1A 1BB",
            payment_note="Please reference invoice number",
        )
        invoice = _make_invoice(
            client=client,
            bank=iban_bank,
            line_item=line_item,
            expenses=expenses,
            subtotal=3200.0,
            vat_rate=20.0,
            vat_amount=640.0,
            total=3840.0,
            fx_rate=0.79,
            convert_to="GBP",
            converted_total=3033.60,
            converted_symbol="£",
            po="PO-1058",
            service_start=datetime(2026, 3, 1),
            service_end=datetime(2026, 3, 31),
        )
        render_pdf(invoice=invoice, output_path=output)
        assert output.exists()
        assert output.stat().st_size > 0
        raw = output.read_bytes()
        assert raw[:5] == b"%PDF-"
