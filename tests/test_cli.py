"""Tests for the CLI generate command."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from click.testing import CliRunner

from tests.conftest import SAMPLE_CONFIG


def _write_config(tmp_path: Path) -> Path:
    """Write SAMPLE_CONFIG to a temporary config.yaml and return its path."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.dump(SAMPLE_CONFIG))
    return config_path


class TestGenerateBasic:
    """Basic generate command tests."""

    def test_basic_generate_exit_code(self, tmp_path: Path) -> None:
        """Basic generate exits 0 and includes invoice number and client name."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["generate", "acme", "10", "--config", str(config_path)])

        assert result.exit_code == 0, f"Output: {result.output}"
        assert "INV-" in result.output
        assert "Acme Corp" in result.output

    def test_generate_creates_pdf(self, tmp_path: Path) -> None:
        """Generate creates a PDF file and shows 'Saved:' in output."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["generate", "acme", "10", "--config", str(config_path)])

        assert result.exit_code == 0, f"Output: {result.output}"
        assert "Saved:" in result.output

    def test_unknown_client(self, tmp_path: Path) -> None:
        """Unknown client key produces non-zero exit and error message."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["generate", "nonexistent", "10", "--config", str(config_path)]
        )

        assert result.exit_code != 0
        assert "Unknown client" in result.output


class TestGenerateJson:
    """JSON output tests."""

    def test_json_output(self, tmp_path: Path) -> None:
        """--json flag produces valid JSON with success=true and invoice_number."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["generate", "acme", "10", "--json", "--config", str(config_path)]
        )

        assert result.exit_code == 0, f"Output: {result.output}"
        data = json.loads(result.output)
        assert data["success"] is True
        assert "invoice_number" in data["data"]

    def test_rate_override_json(self, tmp_path: Path) -> None:
        """--rate 300 overrides default rate; total = 300 * 10 = 3000."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["generate", "acme", "10", "--rate", "300", "--json", "--config", str(config_path)],
        )

        assert result.exit_code == 0, f"Output: {result.output}"
        data = json.loads(result.output)
        assert data["data"]["rate"] == 300
        assert data["data"]["total"] == 3000.0

    def test_vat_json(self, tmp_path: Path) -> None:
        """--vat 20 applies VAT; subtotal=2000, vat_amount=400, total=2400."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main,
            ["generate", "acme", "10", "--vat", "20", "--json", "--config", str(config_path)],
        )

        assert result.exit_code == 0, f"Output: {result.output}"
        data = json.loads(result.output)
        assert data["data"]["vat_rate"] == 20.0
        assert data["data"]["vat_amount"] == 400.0
        assert data["data"]["total"] == 2400.0


class TestDefaultCommandFallback:
    """Test that the default command fallback works (no 'generate' subcommand)."""

    def test_default_fallback(self, tmp_path: Path) -> None:
        """'invoice acme 10' (without 'generate') works via DefaultGroup."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["acme", "10", "--config", str(config_path)])

        assert result.exit_code == 0, f"Output: {result.output}"
        assert "INV-" in result.output
        assert "Acme Corp" in result.output
