"""Tests to increase coverage for src/ssot_csv.py."""
import csv
import json

import pytest

from src.ssot_csv import (
    SSOTUpdateResult,
    _sha256_file,
    append_row,
    read_register,
    update_csv_row_by_id,
)


# ── _sha256_file ────────────────────────────────────────────────────────────

def test_sha256_file_returns_hex(tmp_path):
    f = tmp_path / "data.bin"
    f.write_bytes(b"hello world")
    result = _sha256_file(f)
    assert len(result) == 64
    assert all(c in "0123456789abcdef" for c in result)


def test_sha256_file_missing_returns_empty(tmp_path):
    result = _sha256_file(tmp_path / "nonexistent.txt")
    assert result == ""


def test_sha256_file_large_content(tmp_path):
    f = tmp_path / "big.bin"
    f.write_bytes(b"x" * (2 * 1024 * 1024))  # 2 MB – triggers chunking
    result = _sha256_file(f)
    assert len(result) == 64


# ── append_row ───────────────────────────────────────────────────────────────

def test_append_row_creates_file(tmp_path):
    (tmp_path / "registers").mkdir()
    append_row(ssot_root=tmp_path, name="test_reg", row_dict={"id": "1", "val": "a"})
    csv_path = tmp_path / "registers" / "test_reg.csv"
    assert csv_path.exists()
    rows = list(csv.DictReader(csv_path.open()))
    assert rows[0]["id"] == "1"


def test_append_row_appends_to_existing(tmp_path):
    reg_dir = tmp_path / "registers"
    reg_dir.mkdir()
    csv_path = reg_dir / "test_reg.csv"
    csv_path.write_text("id,val\nrow1,a\n", encoding="utf-8")

    append_row(ssot_root=tmp_path, name="test_reg", row_dict={"id": "row2", "val": "b"})

    rows = list(csv.DictReader(csv_path.open()))
    assert len(rows) == 2
    assert rows[1]["id"] == "row2"


# ── read_register ─────────────────────────────────────────────────────────────

def test_read_register_returns_empty_if_missing(tmp_path):
    (tmp_path / "registers").mkdir()
    result = read_register(tmp_path, "noexist")
    assert result == []


def test_read_register_returns_rows(tmp_path):
    reg_dir = tmp_path / "registers"
    reg_dir.mkdir()
    (reg_dir / "myregister.csv").write_text("id,name\n1,Alice\n2,Bob\n", encoding="utf-8")
    result = read_register(tmp_path, "myregister")
    assert len(result) == 2
    assert result[0]["name"] == "Alice"


# ── update_csv_row_by_id ──────────────────────────────────────────────────────

def _make_csv(tmp_path, filename, content):
    p = tmp_path / filename
    p.write_text(content, encoding="utf-8")
    return p


def test_update_csv_row_raises_if_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        update_csv_row_by_id(
            csv_path=tmp_path / "nofile.csv",
            required_columns=["id", "status"],
            record_id="X",
            updates={"status": "closed"},
            operation="close",
            now_iso_seconds="2025-01-01T00:00:00",
        )


def test_update_csv_row_raises_if_id_not_found(tmp_path):
    p = _make_csv(tmp_path, "reg.csv", "id,status\nROW1,open\n")
    with pytest.raises(ValueError, match="not found"):
        update_csv_row_by_id(
            csv_path=p,
            required_columns=["id", "status"],
            record_id="MISSING",
            updates={"status": "closed"},
            operation="close",
            now_iso_seconds="2025-01-01T00:00:00",
        )


def test_update_csv_row_updates_existing(tmp_path):
    p = _make_csv(tmp_path, "reg.csv", "id,status,updated_at\nROW1,open,2025-01-01T00:00:00\n")
    result = update_csv_row_by_id(
        csv_path=p,
        required_columns=["id", "status", "updated_at"],
        record_id="ROW1",
        updates={"status": "closed"},
        operation="close",
        now_iso_seconds="2025-06-01T00:00:00",
    )
    assert isinstance(result, SSOTUpdateResult)
    assert result.before_sha256 != result.after_sha256
    assert any("status" in d for d in result.diff_summary)
    assert any("updated_at" in d for d in result.diff_summary)

    rows = list(csv.DictReader(p.open()))
    assert rows[0]["status"] == "closed"


def test_update_csv_row_no_diff_when_same_value(tmp_path):
    p = _make_csv(tmp_path, "reg.csv", "id,status\nROW1,open\n")
    result = update_csv_row_by_id(
        csv_path=p,
        required_columns=["id", "status"],
        record_id="ROW1",
        updates={"status": "open"},  # same value → no diff
        operation="update",
        now_iso_seconds="2025-06-01T00:00:00",
    )
    assert result.diff_summary == []


def test_update_csv_row_adds_new_field_if_in_fieldnames(tmp_path):
    p = _make_csv(tmp_path, "reg.csv", "id,status,extra\nROW1,open,\n")
    result = update_csv_row_by_id(
        csv_path=p,
        required_columns=["id", "status", "extra"],
        record_id="ROW1",
        updates={"extra": "newval"},
        operation="update",
        now_iso_seconds="2025-06-01T00:00:00",
    )
    assert any("extra" in d for d in result.diff_summary)
