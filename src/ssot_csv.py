from __future__ import annotations

import csv
import hashlib
import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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


def _infer_pk_field(fieldnames: list[str]) -> str:
    for name in fieldnames:
        if name.endswith("_id"):
            return name
    return "id"


def _write_csv_atomic(*, target: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    tmp = target.with_suffix(target.suffix + f".tmp.{uuid.uuid4().hex}")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) or "") for k in fieldnames})

    with tmp.open("r", encoding="utf-8", newline="") as f:
        verify = csv.DictReader(f)
        if list(verify.fieldnames or []) != fieldnames:
            raise ValueError(f"Post-write header mismatch for temp file: {tmp}")

    tmp.replace(target)


def ensure_register(*, ssot_root: Path, name: str, header_list: list[str]) -> Path:
    """Ensure a header-only CSV register exists under <ssot_root>/registers.

    Never touches repo-tracked SSOT; caller must pass an explicit ssot_root.
    """

    ssot_root = Path(ssot_root).resolve()
    stem = Path(name).stem
    csv_path = (ssot_root / "registers" / f"{stem}.csv").resolve()
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    expected = list(header_list)
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, [])
        if header != expected:
            raise ValueError(f"Registry header mismatch for {csv_path}. Expected {expected} but found {header}.")
        return csv_path

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        f.write(",".join(expected) + "\n")
    return csv_path


def read_csv(*, ssot_root: Path, name: str) -> list[dict[str, str]]:
    ssot_root = Path(ssot_root).resolve()
    stem = Path(name).stem
    csv_path = (ssot_root / "registers" / f"{stem}.csv").resolve()
    print(f"DEBUG [ssot_csv]: Attempting to read registry from {csv_path}")
    if not csv_path.exists():
        print(f"DEBUG [ssot_csv]: Registry not found at {csv_path}")
        raise FileNotFoundError(f"Registry not found: {csv_path}")
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        data = [dict(r) for r in reader]
        print(f"DEBUG [ssot_csv]: Read {len(data)} rows from {csv_path}")
        return data


def append_row(
    *,
    ssot_root: Path,
    name: str,
    row_dict: dict[str, Any],
    upsert: bool = False,
) -> tuple[Path, str, bool]:
    """Append a row to a SSOT CSV register.

    Rules:
    - Dedupes by primary key (first column ending with _id, else 'id').
    - If duplicate exists: skip unless upsert=True.
    - Always writes UTF-8, LF newlines.
    """

    ssot_root = Path(ssot_root).resolve()
    stem = Path(name).stem
    csv_path = (ssot_root / "registers" / f"{stem}.csv").resolve()
    if not csv_path.exists():
        # Auto-create if missing (Phase 111: Self-healing SSOT)
        fieldnames = list(row_dict.keys())
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            f.write(",".join(fieldnames) + "\n")

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    if not fieldnames:
        raise ValueError(f"Registry has empty header: {csv_path}")

    pk_field = _infer_pk_field(fieldnames)
    pk_value = str(row_dict.get(pk_field) or "").strip()
    if not pk_value:
        raise ValueError(f"Row missing primary key '{pk_field}'")

    normalized: dict[str, str] = {}
    for k in fieldnames:
        v = row_dict.get(k, "")
        normalized[k] = "" if v is None else str(v)

    if set(normalized.keys()) != set(fieldnames):
        raise ValueError(f"Row keys mismatch for {csv_path}. Expected {fieldnames}.")

    existing_idx = None
    for i, r in enumerate(rows):
        if str(r.get(pk_field) or "").strip() == pk_value:
            existing_idx = i
            break

    if existing_idx is not None:
        if not upsert:
            return csv_path, pk_value, False
        rows[existing_idx] = {k: (normalized.get(k) or "") for k in fieldnames}
        _write_csv_atomic(target=csv_path, fieldnames=fieldnames, rows=rows)
        return csv_path, pk_value, True

    rows.append({k: (normalized.get(k) or "") for k in fieldnames})
    _write_csv_atomic(target=csv_path, fieldnames=fieldnames, rows=rows)
    return csv_path, pk_value, True


