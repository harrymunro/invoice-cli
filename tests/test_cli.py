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


class TestInitCommand:
    """Tests for the init command."""

    def test_init_creates_config(self, tmp_path: Path) -> None:
        """init copies config.example.yaml to the target directory."""
        from invoice_maker.cli import main

        runner = CliRunner()
        result = runner.invoke(main, ["init", "--path", str(tmp_path)], catch_exceptions=False)
        assert result.exit_code == 0
        assert (tmp_path / "config.yaml").exists()

    def test_init_does_not_overwrite(self, tmp_path: Path) -> None:
        """init refuses to overwrite an existing config.yaml."""
        from invoice_maker.cli import main

        (tmp_path / "config.yaml").write_text("existing: true")
        runner = CliRunner()
        result = runner.invoke(main, ["init", "--path", str(tmp_path)])
        assert result.exit_code != 0
        assert "already exists" in result.output


class TestValidateCommand:
    """Tests for the validate command."""

    def test_valid_config(self, tmp_path: Path) -> None:
        """validate reports a valid config file."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["validate", "--config", str(config_path)], catch_exceptions=False
        )
        assert result.exit_code == 0
        assert "valid" in result.output.lower()

    def test_valid_config_json(self, tmp_path: Path) -> None:
        """validate --json outputs structured JSON with success=true."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["validate", "--config", str(config_path), "--json"], catch_exceptions=False
        )
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["data"]["valid"] is True

    def test_invalid_config(self, tmp_path: Path) -> None:
        """validate exits non-zero for an invalid config."""
        from invoice_maker.cli import main

        config_path = tmp_path / "config.yaml"
        config_path.write_text(yaml.dump({"banks": {}}))
        runner = CliRunner()
        result = runner.invoke(main, ["validate", "--config", str(config_path)])
        assert result.exit_code != 0


class TestListClientsCommand:
    """Tests for the list-clients command."""

    def test_list_clients(self, tmp_path: Path) -> None:
        """list-clients shows all configured client keys."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["list-clients", "--config", str(config_path)], catch_exceptions=False
        )
        assert result.exit_code == 0
        assert "acme" in result.output
        assert "local" in result.output

    def test_list_clients_json(self, tmp_path: Path) -> None:
        """list-clients --json outputs structured JSON with client data."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["list-clients", "--config", str(config_path), "--json"], catch_exceptions=False
        )
        data = json.loads(result.output)
        assert data["success"] is True
        assert any(c["key"] == "acme" for c in data["data"]["clients"])


class TestShowCommand:
    """Tests for the show command."""

    def test_show_client(self, tmp_path: Path) -> None:
        """show displays client details in human-readable format."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["show", "acme", "--config", str(config_path)], catch_exceptions=False
        )
        assert result.exit_code == 0
        assert "Acme Corp" in result.output
        assert "USD" in result.output

    def test_show_client_json(self, tmp_path: Path) -> None:
        """show --json outputs structured JSON with client data."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(
            main, ["show", "acme", "--config", str(config_path), "--json"], catch_exceptions=False
        )
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["data"]["name"] == "Acme Corp"

    def test_show_unknown_client(self, tmp_path: Path) -> None:
        """show with an unknown client key exits non-zero."""
        from invoice_maker.cli import main

        config_path = _write_config(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["show", "unknown", "--config", str(config_path)])
        assert result.exit_code != 0
