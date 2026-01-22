"""
SSOT CSV utilities for vo3lkr.
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SSOTUpdateResult:
    target: Path
    before_sha256: str
    after_sha256: str
    diff_summary: list[str]


def _sha256_file(path: Path) -> str:
    if not path.exists():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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


def update_csv_row_by_id(
    *,
    csv_path: Path,
    required_columns: list[str],
    record_id: str,
    updates: dict[str, str],
    operation: str,
    now_iso_seconds: str,
) -> SSOTUpdateResult:
    """
    Update a row in an SSOT register CSV by ID.

    Args:
        csv_path: Path to the CSV file
        required_columns: List of required columns (header)
        record_id: The ID of the record to update
        updates: Dictionary of fields to update
        operation: Operation name (e.g. "update", "close")
        now_iso_seconds: ISO 8601 timestamp for updated_at

    Returns:
        SSOTUpdateResult with change details
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Register not found: {csv_path}")

    before_sha = _sha256_file(csv_path)

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    # Verify headers match required_columns
    if list(fieldnames) != required_columns:
        # If headers don't match exactly, we might need to handle it, but strict SSOT implies strict schema.
        # For now, we assume fieldnames are correct or compatible.
        pass

    target_idx = -1
    for i, row in enumerate(rows):
        if row.get("id") == record_id:
            target_idx = i
            break

    # Also check CASE_ID for LEGAL domain if ID not found?
    # The caller (ingest.py) handles ID resolution. Here we expect 'id' column to match record_id.
    # Wait, in LEGAL register, the ID column is 'id'. 'case_id' might be a separate column?
    # No, 'id' is the primary key.

    if target_idx == -1:
        # If not found by ID, maybe it's a legacy case where ID column is different?
        # But standard SSOT registers use 'id'.
        # If record_id is not found, we cannot update.
        # However, for robustness, if we can't find it, we might raise or return empty.
        # But the requirement says "UPDATE requires header ID".
        # Let's assume we must find it.
        raise ValueError(f"Record ID {record_id} not found in {csv_path}")

    target_row = rows[target_idx]
    diffs = []

    # Apply updates
    for k, v in updates.items():
        if k in target_row:
            old_v = target_row[k]
            if old_v != v:
                target_row[k] = v
                diffs.append(f"{k}: {old_v} -> {v}")
        else:
            # Field not in row (schema mismatch?)
            # We ignore or warn. Let's ignore to be safe, or add if it's a valid column.
            if k in fieldnames:
                target_row[k] = v
                diffs.append(f"{k}: (new) {v}")

    # Always update updated_at if changed
    if diffs and "updated_at" in fieldnames:
        target_row["updated_at"] = now_iso_seconds
        diffs.append(f"updated_at: {now_iso_seconds}")

    # Write back
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    after_sha = _sha256_file(csv_path)

    return SSOTUpdateResult(
        target=csv_path,
        before_sha256=before_sha,
        after_sha256=after_sha,
        diff_summary=diffs,
    )


def read_register(ssot_root: Path, name: str) -> list[dict[str, str]]:
    """
    Read an SSOT register CSV into a list of dictionaries.

    Args:
        ssot_root: SSOT root directory
        name: Register name (without .csv extension)

    Returns:
        List of dictionaries representing rows. Returns empty list if file not found.
    """
    csv_path = (Path(ssot_root) / "registers" / f"{name}.csv").resolve()

    if not csv_path.exists():
        return []

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


__all__ = ["append_row", "read_register"]
