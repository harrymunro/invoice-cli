"""Output formatting for JSON and human-readable modes."""

from __future__ import annotations

import json

from invoice_maker.models import Expense


def format_json(*, command: str, data: dict) -> str:
    """Format a success response as JSON."""
    envelope = {
        "success": True,
        "command": command,
        "data": data,
    }
    return json.dumps(envelope, indent=2)


def format_error_json(*, command: str, error: str) -> str:
    """Format an error response as JSON."""
    envelope = {
        "success": False,
        "command": command,
        "error": error,
    }
    return json.dumps(envelope, indent=2)


def format_human_generate(
    *,
    invoice_number: str,
    client_name: str,
    quantity: float,
    unit: str,
    rate: float,
    currency_symbol: str,
    total: float,
    output_path: str,
    discount: float | None = None,
    po: str | None = None,
    service_start: str | None = None,
    service_end: str | None = None,
    expenses: tuple[Expense, ...] = (),
    convert_to: str | None = None,
    converted_symbol: str | None = None,
    converted_total: float | None = None,
) -> str:
    """Format human-readable output for the generate command."""
    lines = [
        "",
        f"  Invoice: {invoice_number}",
        f"  Client:  {client_name}",
    ]

    if po:
        lines.append(f"  PO:      {po}")

    if service_start and service_end:
        lines.append(f"  Period:  {service_start} - {service_end}")

    rate_line = f"  {quantity} {unit} \u00d7 {currency_symbol}{rate:.2f}"
    if discount and discount > 0:
        rate_line += f" (-{discount:.0f}%)"
    lines.append(rate_line)

    for expense in expenses:
        desc = f"  Expense: {expense.description} \u2014 {currency_symbol}{expense.amount:.2f}"
        lines.append(desc)

    lines.append(f"  Total:   {currency_symbol}{total:.2f}")

    if convert_to and converted_symbol and converted_total is not None:
        lines.append(f"  ({convert_to}: {converted_symbol}{converted_total:.2f})")

    lines.append(f"\n  Saved: {output_path}")
    lines.append("")

    return "\n".join(lines)
