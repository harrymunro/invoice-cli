"""CLI entry point using Click.

Supports both:
  invoice generate <client> <quantity> [options]
  invoice <client> <quantity> [options]
"""

from __future__ import annotations

import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

import click

from invoice_maker.calculator import (
    CURRENCIES,
    PAYMENT_TERMS,
    calculate_expenses_total,
    calculate_line_amount,
    calculate_subtotal,
    calculate_total,
    calculate_vat,
    convert_currency,
)
from invoice_maker.config import (
    ConfigError,
    get_bank,
    get_client,
    get_company,
    load_config,
    resolve_config_path,
    validate_config,
)
from invoice_maker.models import Expense, Invoice, LineItem
from invoice_maker.numbering import next_invoice_number
from invoice_maker.output import format_error_json, format_human_generate, format_json
from invoice_maker.renderer import render_pdf


class DefaultGroup(click.Group):
    """A Click group that falls through to a default command.

    If the first argument doesn't match a known subcommand, it assumes
    the 'generate' command.
    """

    def parse_args(self, ctx, args):
        if args and args[0] not in self.commands and not args[0].startswith("-"):
            args = ["generate", *args]
        return super().parse_args(ctx, args)


@click.group(cls=DefaultGroup)
@click.version_option(package_name="invoice-maker")
def main():
    """Agent-friendly CLI invoice generator for UK contractors."""


@main.command()
@click.argument("client_key")
@click.argument("quantity", type=float)
@click.option("--rate", type=float, help="Override default rate")
@click.option("--desc", help="Override default description")
@click.option("--discount", type=float, default=0, help="Discount percentage (0-100)")
@click.option("--fx", type=float, help="Exchange rate for currency conversion")
@click.option("--invoice", "invoice_num", help="Custom invoice number")
@click.option("--vat", type=float, help="VAT rate (omit for no VAT)")
@click.option(
    "--terms",
    default=None,
    help="Payment terms: receipt, net7, net14, net30, net60, net90",
)
@click.option("--po", help="Purchase order number")
@click.option("--start", help="Service period start date (YYYY-MM-DD)")
@click.option("--end", help="Service period end date (YYYY-MM-DD)")
@click.option("--unit", default="days", help="Quantity unit: days or hours")
@click.option("--bank", "bank_account", help="Bank account key")
@click.option(
    "--expense",
    multiple=True,
    help='Expense as "description:amount" (repeatable)',
)
@click.option(
    "--config",
    "config_path",
    type=click.Path(path_type=Path),
    help="Config file path",
)
@click.option("--json", "use_json", is_flag=True, help="Output structured JSON")
def generate(
    client_key,
    quantity,
    rate,
    desc,
    discount,
    fx,
    invoice_num,
    vat,
    terms,
    po,
    start,
    end,
    unit,
    bank_account,
    expense,
    config_path,
    use_json,
):
    """Generate an invoice for CLIENT_KEY with QUANTITY days/hours."""
    try:
        invoice = _build_invoice(
            client_key=client_key,
            quantity=quantity,
            rate=rate,
            desc=desc,
            discount=discount,
            fx=fx,
            invoice_num=invoice_num,
            vat=vat,
            terms=terms,
            po=po,
            start=start,
            end=end,
            unit=unit,
            bank_account=bank_account,
            expense=expense,
            config_path=config_path,
        )

        output_dir = Path.cwd() / "invoices"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"{invoice.invoice_number}.pdf"
        render_pdf(invoice=invoice, output_path=output_path)

        _print_output(invoice=invoice, output_path=output_path, use_json=use_json)

    except ConfigError as e:
        if use_json:
            click.echo(format_error_json(command="generate", error=str(e)))
            sys.exit(1)
        raise click.ClickException(str(e)) from None


@main.command()
@click.option(
    "--path", type=click.Path(path_type=Path), default=None, help="Directory to create config in"
)
def init(path):
    """Initialise a config.yaml from the example template."""
    target_dir = path or Path.cwd()
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "config.yaml"

    if target.exists():
        raise click.ClickException(f"Config already exists at {target}")

    # Find config.example.yaml — look relative to the package, then cwd
    example = Path(__file__).parent.parent.parent / "config.example.yaml"
    if not example.exists():
        example = Path.cwd() / "config.example.yaml"
    if not example.exists():
        raise click.ClickException("Could not find config.example.yaml template")

    shutil.copy2(example, target)
    click.echo(f"Config created at {target}")
    click.echo("Edit it with your company, bank, and client details.")


