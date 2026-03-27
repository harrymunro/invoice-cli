"""Tests for config loading, validation, and model construction."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from invoice_maker.config import (
    ConfigError,
    get_bank,
    get_client,
    get_company,
    load_config,
    resolve_config_path,
    validate_config,
)
from invoice_maker.models import Bank, Client, Company
from tests.conftest import SAMPLE_CONFIG

# ---------------------------------------------------------------------------
# resolve_config_path
# ---------------------------------------------------------------------------


class TestResolveConfigPath:
    """Tests for resolve_config_path."""

    def test_explicit_path_returns_it(self, sample_config_path: Path) -> None:
        result = resolve_config_path(explicit=sample_config_path)
        assert result == sample_config_path

    def test_explicit_missing_raises(self, tmp_path: Path) -> None:
        missing = tmp_path / "nonexistent.yaml"
        with pytest.raises(ConfigError, match="Config file not found"):
            resolve_config_path(explicit=missing)

    def test_local_config_found(self, sample_config_dir: Path) -> None:
        result = resolve_config_path(search_dirs=[sample_config_dir])
        assert result == sample_config_dir / "config.yaml"

    def test_xdg_config_found(self, tmp_path: Path) -> None:
        xdg_dir = tmp_path / ".config" / "invoice-maker"
        xdg_dir.mkdir(parents=True)
        config_path = xdg_dir / "config.yaml"
        config_path.write_text(yaml.dump(SAMPLE_CONFIG))

        result = resolve_config_path(search_dirs=[tmp_path / "empty", xdg_dir])
        assert result == config_path

    def test_local_takes_priority_over_xdg(self, tmp_path: Path) -> None:
        local_dir = tmp_path / "local"
        local_dir.mkdir()
        (local_dir / "config.yaml").write_text(yaml.dump({"source": "local"}))

        xdg_dir = tmp_path / "xdg"
        xdg_dir.mkdir()
        (xdg_dir / "config.yaml").write_text(yaml.dump({"source": "xdg"}))

        result = resolve_config_path(search_dirs=[local_dir, xdg_dir])
        assert result == local_dir / "config.yaml"

    def test_no_config_raises(self, tmp_path: Path) -> None:
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        with pytest.raises(ConfigError, match="No config.yaml found"):
            resolve_config_path(search_dirs=[empty_dir])


# ---------------------------------------------------------------------------
# load_config
# ---------------------------------------------------------------------------


class TestLoadConfig:
    """Tests for load_config."""

    def test_loads_valid_config(self, sample_config_path: Path) -> None:
        config = load_config(sample_config_path)
        assert isinstance(config, dict)
        assert "company" in config
        assert "banks" in config
        assert "clients" in config

    def test_loads_clients(self, sample_config_path: Path) -> None:
        config = load_config(sample_config_path)
        assert "acme" in config["clients"]
        assert config["clients"]["acme"]["name"] == "Acme Corp"

    def test_loads_company_name(self, sample_config_path: Path) -> None:
        config = load_config(sample_config_path)
        assert config["company"]["name"] == "Test Company Ltd"


# ---------------------------------------------------------------------------
# validate_config
# ---------------------------------------------------------------------------


class TestValidateConfig:
    """Tests for validate_config."""

    def test_valid_config_passes(self) -> None:
        validate_config(SAMPLE_CONFIG)

    def test_missing_company_raises(self) -> None:
        config = {
            "banks": SAMPLE_CONFIG["banks"],
            "clients": SAMPLE_CONFIG["clients"],
        }
        with pytest.raises(ConfigError, match="Missing required section: 'company'"):
            validate_config(config)

    def test_missing_banks_raises(self) -> None:
        config = {
            "company": SAMPLE_CONFIG["company"],
            "clients": SAMPLE_CONFIG["clients"],
        }
        with pytest.raises(ConfigError, match="Missing required section: 'banks'"):
            validate_config(config)

    def test_missing_clients_raises(self) -> None:
        config = {
            "company": SAMPLE_CONFIG["company"],
            "banks": SAMPLE_CONFIG["banks"],
        }
        with pytest.raises(ConfigError, match="Missing required section: 'clients'"):
            validate_config(config)

    def test_missing_company_name_raises(self) -> None:
        config = {
            "company": {"number": "12345678"},
            "banks": SAMPLE_CONFIG["banks"],
            "clients": SAMPLE_CONFIG["clients"],
        }
        with pytest.raises(ConfigError, match="Missing required field: 'company.name'"):
            validate_config(config)

    def test_empty_company_raises(self) -> None:
        config = {
            "company": {},
            "banks": SAMPLE_CONFIG["banks"],
            "clients": SAMPLE_CONFIG["clients"],
        }
        with pytest.raises(ConfigError, match="Missing required field: 'company.name'"):
            validate_config(config)


# ---------------------------------------------------------------------------
# get_company
# ---------------------------------------------------------------------------


class TestGetCompany:
    """Tests for get_company."""

    def test_returns_company_model(self) -> None:
        company = get_company(SAMPLE_CONFIG)
        assert isinstance(company, Company)
        assert company.name == "Test Company Ltd"
        assert company.number == "12345678"
        assert company.address == "123 Test St\nLondon, EC1A 1BB"
        assert company.email == "test@test.com"
        assert company.vat == "123456789"

    def test_company_without_optional_fields(self) -> None:
        config = {
            "company": {"name": "Minimal Co"},
            "banks": {},
            "clients": {},
        }
        company = get_company(config)
        assert company.name == "Minimal Co"
        assert company.number == ""
        assert company.address == ""
        assert company.email == ""
        assert company.vat is None


# ---------------------------------------------------------------------------
# get_client
# ---------------------------------------------------------------------------


class TestGetClient:
    """Tests for get_client."""

    def test_returns_client_model(self) -> None:
        client = get_client(SAMPLE_CONFIG, "acme")
        assert isinstance(client, Client)
        assert client.name == "Acme Corp"
        assert client.currency == "USD"
        assert client.default_rate == 200.0
        assert client.default_description == "Consulting Services"
        assert client.convert_to == "GBP"
        assert client.po == "PO-001"
        assert client.bank == "default"

    def test_unknown_client_raises(self) -> None:
        with pytest.raises(ConfigError, match="Unknown client 'missing'"):
            get_client(SAMPLE_CONFIG, "missing")

    def test_unknown_client_lists_available(self) -> None:
        with pytest.raises(ConfigError, match="Available: acme, local"):
            get_client(SAMPLE_CONFIG, "missing")

    def test_client_with_vat_rate(self) -> None:
        client = get_client(SAMPLE_CONFIG, "local")
        assert client.vat_rate == 20

    def test_client_without_optional_fields(self) -> None:
        client = get_client(SAMPLE_CONFIG, "local")
        assert client.address is None
        assert client.contact is None
        assert client.email is None
        assert client.convert_to is None
        assert client.po is None
        assert client.bank is None
        assert client.payment_terms is None

    def test_client_default_currency(self) -> None:
        config = {
            "clients": {
                "bare": {
                    "name": "Bare Client",
                },
            },
        }
        client = get_client(config, "bare")
        assert client.currency == "GBP"
        assert client.default_rate == 0.0
        assert client.default_description == "Professional Services"


# ---------------------------------------------------------------------------
# get_bank
# ---------------------------------------------------------------------------


class TestGetBank:
    """Tests for get_bank."""

    def test_returns_bank_model(self) -> None:
        bank = get_bank(SAMPLE_CONFIG, "default")
        assert isinstance(bank, Bank)
        assert bank.account_name == "Test Company Ltd"
        assert bank.sort_code == "00-00-00"
        assert bank.account_number == "12345678"

    def test_unknown_bank_raises(self) -> None:
        with pytest.raises(ConfigError, match="Unknown bank 'missing'"):
            get_bank(SAMPLE_CONFIG, "missing")

    def test_unknown_bank_lists_available(self) -> None:
        with pytest.raises(ConfigError, match="Available: default, secondary"):
            get_bank(SAMPLE_CONFIG, "missing")

    def test_bank_with_iban(self) -> None:
        bank = get_bank(SAMPLE_CONFIG, "secondary")
        assert bank.bank_name == "Other Bank"
        assert bank.iban == "GB00 XXXX 0000 0000 0000 00"
        assert bank.bic == "XXXXGB2L"
        assert bank.sort_code is None
        assert bank.account_number is None

    def test_bank_without_optional_fields(self) -> None:
        bank = get_bank(SAMPLE_CONFIG, "default")
        assert bank.bank_name is None
        assert bank.iban is None
        assert bank.bic is None
        assert bank.bank_address is None
        assert bank.payment_note is None
