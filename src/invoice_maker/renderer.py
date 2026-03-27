"""PDF renderer for invoices.

Takes an Invoice model and produces a professional-looking A4 PDF.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from invoice_maker.calculator import PAYMENT_TERMS
from invoice_maker.models import Invoice

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def render_pdf(*, invoice: Invoice, output_path: Path) -> None:
    """Render *invoice* as a PDF written to *output_path*."""
    styles = _build_styles()
    elements: list[object] = []

    elements.extend(_build_header(invoice, styles))
    elements.append(Spacer(1, 5 * mm))
    elements.extend(_build_company_and_invoice_info(invoice, styles))
    elements.append(Spacer(1, 10 * mm))
    elements.extend(_build_bill_to(invoice, styles))
    elements.append(Spacer(1, 8 * mm))
    elements.extend(_build_line_items_table(invoice))
    elements.append(Spacer(1, 5 * mm))
    elements.extend(_build_totals(invoice))
    elements.append(Spacer(1, 10 * mm))
    elements.extend(_build_payment_details(invoice, styles))

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    doc.build(elements)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _format_date(date_obj: datetime) -> str:
    """Format a datetime as '01 March 2026'."""
    return date_obj.strftime("%d %B %Y")


def _build_styles() -> dict[str, ParagraphStyle]:
    """Build the stylesheet used across all sections."""
    base = getSampleStyleSheet()
    custom: dict[str, ParagraphStyle] = {}

    custom["CompanyName"] = ParagraphStyle(
        "CompanyName",
        parent=base["Normal"],
        fontSize=18,
        fontName="Helvetica-Bold",
        spaceAfter=2 * mm,
    )
    custom["CompanyDetails"] = ParagraphStyle(
        "CompanyDetails",
        parent=base["Normal"],
        fontSize=9,
        fontName="Helvetica",
        spaceAfter=1 * mm,
    )
    custom["InvoiceTitle"] = ParagraphStyle(
        "InvoiceTitle",
        parent=base["Normal"],
        fontSize=20,
        fontName="Helvetica-Bold",
        alignment=TA_RIGHT,
    )
    custom["InvoiceDetails"] = ParagraphStyle(
        "InvoiceDetails",
        parent=base["Normal"],
        fontSize=9,
        fontName="Helvetica",
        alignment=TA_RIGHT,
        spaceAfter=1 * mm,
    )
    custom["SectionTitle"] = ParagraphStyle(
        "SectionTitle",
        parent=base["Normal"],
        fontSize=10,
        fontName="Helvetica-Bold",
        spaceBefore=5 * mm,
        spaceAfter=2 * mm,
    )
    return custom


def _build_header(invoice: Invoice, styles: dict[str, ParagraphStyle]) -> list[object]:
    """Company name (left) + 'INVOICE' title (right)."""
    header_data = [
        [
            Paragraph(invoice.company.name, styles["CompanyName"]),
            Paragraph("INVOICE", styles["InvoiceTitle"]),
        ]
    ]
    header_table = Table(header_data, colWidths=[100 * mm, 70 * mm])
    header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return [header_table]


def _build_company_and_invoice_info(
    invoice: Invoice,
    styles: dict[str, ParagraphStyle],
) -> list[object]:
    """Left column: company details.  Right column: invoice metadata."""
    company = invoice.company

    # -- company info (left) --
    company_info: list[object] = []
    if company.address:
        for line in company.address.strip().split("\n"):
            company_info.append(Paragraph(line, styles["CompanyDetails"]))
    if company.email:
        company_info.append(Paragraph(company.email, styles["CompanyDetails"]))
    if company.vat:
        company_info.append(Paragraph(f"VAT: {company.vat}", styles["CompanyDetails"]))
    if company.number:
        company_info.append(
            Paragraph(f"Company No: {company.number}", styles["CompanyDetails"])
        )

    # -- invoice info (right) --
    terms_label = PAYMENT_TERMS.get(invoice.payment_terms, ("Net 30", 30))[0]
    invoice_info: list[object] = [
        Paragraph(f"Invoice #: {invoice.invoice_number}", styles["InvoiceDetails"]),
        Paragraph(f"Date: {_format_date(invoice.invoice_date)}", styles["InvoiceDetails"]),
        Paragraph(f"Due: {_format_date(invoice.due_date)}", styles["InvoiceDetails"]),
        Paragraph(f"Terms: {terms_label}", styles["InvoiceDetails"]),
    ]
    if invoice.po:
        invoice_info.append(
            Paragraph(f"PO #: {invoice.po}", styles["InvoiceDetails"])
        )
    if invoice.service_start and invoice.service_end:
        period = (
            f"Service Period: {_format_date(invoice.service_start)}"
            f" - {_format_date(invoice.service_end)}"
        )
        invoice_info.append(Paragraph(period, styles["InvoiceDetails"]))

    details_table = Table(
        [[company_info, invoice_info]], colWidths=[100 * mm, 70 * mm]
    )
    details_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return [details_table]


def _build_bill_to(
    invoice: Invoice,
    styles: dict[str, ParagraphStyle],
) -> list[object]:
    """Bill To section with client name (bold), contact, address, email."""
    client = invoice.client
    elements: list[object] = [
        Paragraph("Bill To:", styles["SectionTitle"]),
        Paragraph(f"<b>{client.name}</b>", styles["CompanyDetails"]),
    ]
    if client.contact:
        elements.append(Paragraph(client.contact, styles["CompanyDetails"]))
    if client.address:
        for line in client.address.strip().split("\n"):
            elements.append(Paragraph(line, styles["CompanyDetails"]))
    if client.email:
        elements.append(Paragraph(client.email, styles["CompanyDetails"]))
    return elements


def _build_line_items_table(invoice: Invoice) -> list[object]:
    """Line items table — 4 cols normally, 5 if there is a discount."""
    item = invoice.line_item
    sym = invoice.currency_symbol
    has_discount = item.discount > 0
    qty_label = f"{item.quantity} {item.unit}"

    if has_discount:
        table_data: list[list[str]] = [
            ["Description", "Qty", "Rate", "Discount", "Amount"]
        ]
        table_data.append([
            item.description,
            qty_label,
            f"{sym}{item.rate:.2f}",
            f"{item.discount:.0f}%",
            f"{sym}{item.amount:.2f}",
        ])
        for expense in invoice.expenses:
            table_data.append([
                expense.description, "", "", "", f"{sym}{expense.amount:.2f}"
            ])
        col_widths = [70 * mm, 22 * mm, 25 * mm, 23 * mm, 30 * mm]
    else:
        table_data = [["Description", "Qty", "Rate", "Amount"]]
        table_data.append([
            item.description,
            qty_label,
            f"{sym}{item.rate:.2f}",
            f"{sym}{item.amount:.2f}",
        ])
        for expense in invoice.expenses:
            table_data.append([
                expense.description, "", "", f"{sym}{expense.amount:.2f}"
            ])
        col_widths = [85 * mm, 25 * mm, 30 * mm, 30 * mm]

    items_table = Table(table_data, colWidths=col_widths)
    items_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#374151")),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("TOPPADDING", (0, 0), (-1, 0), 8),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ("TOPPADDING", (0, 1), (-1, -1), 6),
            ("ALIGN", (1, 0), (-1, -1), "LEFT"),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E5E7EB")),
        ])
    )
    return [items_table]


def _build_totals(invoice: Invoice) -> list[object]:
    """Right-aligned totals block: Subtotal, VAT, Total Due, Converted."""
    sym = invoice.currency_symbol

    totals_data: list[list[str]] = [
        ["Subtotal:", f"{sym}{invoice.subtotal:.2f}"],
    ]
    if invoice.vat_rate:
        totals_data.append([
            f"VAT ({invoice.vat_rate:.0f}%):",
            f"{sym}{invoice.vat_amount:.2f}",
        ])
    totals_data.append(["Total Due:", f"{sym}{invoice.total:.2f}"])

    total_row_idx = len(totals_data) - 1

    if invoice.converted_total is not None:
        totals_data.append([
            f"Converted ({invoice.convert_to} @ {invoice.fx_rate}):",
            f"{invoice.converted_symbol}{invoice.converted_total:.2f}",
        ])

    totals_table = Table(totals_data, colWidths=[35 * mm, 35 * mm])
    table_styles = [
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BACKGROUND", (0, total_row_idx), (-1, total_row_idx), HexColor("#374151")),
        ("TEXTCOLOR", (0, total_row_idx), (-1, total_row_idx), HexColor("#FFFFFF")),
        ("FONTNAME", (0, total_row_idx), (-1, total_row_idx), "Helvetica-Bold"),
    ]
    if invoice.converted_total is not None:
        converted_row = total_row_idx + 1
        table_styles.extend([
            ("BACKGROUND", (0, converted_row), (-1, converted_row), HexColor("#4B5563")),
            ("TEXTCOLOR", (0, converted_row), (-1, converted_row), HexColor("#FFFFFF")),
            ("FONTNAME", (0, converted_row), (-1, converted_row), "Helvetica-Bold"),
        ])
    totals_table.setStyle(TableStyle(table_styles))

    totals_wrapper = Table([[totals_table]], colWidths=[170 * mm])
    totals_wrapper.setStyle(TableStyle([("ALIGN", (0, 0), (0, 0), "RIGHT")]))
    return [totals_wrapper]


def _build_payment_details(
    invoice: Invoice,
    styles: dict[str, ParagraphStyle],
) -> list[object]:
    """Payment Details section — conditional on which bank fields are set."""
    bank = invoice.bank
    elements: list[object] = [
        Paragraph("Payment Details", styles["SectionTitle"]),
    ]
    if bank.account_name:
        elements.append(
            Paragraph(f"Account Name: {bank.account_name}", styles["CompanyDetails"])
        )
    if bank.bank_name:
        elements.append(
            Paragraph(f"Bank: {bank.bank_name}", styles["CompanyDetails"])
        )
    if bank.bank_address:
        elements.append(
            Paragraph(f"Bank Address: {bank.bank_address}", styles["CompanyDetails"])
        )
    if bank.sort_code:
        elements.append(
            Paragraph(f"Sort Code: {bank.sort_code}", styles["CompanyDetails"])
        )
    if bank.account_number:
        elements.append(
            Paragraph(f"Account Number: {bank.account_number}", styles["CompanyDetails"])
        )
    if bank.iban:
        elements.append(
            Paragraph(f"IBAN: {bank.iban}", styles["CompanyDetails"])
        )
    if bank.bic:
        elements.append(
            Paragraph(f"BIC/SWIFT: {bank.bic}", styles["CompanyDetails"])
        )
    if bank.payment_note:
        elements.append(Spacer(1, 2 * mm))
        elements.append(
            Paragraph(f"<i>{bank.payment_note}</i>", styles["CompanyDetails"])
        )
    return elements