@main.command()
@click.option("--config", "config_path", type=click.Path(path_type=Path), help="Config file path")
@click.option("--json", "use_json", is_flag=True, help="Output structured JSON")
def validate(config_path, use_json):
    """Validate the config file."""
    try:
        resolved_path = resolve_config_path(explicit=config_path)
        config = load_config(resolved_path)
        validate_config(config)

        num_clients = len(config.get("clients", {}))
        num_banks = len(config.get("banks", {}))

        if use_json:
            click.echo(
                format_json(
                    command="validate",
                    data={
                        "valid": True,
                        "config_path": str(resolved_path),
                        "clients": num_clients,
                        "banks": num_banks,
                    },
                )
            )
        else:
            click.echo(f"Config valid: {resolved_path}")
            click.echo(f"  {num_clients} client(s), {num_banks} bank account(s)")
    except ConfigError as e:
        if use_json:
            click.echo(format_error_json(command="validate", error=str(e)))
            sys.exit(1)
        raise click.ClickException(str(e)) from None


@main.command("list-clients")
@click.option("--config", "config_path", type=click.Path(path_type=Path), help="Config file path")
@click.option("--json", "use_json", is_flag=True, help="Output structured JSON")
def list_clients(config_path, use_json):
    """List all configured clients."""
    try:
        resolved_path = resolve_config_path(explicit=config_path)
        config = load_config(resolved_path)

        clients_data = []
        for key, client_dict in config.get("clients", {}).items():
            clients_data.append(
                {
                    "key": key,
                    "name": client_dict.get("name", key),
                    "currency": client_dict.get("currency", "GBP"),
                    "default_rate": client_dict.get("default_rate", 0),
                }
            )

        if use_json:
            click.echo(format_json(command="list-clients", data={"clients": clients_data}))
        else:
            click.echo("Configured clients:")
            for c in clients_data:
                symbol = CURRENCIES.get(c["currency"], c["currency"])
                click.echo(
                    f"  {c['key']:15s} {c['name']:25s} {symbol}{c['default_rate']:.2f}/day"
                )
    except ConfigError as e:
        if use_json:
            click.echo(format_error_json(command="list-clients", error=str(e)))
            sys.exit(1)
        raise click.ClickException(str(e)) from None


@main.command()
@click.argument("client_key")
@click.option("--config", "config_path", type=click.Path(path_type=Path), help="Config file path")
@click.option("--json", "use_json", is_flag=True, help="Output structured JSON")
def show(client_key, config_path, use_json):
    """Show details for a specific client."""
    try:
        resolved_path = resolve_config_path(explicit=config_path)
        config = load_config(resolved_path)
        client = get_client(config, client_key)
        symbol = CURRENCIES.get(client.currency, client.currency)

        if use_json:
            data = {
                "key": client_key,
                "name": client.name,
                "currency": client.currency,
                "default_rate": client.default_rate,
                "default_description": client.default_description,
                "address": client.address,
                "contact": client.contact,
                "email": client.email,
                "convert_to": client.convert_to,
                "po": client.po,
                "bank": client.bank,
                "payment_terms": client.payment_terms,
                "vat_rate": client.vat_rate,
            }
            click.echo(format_json(command="show", data=data))
        else:
            click.echo(f"Client: {client.name}")
            click.echo(f"  Rate:        {symbol}{client.default_rate:.2f}/day")
            click.echo(f"  Currency:    {client.currency}")
            click.echo(f"  Description: {client.default_description}")
            if client.address:
                click.echo(f"  Address:     {client.address.strip()}")
            if client.email:
                click.echo(f"  Email:       {client.email}")
            if client.po:
                click.echo(f"  PO:          {client.po}")
            if client.bank:
                click.echo(f"  Bank:        {client.bank}")
            if client.payment_terms:
                click.echo(f"  Terms:       {client.payment_terms}")
            if client.vat_rate is not None:
                click.echo(f"  VAT:         {client.vat_rate}%")
    except ConfigError as e:
        if use_json:
            click.echo(format_error_json(command="show", error=str(e)))
            sys.exit(1)
        raise click.ClickException(str(e)) from None


