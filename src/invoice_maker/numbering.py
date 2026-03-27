"""Auto-incrementing invoice number generation with state persistence."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml

_DEFAULT_STATE = {"year": 0, "sequence": 0}


def _load_state(state_path: Path) -> dict[str, int]:
    """Load numbering state from file. Returns defaults if file doesn't exist."""
    if not state_path.exists():
        return {**_DEFAULT_STATE}
    with open(state_path) as f:
        return yaml.safe_load(f)


def _save_state(state_path: Path, *, year: int, sequence: int) -> None:
    """Save numbering state to file."""
    with open(state_path, "w") as f:
        yaml.dump({"year": year, "sequence": sequence}, f)


def next_invoice_number(
    *,
    state_path: Path,
    now: datetime | None = None,
) -> str:
    """Generate the next invoice number and update state.

    Format: INV-{YEAR}-{SEQ:03d}
    Sequence resets when the year changes.
    """
    if now is None:
        now = datetime.now()

    state = _load_state(state_path)
    current_year = now.year

    sequence = 1 if state["year"] != current_year else state["sequence"] + 1

    _save_state(state_path, year=current_year, sequence=sequence)

    return f"INV-{current_year}-{sequence:03d}"
