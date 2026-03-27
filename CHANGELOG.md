# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-03-27

### Added
- CLI invoice generator with `invoice generate <client> <quantity>` command
- `invoice init` command to create config from template
- `invoice validate` command to check config correctness
- `invoice list-clients` command to discover available clients
- `invoice show <client>` command to display client details
- `--json` flag on all commands for structured agent-friendly output
- Auto-incrementing invoice numbers with year rollover
- Multi-currency support with FX conversion
- VAT calculation
- Discount support
- Expense line items
- Multiple bank account support
- Purchase order reference support
- Service period date support
- XDG config directory support (`~/.config/invoice-maker/`)
- PDF generation via ReportLab
- AGPL-3.0 license with dual-licensing option
