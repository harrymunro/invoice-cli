"""Tests for auto-incrementing invoice number generation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml

from invoice_maker.numbering import _load_state, _save_state, next_invoice_number


class TestLoadState:
    """Tests for _load_state."""

    def test_missing_file_returns_defaults(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        result = _load_state(state_path)
        assert result == {"year": 0, "sequence": 0}

    def test_loads_existing_state(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        state_path.write_text(yaml.dump({"year": 2026, "sequence": 5}))
        result = _load_state(state_path)
        assert result == {"year": 2026, "sequence": 5}


class TestSaveState:
    """Tests for _save_state."""

    def test_creates_new_file(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        _save_state(state_path, year=2026, sequence=3)
        assert state_path.exists()
        loaded = yaml.safe_load(state_path.read_text())
        assert loaded == {"year": 2026, "sequence": 3}

    def test_overwrites_existing_file(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        _save_state(state_path, year=2025, sequence=10)
        _save_state(state_path, year=2026, sequence=1)
        loaded = yaml.safe_load(state_path.read_text())
        assert loaded == {"year": 2026, "sequence": 1}


class TestNextInvoiceNumber:
    """Tests for next_invoice_number."""

    def test_first_invoice_returns_001(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        now = datetime(2026, 3, 27)
        result = next_invoice_number(state_path=state_path, now=now)
        assert result == "INV-2026-001"

    def test_sequential_numbers_increment(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        now = datetime(2026, 6, 15)
        first = next_invoice_number(state_path=state_path, now=now)
        second = next_invoice_number(state_path=state_path, now=now)
        third = next_invoice_number(state_path=state_path, now=now)
        assert first == "INV-2026-001"
        assert second == "INV-2026-002"
        assert third == "INV-2026-003"

    def test_year_rollover_resets_sequence(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        dec_2026 = datetime(2026, 12, 15)
        jan_2027 = datetime(2027, 1, 5)

        next_invoice_number(state_path=state_path, now=dec_2026)
        next_invoice_number(state_path=state_path, now=dec_2026)
        result = next_invoice_number(state_path=state_path, now=jan_2027)
        assert result == "INV-2027-001"

    def test_state_persisted_to_yaml(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        now = datetime(2026, 3, 27)
        next_invoice_number(state_path=state_path, now=now)
        next_invoice_number(state_path=state_path, now=now)

        persisted = yaml.safe_load(state_path.read_text())
        assert persisted == {"year": 2026, "sequence": 2}

    def test_resumes_from_persisted_state(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        state_path.write_text(yaml.dump({"year": 2026, "sequence": 42}))

        now = datetime(2026, 8, 1)
        result = next_invoice_number(state_path=state_path, now=now)
        assert result == "INV-2026-043"

    def test_zero_pads_to_three_digits(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.yaml"
        state_path.write_text(yaml.dump({"year": 2026, "sequence": 99}))

        now = datetime(2026, 10, 1)
        result = next_invoice_number(state_path=state_path, now=now)
        assert result == "INV-2026-100"
