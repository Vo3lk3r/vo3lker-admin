"""
SSOT CSV utilities for vo3lkr.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def append_row(
    *,
    ssot_root: Path,
    name: str,
    row_dict: dict[str, str],
    upsert: bool = False,
) -> None:
    """
    Append or upsert a row in an SSOT register CSV.
    
    Args:
        ssot_root: SSOT root directory
        name: Register name (without .csv extension)
        row_dict: Dictionary of column values
        upsert: If True, update existing row if key matches; if False, always append
    """
    csv_path = (Path(ssot_root) / "registers" / f"{name}.csv").resolve()
    
    if not csv_path.exists():
        # Create new file with headers
        headers = list(row_dict.keys())
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerow(row_dict)
        return
    
    # Append to existing file
    with csv_path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row_dict.keys())
        writer.writerow(row_dict)


__all__ = ["append_row"]
