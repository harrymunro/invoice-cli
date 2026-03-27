# invoice-maker

Agent-friendly CLI invoice generator for UK contractors.

Generate professional PDF invoices from a simple YAML config. Designed to be called by AI agents (like Claude Code) as well as humans.

## Features

- **Agent-first design** — `--json` output on all commands, predictable errors, discoverability commands
- **Simple YAML config** — company, banks, and clients defined in one file
- **Professional PDFs** — clean invoice layout via ReportLab
- **Multi-currency** — GBP, USD, EUR with FX conversion
- **UK contractor defaults** — VAT, payment terms, Companies House number
- **Multiple bank accounts** — switch per client or per invoice
- **Auto-incrementing invoice numbers** — with year rollover
- **Expenses, discounts, PO numbers, service periods**

## Installation

```bash
pip install invoice-maker
# or
pipx install invoice-maker
```

## Quick Start

```bash
# 1. Create your config
invoice init

# 2. Edit config.yaml with your company/bank/client details
#    (see config.example.yaml for reference)

# 3. Generate an invoice
invoice acme 20

# 4. Check the invoices/ directory for your PDF
```

## CLI Reference

### Generate an invoice

```bash
# Basic: 20 days for acme at their default rate
invoice acme 20

# Explicit subcommand form
invoice generate acme 20

# Override rate
invoice acme 20 --rate 300

# With VAT
invoice acme 20 --vat 20

# With currency conversion
invoice acme 20 --fx 0.79

# With discount
invoice acme 20 --discount 10

# With expenses
invoice acme 20 --expense "Travel:150" --expense "Hotel:300"

# Custom invoice number
invoice acme 20 --invoice INV-CUSTOM-001

# Different payment terms
invoice acme 20 --terms net60

# With PO and service period
invoice acme 20 --po PO-123 --start 2026-01-01 --end 2026-01-31

# Use specific bank account
invoice acme 20 --bank secondary

# JSON output (for AI agents)
invoice acme 20 --json
```

### Agent commands

```bash
# Initialise config from template
invoice init
invoice init --path ~/.config/invoice-maker/

# Validate config
invoice validate
invoice validate --json

# List all clients
invoice list-clients
invoice list-clients --json

# Show client details
invoice show acme
invoice show acme --json
```

### JSON Output

All commands support `--json` for structured output:

```json
{
  "success": true,
  "command": "generate",
  "data": {
    "invoice_number": "INV-2026-001",
    "path": "invoices/INV-2026-001.pdf",
    "client": "Acme Corp",
    "total": 4000.00,
    "currency": "USD"
  }
}
```

## Configuration

See `config.example.yaml` for the full reference. Key sections:

- **company** — your company name, address, registration number, VAT number
- **banks** — one or more bank accounts with sort codes, IBANs, etc.
- **clients** — client presets with default rates, currencies, PO numbers
- **defaults** — global defaults for payment terms and VAT

Config is loaded from (in priority order):
1. `--config` flag
2. `./config.yaml`
3. `~/.config/invoice-maker/config.yaml`

## License

This project is licensed under the [GNU Affero General Public License v3.0](LICENSE).

A commercial license is available for organisations that cannot comply with the AGPL. See [LICENSING.md](LICENSING.md) for details.
