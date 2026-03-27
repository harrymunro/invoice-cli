"""Config loading, validation, and model construction.

Supports three config locations in priority order:
1. Explicit --config path
2. ./config.yaml (project-local)
3. ~/.config/invoice-maker/config.yaml (XDG)
"""

from __future__ import annotations

from pathlib import Path

import yaml

from invoice_maker.models import Bank, Client, Company


class ConfigError(Exception):
    """Raised when config is missing, invalid, or incomplete."""


def resolve_config_path(
    *,
    explicit: Path | None = None,
    search_dirs: list[Path] | None = None,
) -> Path:
    """Find the config file, checking explicit path, then search directories.

    Args:
        explicit: An explicit path to a config file (e.g. from --config flag).
        search_dirs: Directories to search for config.yaml. Defaults to
            [cwd, ~/.config/invoice-maker].

    Returns:
        Path to the resolved config file.

    Raises:
        ConfigError: If no config file is found.
    """
    if explicit is not None:
        if not explicit.exists():
            raise ConfigError(f"Config file not found at {explicit}.")
        return explicit

    if search_dirs is None:
        search_dirs = [
            Path.cwd(),
            Path.home() / ".config" / "invoice-maker",
        ]

    for directory in search_dirs:
        candidate = directory / "config.yaml"
        if candidate.exists():
            return candidate

    raise ConfigError("No config.yaml found. Run 'invoice init' to create one.")


def load_config(config_path: Path) -> dict:
    """Load and parse a YAML config file.

    Args:
        config_path: Path to the YAML config file.

    Returns:
        Parsed config as a dictionary.
    """
    with open(config_path) as f:
        return yaml.safe_load(f)


def validate_config(config: dict) -> None:
    """Validate that required sections and fields are present.

    Args:
        config: The parsed config dictionary.

    Raises:
        ConfigError: If required sections or fields are missing.
    """
    if "company" not in config or config["company"] is None:
        raise ConfigError("Missing required section: 'company'")
    if "banks" not in config or not config["banks"]:
        raise ConfigError("Missing required section: 'banks'")
    if "clients" not in config or not config["clients"]:
        raise ConfigError("Missing required section: 'clients'")
    if not config["company"].get("name"):
        raise ConfigError("Missing required field: 'company.name'")


def get_company(config: dict) -> Company:
    """Build a Company model from the config.

    Args:
        config: The parsed config dictionary.

    Returns:
        A Company instance.
    """
    c = config["company"]
    return Company(
        name=c["name"],
        number=c.get("number", ""),
        address=c.get("address", ""),
        email=c.get("email", ""),
        vat=c.get("vat"),
    )


def get_client(config: dict, client_key: str) -> Client:
    """Build a Client model from the config for the given key.

    Args:
        config: The parsed config dictionary.
        client_key: The client identifier (e.g. "acme").

    Returns:
        A Client instance.

    Raises:
        ConfigError: If the client key is not found.
    """
    clients = config.get("clients", {})
    if client_key not in clients:
        available = ", ".join(sorted(clients.keys()))
        raise ConfigError(f"Unknown client '{client_key}'. Available: {available}")

    c = clients[client_key]
    return Client(
        name=c["name"],
        currency=c.get("currency", "GBP"),
        default_rate=float(c.get("default_rate", 0)),
        default_description=c.get("default_description", "Professional Services"),
        address=c.get("address"),
        contact=c.get("contact"),
        email=c.get("email"),
        convert_to=c.get("convert_to"),
        po=c.get("po"),
        bank=c.get("bank"),
        payment_terms=c.get("payment_terms"),
        vat_rate=c.get("vat_rate"),
    )


def get_bank(config: dict, bank_key: str) -> Bank:
    """Build a Bank model from the config for the given key.

    Args:
        config: The parsed config dictionary.
        bank_key: The bank identifier (e.g. "default", "monzo").

    Returns:
        A Bank instance.

    Raises:
        ConfigError: If the bank key is not found.
    """
    banks = config.get("banks", {})
    if bank_key not in banks:
        available = ", ".join(sorted(banks.keys()))
        raise ConfigError(f"Unknown bank '{bank_key}'. Available: {available}")

    b = banks[bank_key]
    return Bank(
        account_name=b.get("account_name", ""),
        bank_name=b.get("bank_name"),
        sort_code=b.get("sort_code"),
        account_number=b.get("account_number"),
        iban=b.get("iban"),
        bic=b.get("bic"),
        bank_address=b.get("bank_address"),
        payment_note=b.get("payment_note"),
    )