def _build_invoice(
    *,
    client_key: str,
    quantity: float,
    rate: float | None,
    desc: str | None,
    discount: float,
    fx: float | None,
    invoice_num: str | None,
    vat: float | None,
    terms: str | None,
    po: str | None,
    start: str | None,
    end: str | None,
    unit: str,
    bank_account: str | None,
    expense: tuple[str, ...],
    config_path: Path | None,
) -> Invoice:
    """Load config, resolve all options, and build an Invoice model."""
    resolved_path = resolve_config_path(explicit=config_path)
    config = load_config(resolved_path)
    validate_config(config)

    company = get_company(config)
    client = get_client(config, client_key)
    bank_key = bank_account or client.bank or "default"
    bank = get_bank(config, bank_key)

    final_rate = rate if rate is not None else client.default_rate
    final_desc = desc if desc else client.default_description

    line_amount = calculate_line_amount(quantity=quantity, rate=final_rate, discount=discount)
    line_item = LineItem(
        description=final_desc,
        quantity=quantity,
        rate=final_rate,
        amount=line_amount,
        discount=discount,
        unit=unit,
    )

    expenses = _parse_expenses(expense)
    expenses_total = calculate_expenses_total(expenses)
    subtotal = calculate_subtotal(line_amount=line_amount, expenses_total=expenses_total)

    vat_rate = _resolve_vat(cli_vat=vat, client=client, config=config)
    vat_amount = calculate_vat(subtotal=subtotal, vat_rate=vat_rate)
    total = calculate_total(subtotal=subtotal, vat_amount=vat_amount)

    final_terms = _resolve_terms(cli_terms=terms, client=client, config=config)
    invoice_date = datetime.now()
    _, days = PAYMENT_TERMS.get(final_terms, ("Net 30", 30))
    due_date = invoice_date + timedelta(days=days)

    invoice_number = _resolve_invoice_number(
        invoice_num=invoice_num, resolved_path=resolved_path, invoice_date=invoice_date
    )

    currency = client.currency
    currency_symbol = CURRENCIES.get(currency, currency)
    convert_to = client.convert_to if fx else None
    converted_total = convert_currency(total=total, fx_rate=fx)
    converted_symbol = CURRENCIES.get(convert_to, convert_to) if convert_to else None

    final_po = po if po else client.po
    service_start = datetime.strptime(start, "%Y-%m-%d") if start else None
    service_end = datetime.strptime(end, "%Y-%m-%d") if end else None

    return Invoice(
        company=company,
        bank=bank,
        client=client,
        line_item=line_item,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        payment_terms=final_terms,
        currency=currency,
        currency_symbol=currency_symbol,
        subtotal=subtotal,
        vat_rate=vat_rate,
        vat_amount=vat_amount,
        total=total,
        expenses=expenses,
        fx_rate=fx,
        convert_to=convert_to,
        converted_total=converted_total,
        converted_symbol=converted_symbol,
        po=final_po,
        service_start=service_start,
        service_end=service_end,
    )


def _print_output(*, invoice: Invoice, output_path: Path, use_json: bool) -> None:
    """Print the result in either JSON or human-readable format."""
    if use_json:
        data = {
            "invoice_number": invoice.invoice_number,
            "path": str(output_path),
            "client": invoice.client.name,
            "quantity": invoice.line_item.quantity,
            "rate": invoice.line_item.rate,
            "currency": invoice.currency,
            "subtotal": invoice.subtotal,
            "vat_rate": invoice.vat_rate,
            "vat_amount": invoice.vat_amount,
            "total": invoice.total,
        }
        if invoice.converted_total is not None:
            data["converted_total"] = invoice.converted_total
            data["converted_currency"] = invoice.convert_to
        click.echo(format_json(command="generate", data=data))
    else:
        click.echo(
            format_human_generate(
                invoice_number=invoice.invoice_number,
                client_name=invoice.client.name,
                quantity=invoice.line_item.quantity,
                unit=invoice.line_item.unit,
                rate=invoice.line_item.rate,
                currency_symbol=invoice.currency_symbol,
                total=invoice.total,
                output_path=str(output_path),
                discount=invoice.line_item.discount if invoice.line_item.discount > 0 else None,
                po=invoice.po,
                service_start=(
                    invoice.service_start.strftime("%d %B %Y") if invoice.service_start else None
                ),
                service_end=(
                    invoice.service_end.strftime("%d %B %Y") if invoice.service_end else None
                ),
                expenses=invoice.expenses,
                convert_to=invoice.convert_to,
                converted_symbol=invoice.converted_symbol,
                converted_total=invoice.converted_total,
            )
        )


def _parse_expenses(expense_args: tuple[str, ...]) -> tuple[Expense, ...]:
    """Parse expense strings in 'description:amount' format into Expense tuples."""
    expenses = []
    for exp in expense_args:
        if ":" not in exp:
            raise click.ClickException(
                f"Invalid expense format '{exp}'. Use 'description:amount'"
            )
        desc_part, amount_part = exp.rsplit(":", 1)
        try:
            expenses.append(Expense(description=desc_part.strip(), amount=float(amount_part)))
        except ValueError:
            raise click.ClickException(
                f"Invalid expense amount '{amount_part}' in '{exp}'"
            ) from None
    return tuple(expenses)


def _resolve_vat(
    *, cli_vat: float | None, client, config: dict
) -> float | None:
    """Resolve VAT rate from CLI flag, client config, or global defaults."""
    if cli_vat is not None:
        return cli_vat
    if client.vat_rate is not None:
        return client.vat_rate
    global_vat = config.get("defaults", {}).get("vat_rate")
    if global_vat:
        return float(global_vat)
    return None


def _resolve_terms(*, cli_terms: str | None, client, config: dict) -> str:
    """Resolve payment terms from CLI flag, client config, or global defaults."""
    if cli_terms:
        return cli_terms
    if client.payment_terms:
        return client.payment_terms
    return config.get("defaults", {}).get("payment_terms", "net30")


def _resolve_invoice_number(
    *, invoice_num: str | None, resolved_path: Path, invoice_date: datetime
) -> str:
    """Resolve invoice number from CLI flag or auto-generate."""
    if invoice_num:
        return invoice_num
    state_dir = resolved_path.parent
    state_path = state_dir / ".invoice-state.yaml"
    return next_invoice_number(state_path=state_path, now=invoice_date)
