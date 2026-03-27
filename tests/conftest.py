"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

SAMPLE_CONFIG = {
    "company": {
        "name": "Test Company Ltd",
        "number": "12345678",
        "address": "123 Test St\nLondon, EC1A 1BB",
        "email": "test@test.com",
        "vat": "123456789",
    },
    "banks": {
        "default": {
            "account_name": "Test Company Ltd",
            "sort_code": "00-00-00",
            "account_number": "12345678",
        },
        "secondary": {
            "account_name": "Test Company Ltd",
            "bank_name": "Other Bank",
            "iban": "GB00 XXXX 0000 0000 0000 00",
            "bic": "XXXXGB2L",
        },
    },
    "clients": {
        "acme": {
            "name": "Acme Corp",
            "currency": "USD",
            "default_rate": 200,
            "default_description": "Consulting Services",
            "convert_to": "GBP",
            "po": "PO-001",
            "bank": "default",
        },
        "local": {
            "name": "Local Ltd",
            "currency": "GBP",
            "default_rate": 500,
            "default_description": "Professional Services",
            "vat_rate": 20,
        },
    },
    "defaults": {
        "payment_terms": "net30",
        "vat_rate": 0,
    },
}


@pytest.fixture
def sample_config_path(tmp_path: Path) -> Path:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.dump(SAMPLE_CONFIG))
    return config_path


@pytest.fixture
def sample_config_dir(tmp_path: Path) -> Path:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.dump(SAMPLE_CONFIG))
    return tmp_path
