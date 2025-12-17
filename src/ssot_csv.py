from __future__ import annotations

import csv
import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file_bytes(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


@dataclass(frozen=True)
class SsotUpdateResult:
    target: Path
    record_id: str
    before_sha256: str
    after_sha256: str
    diff_summary: list[str]


def update_csv_row_by_id(
    *,
    csv_path: Path,
    required_columns: list[str],
    record_id: str,
    updates: dict[str, str],
    operation: str,
    now_iso_seconds: str,
) -> SsotUpdateResult:
    """Atomically update a CSV row by id.

    - Preserves header order.
    - Validates header matches required_columns exactly.
    - Updates updated_at always.
    - For operation=close: forces status=closed.
    - For operation=update: keeps status unless updates includes 'status'.
    """

    if operation not in {"update", "close"}:
        raise ValueError(f"operation must be update|close, got: {operation}")

    csv_path = csv_path.resolve()
    if not csv_path.exists():
        raise FileNotFoundError(f"Registry does not exist (required for {operation}): {csv_path}")

    before_bytes = csv_path.read_bytes()
    before_sha = sha256_bytes(before_bytes)

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    expected = list(required_columns)
    if fieldnames != expected:
        raise ValueError(
            f"Registry header mismatch for {csv_path}. Expected {expected} but found {fieldnames}."
        )

    idx = None
    for i, r in enumerate(rows):
        if (r.get("id") or "") == record_id:
            idx = i
            break

    if idx is None:
        raise ValueError(f"Record id '{record_id}' not found in: {csv_path}")

    old = dict(rows[idx])
    new = dict(rows[idx])

    # Always update timestamp.
    new["updated_at"] = now_iso_seconds

    # Status rules.
    if operation == "close":
        new["status"] = "closed"
    elif operation == "update":
        if "status" in updates and str(updates.get("status") or "").strip():
            new["status"] = str(updates.get("status") or "").strip()

    # Apply provided updates for known columns only.
    for k, v in updates.items():
        if k not in fieldnames:
            continue
        if k in {"id", "created_at", "updated_at"}:
            continue
        if k == "status" and operation == "close":
            continue
        if v is None:
            continue
        vv = str(v)
        if not vv.strip():
            continue
        new[k] = vv

    diff = [k for k in fieldnames if (old.get(k) or "") != (new.get(k) or "")]

    rows[idx] = new

    tmp = csv_path.with_suffix(csv_path.suffix + f".tmp.{uuid.uuid4().hex}")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) or "") for k in fieldnames})

    # Quick post-write validation.
    with tmp.open("r", newline="", encoding="utf-8") as f:
        verify = csv.DictReader(f)
        if list(verify.fieldnames or []) != fieldnames:
            raise ValueError(f"Post-write header mismatch for temp file: {tmp}")

    tmp.replace(csv_path)

    after_sha = sha256_file_bytes(csv_path)
    return SsotUpdateResult(
        target=csv_path,
        record_id=record_id,
        before_sha256=before_sha,
        after_sha256=after_sha,
        diff_summary=diff,
    )
