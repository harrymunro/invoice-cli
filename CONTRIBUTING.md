# Contributing to invoice-maker

Thank you for considering contributing! This guide will help you get started.

## Getting Started

1. Fork and clone the repository
2. Install dependencies:
   ```bash
   uv sync --dev
   ```
3. Copy the example config:
   ```bash
   cp config.example.yaml config.yaml
   ```
4. Edit `config.yaml` with test data (use fake details, never real financial data)
5. Run the tests:
   ```bash
   uv run pytest
   ```

## Development Workflow

1. Create a branch from `main`
2. Write tests first (we follow TDD)
3. Implement the feature or fix
4. Ensure all tests pass and coverage is above 80%:
   ```bash
   uv run pytest --cov=src/invoice_maker --cov-report=term-missing
   ```
5. Lint and format your code:
   ```bash
   uv run ruff check .
   uv run ruff format .
   ```
6. Commit using conventional commit messages:
   - `feat: Add new feature`
   - `fix: Fix bug in calculator`
   - `docs: Update README`
   - `test: Add tests for renderer`
   - `refactor: Extract helper function`

## Pull Request Process

1. Ensure CI passes (linting + tests)
2. Fill in the PR template
3. A maintainer will review your PR

## What to Contribute

- Check issues labelled `good first issue` or `help wanted`
- Bug fixes are always welcome
- For new features, please open an issue first to discuss

## Code Standards

- **Immutability**: Use frozen dataclasses. Never mutate existing objects.
- **Small functions**: Under 50 lines each
- **Small files**: Under 400 lines each
- **Type hints**: On all public function signatures
- **Tests**: For all new logic

## Sensitive Data Warning

**NEVER commit real financial data.** This includes:
- Bank account details (sort codes, account numbers, IBANs)
- Company registration or VAT numbers
- Real client names, addresses, or email addresses
- Purchase order numbers

Always use clearly fake placeholder data in tests and examples.