def update_row_by_pk(
    *,
    ssot_root: Path,
    name: str,
    pk_value: str,
    updates: dict[str, Any],
) -> tuple[Path, bool]:
    ssot_root = Path(ssot_root).resolve()
    stem = Path(name).stem
    csv_path = (ssot_root / "registers" / f"{stem}.csv").resolve()
    if not csv_path.exists():
        raise FileNotFoundError(f"Registry not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    if not fieldnames:
        raise ValueError(f"Registry has empty header: {csv_path}")

    pk_field = _infer_pk_field(fieldnames)
    pk_value = str(pk_value).strip()
    if not pk_value:
        raise ValueError("pk_value must be non-empty")

    idx = None
    for i, r in enumerate(rows):
        if str(r.get(pk_field) or "").strip() == pk_value:
            idx = i
            break
    if idx is None:
        return csv_path, False

    new = dict(rows[idx])
    for k, v in updates.items():
        if k not in fieldnames:
            continue
        if k == pk_field:
            continue
        new[k] = "" if v is None else str(v)

    rows[idx] = new
    _write_csv_atomic(target=csv_path, fieldnames=fieldnames, rows=rows)
    return csv_path, True


def read_schema_required(*, schema_path: Path) -> list[str]:
    payload = json.loads(schema_path.read_text(encoding="utf-8"))
    required = payload.get("required")
    if not isinstance(required, list) or not all(isinstance(x, str) for x in required):
        raise ValueError(f"Schema 'required' must be a list of strings: {schema_path}")
    return [str(x) for x in required]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def update_csv_row_by_id(
    *,
    csv_path: Path,
    required_columns: list[str],
    record_id: str,
    updates: dict[str, str],
    operation: str,
    now_iso_seconds: str,
    pk_field: str = "id",
) -> SSOTUpdateResult:
    """Atomically update a CSV row by id.

    Used by legacy integrations and legal ingest.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Register not found: {csv_path}")

    before_sha = _sha256_file(csv_path)

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    expected = list(required_columns)
    if fieldnames != expected:
        raise ValueError(f"Registry header mismatch for {csv_path}. Expected {expected} but found {fieldnames}.")

    pk_field = str(pk_field or "id").strip() or "id"

    idx = None
    for i, r in enumerate(rows):
        if (r.get(pk_field) or "") == record_id:
            idx = i
            break

    if idx is None:
        raise ValueError(f"Record ID {record_id} not found in {csv_path}")

    target_row = rows[idx]
    diffs = []
    for k, v in updates.items():
        if k in target_row:
            old_v = target_row[k]
            if str(old_v) != str(v):
                target_row[k] = str(v)
                diffs.append(f"{k}: {old_v} -> {v}")

    if diffs and "updated_at" in fieldnames:
        target_row["updated_at"] = now_iso_seconds
        diffs.append(f"updated_at: {now_iso_seconds}")

    if not diffs:
        return SSOTUpdateResult(
            target=csv_path,
            before_sha256=before_sha,
            after_sha256=before_sha,
            diff_summary=[],
        )

    tmp = csv_path.with_suffix(csv_path.suffix + f".tmp.{uuid.uuid4().hex}")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (r.get(k) or "") for k in fieldnames})

    tmp.replace(csv_path)
    after_sha = _sha256_file(csv_path)

    return SSOTUpdateResult(
        target=csv_path,
        before_sha256=before_sha,
        after_sha256=after_sha,
        diff_summary=diffs,
    )


def read_register(ssot_root: Path, name: str) -> list[dict[str, str]]:
    """Legacy compatibility helper."""
    return read_csv(ssot_root=ssot_root, name=name)


__all__ = [
    "append_row",
    "read_register",
    "ensure_register",
    "read_csv",
    "update_row_by_pk",
    "read_schema_required",
    "sha256_bytes",
    "update_csv_row_by_id",
]
