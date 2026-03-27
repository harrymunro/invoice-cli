"""Tests for output formatting.

Covers JSON envelope (success & error), and human-readable generate output
including discount, PO, expenses, and FX conversion display.
"""

from __future__ import annotations

import json

from invoice_maker.models import Expense
from invoice_maker.output import format_error_json, format_human_generate, format_json

# ---------------------------------------------------------------------------
# format_json
# ---------------------------------------------------------------------------


class TestFormatJson:
    def test_success_envelope_structure(self) -> None:
        result = format_json(command="generate", data={"invoice": "INV-001"})
        parsed = json.loads(result)

        assert parsed["success"] is True
        assert parsed["command"] == "generate"
        assert parsed["data"] == {"invoice": "INV-001"}

    def test_does_not_include_error_key(self) -> None:
        result = format_json(command="generate", data={})
        parsed = json.loads(result)

        assert "error" not in parsed

    def test_different_command_names(self) -> None:
        for cmd in ("generate", "list", "preview"):
            result = format_json(command=cmd, data={"ok": True})
            parsed = json.loads(result)
            assert parsed["command"] == cmd

    def test_complex_data_payload(self) -> None:
        data = {
            "invoice_number": "INV-2026-003",
            "total": 4800.0,
            "expenses": [{"description": "Travel", "amount": 150.0}],
        }
        result = format_json(command="generate", data=data)
        parsed = json.loads(result)

        assert parsed["data"]["total"] == 4800.0
        assert len(parsed["data"]["expenses"]) == 1

    def test_output_is_indented_json(self) -> None:
        result = format_json(command="generate", data={"a": 1})
        # indented JSON has newlines and leading spaces
        assert "\n" in result
        assert "  " in result

    def test_empty_data_payload(self) -> None:
        result = format_json(command="generate", data={})
        parsed = json.loads(result)
        assert parsed["data"] == {}


# ---------------------------------------------------------------------------
# format_error_json
# ---------------------------------------------------------------------------


class TestFormatErrorJson:
    def test_error_envelope_structure(self) -> None:
        result = format_error_json(command="generate", error="Client not found")
        parsed = json.loads(result)

        assert parsed["success"] is False
        assert parsed["command"] == "generate"
        assert parsed["error"] == "Client not found"

    def test_does_not_include_data_key(self) -> None:
        result = format_error_json(command="generate", error="fail")
        parsed = json.loads(result)

        assert "data" not in parsed

    def test_different_command_names(self) -> None:
        result = format_error_json(command="preview", error="not found")
        parsed = json.loads(result)
        assert parsed["command"] == "preview"

    def test_output_is_indented_json(self) -> None:
        result = format_error_json(command="generate", error="boom")
        assert "\n" in result
        assert "  " in result


# ---------------------------------------------------------------------------
# format_human_generate
# ---------------------------------------------------------------------------


class TestFormatHumanGenerate:
    def test_basic_output_contains_invoice_number(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "INV-2026-001" in result

    def test_basic_output_contains_client(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "BigCorp Inc" in result

    def test_basic_output_contains_rate_line(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "20.0 days" in result
        assert "$200.00" in result

    def test_basic_output_contains_total(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "$4000.00" in result

    def test_basic_output_contains_saved_path(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "Saved:" in result
        assert "/tmp/invoices/INV-2026-001.pdf" in result

    def test_discount_shows_percentage(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=2000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            discount=50.0,
        )
        assert "(-50%)" in result

    def test_no_discount_omits_percentage(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "(-" not in result

    def test_zero_discount_omits_percentage(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            discount=0.0,
        )
        assert "(-" not in result

    def test_po_number_displayed(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            po="PO-1058",
        )
        assert "PO-1058" in result

    def test_no_po_omits_po_line(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "PO:" not in result

    def test_service_period_displayed(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            service_start="2026-01-01",
            service_end="2026-01-31",
        )
        assert "2026-01-01" in result
        assert "2026-01-31" in result
        assert "Period:" in result

    def test_no_service_period_omits_period_line(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "Period:" not in result

    def test_expenses_displayed(self) -> None:
        expenses = (
            Expense(description="Travel", amount=150.0),
            Expense(description="Software License", amount=50.0),
        )
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4200.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            expenses=expenses,
        )
        assert "Expense: Travel" in result
        assert "$150.00" in result
        assert "Expense: Software License" in result
        assert "$50.00" in result

    def test_no_expenses_omits_expense_lines(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "Expense:" not in result

    def test_fx_conversion_displayed(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
            convert_to="GBP",
            converted_symbol="\u00a3",
            converted_total=3160.0,
        )
        assert "GBP" in result
        assert "\u00a33160.00" in result

    def test_no_conversion_omits_conversion_line(self) -> None:
        result = format_human_generate(
            invoice_number="INV-2026-001",
            client_name="BigCorp Inc",
            quantity=20.0,
            unit="days",
            rate=200.0,
            currency_symbol="$",
            total=4000.0,
            output_path="/tmp/invoices/INV-2026-001.pdf",
        )
        assert "GBP" not in result

    def test_full_output_with_all_options(self) -> None:
        expenses = (Expense(description="Hotel", amount=200.0),)
        result = format_human_generate(
            invoice_number="INV-2026-005",
            client_name="MegaCorp",
            quantity=15.0,
            unit="hours",
            rate=100.0,
            currency_symbol="$",
            total=1700.0,
            output_path="/tmp/invoices/INV-2026-005.pdf",
            discount=10.0,
            po="PO-9999",
            service_start="2026-03-01",
            service_end="2026-03-15",
            expenses=expenses,
            convert_to="GBP",
            converted_symbol="\u00a3",
            converted_total=1343.0,
        )
        assert "INV-2026-005" in result
        assert "MegaCorp" in result
        assert "PO-9999" in result
        assert "2026-03-01" in result
        assert "2026-03-15" in result
        assert "15.0 hours" in result
        assert "$100.00" in result
        assert "(-10%)" in result
        assert "Expense: Hotel" in result
        assert "$200.00" in result
        assert "$1700.00" in result
        assert "GBP" in result
        assert "\u00a31343.00" in result
        assert "Saved:" in result
