"""Tests to increase coverage for src/ingest.py helper functions."""
import json
import os
from pathlib import Path

import pytest

from src.ingest import (
    _get_header_value,
    _is_hex_sha256,
    _now_iso_seconds,
    _parse_tag_kv,
    _processed_marker_path,
    _read_processed_marker,
    _register_path_for_domain,
    _render_legal_email_de,
    _require_record_id_for_action,
    _resolve_ssot_root,
    _sha256_file,
    _sha256_text,
    _updates_from_header_for_domain,
    _write_processed_marker,
)


# ── _sha256_text ──────────────────────────────────────────────────────────────

def test_sha256_text_returns_64_hex():
    result = _sha256_text("hello")
    assert len(result) == 64
    assert all(c in "0123456789abcdef" for c in result)


def test_sha256_text_empty():
    result = _sha256_text("")
    assert len(result) == 64


# ── _sha256_file ──────────────────────────────────────────────────────────────

def test_sha256_file_reads_file(tmp_path):
    f = tmp_path / "test.bin"
    f.write_bytes(b"abc")
    result = _sha256_file(f)
    assert len(result) == 64


def test_sha256_file_large(tmp_path):
    f = tmp_path / "big.bin"
    f.write_bytes(b"y" * (2 * 1024 * 1024))
    result = _sha256_file(f)
    assert len(result) == 64


# ── _is_hex_sha256 ────────────────────────────────────────────────────────────

def test_is_hex_sha256_valid():
    good = "a" * 64
    assert _is_hex_sha256(good) is True


def test_is_hex_sha256_wrong_length():
    assert _is_hex_sha256("abc") is False


def test_is_hex_sha256_non_hex():
    assert _is_hex_sha256("z" * 64) is False


def test_is_hex_sha256_non_string():
    assert _is_hex_sha256(123) is False


# ── _processed_marker_path ────────────────────────────────────────────────────

def test_processed_marker_path(tmp_path):
    result = _processed_marker_path(tmp_path / "outbox")
    assert result.name == ".processed.json"


# ── _read_processed_marker ────────────────────────────────────────────────────

def test_read_processed_marker_missing(tmp_path):
    result = _read_processed_marker(tmp_path / "nosuchfile.json")
    assert result is None


def test_read_processed_marker_valid(tmp_path):
    p = tmp_path / "marker.json"
    p.write_text('{"processed_at": "2025-01-01"}', encoding="utf-8")
    result = _read_processed_marker(p)
    assert result["processed_at"] == "2025-01-01"


def test_read_processed_marker_corrupt(tmp_path):
    p = tmp_path / "marker.json"
    p.write_text("not json", encoding="utf-8")
    result = _read_processed_marker(p)
    assert result is None


# ── _write_processed_marker ───────────────────────────────────────────────────

def test_write_processed_marker(tmp_path):
    p = tmp_path / "sub" / "marker.json"
    _write_processed_marker(p, {"key": "value"})
    assert p.exists()
    data = json.loads(p.read_text())
    assert data["key"] == "value"


# ── _resolve_ssot_root ────────────────────────────────────────────────────────

def test_resolve_ssot_root_explicit_absolute(tmp_path):
    explicit = tmp_path / "custom_ssot"
    explicit.mkdir()
    result = _resolve_ssot_root(tmp_path, str(explicit))
    assert result == explicit.resolve()


def test_resolve_ssot_root_explicit_relative(tmp_path):
    (tmp_path / "mydir").mkdir()
    result = _resolve_ssot_root(tmp_path, "mydir")
    assert result == (tmp_path / "mydir").resolve()


def test_resolve_ssot_root_local_01_system(tmp_path):
    (tmp_path / "01_SYSTEM").mkdir()
    result = _resolve_ssot_root(tmp_path, None)
    assert result == (tmp_path / "01_SYSTEM").resolve()


def test_resolve_ssot_root_env_home(tmp_path, monkeypatch):
    home = tmp_path / "vo3home"
    (home / "01_SYSTEM").mkdir(parents=True)
    monkeypatch.setenv("VO3LK3R_HOME", str(home))
    # Use a project_root that has no 01_SYSTEM
    project = tmp_path / "proj"
    project.mkdir()
    result = _resolve_ssot_root(project, None)
    assert result == (home / "01_SYSTEM").resolve()


def test_resolve_ssot_root_fallback(tmp_path, monkeypatch):
    monkeypatch.delenv("VO3LK3R_HOME", raising=False)
    project = tmp_path / "proj"
    project.mkdir()
    result = _resolve_ssot_root(project, None)
    # Always returns a path ending in 01_SYSTEM
    assert result.name == "01_SYSTEM"


# ── _get_header_value ─────────────────────────────────────────────────────────

def test_get_header_value_direct_key():
    assert _get_header_value({"TITLE": "Hello"}, "TITLE") == "Hello"


def test_get_header_value_alias():
    assert _get_header_value({"DOCTYPE": "letter"}, "DOC_TYPE", "DOCTYPE") == "letter"


def test_get_header_value_missing_returns_empty():
    assert _get_header_value({}, "MISSING") == ""


# ── _parse_tag_kv ─────────────────────────────────────────────────────────────

def test_parse_tag_kv_key_value():
    result = _parse_tag_kv(("ACTION=NEW", "LEGAL"))
    assert result["ACTION"] == "NEW"
    assert result["LEGAL"] == "true"


def test_parse_tag_kv_empty():
    result = _parse_tag_kv(())
    assert result == {}


# ── _now_iso_seconds ──────────────────────────────────────────────────────────

def test_now_iso_seconds_format():
    result = _now_iso_seconds()
    assert "T" in result
    assert len(result) >= 19


# ── _require_record_id_for_action ─────────────────────────────────────────────

def test_require_record_id_not_required():
    result = _require_record_id_for_action(domain="LEGAL", action="NEW", header={"ID": "foo"})
    assert result == ""


def test_require_record_id_update_with_id():
    result = _require_record_id_for_action(domain="LEGAL", action="UPDATE", header={"ID": "case123"})
    assert result == "case123"


def test_require_record_id_update_legal_case_id():
    result = _require_record_id_for_action(domain="LEGAL", action="UPDATE", header={"CASE_ID": "case456"})
    assert result == "case456"


def test_require_record_id_close_missing_raises():
    with pytest.raises(ValueError, match="UPDATE requires header ID"):
        _require_record_id_for_action(domain="LEGAL", action="UPDATE", header={})


def test_require_record_id_close_non_legal_missing_raises():
    with pytest.raises(ValueError):
        _require_record_id_for_action(domain="CONTENT", action="CLOSE", header={})


# ── _register_path_for_domain ─────────────────────────────────────────────────

def test_register_path_for_domain_legal(tmp_path):
    (tmp_path / "registers").mkdir()
    path = _register_path_for_domain(ssot_root=tmp_path, domain="LEGAL")
    assert path.name == "legal_cases.csv"


def test_register_path_for_domain_content(tmp_path):
    (tmp_path / "registers").mkdir()
    path = _register_path_for_domain(ssot_root=tmp_path, domain="CONTENT")
    assert path.name == "content_queue.csv"


def test_register_path_for_domain_unknown_raises(tmp_path):
    (tmp_path / "registers").mkdir()
    with pytest.raises(ValueError, match="Unknown domain"):
        _register_path_for_domain(ssot_root=tmp_path, domain="UNKNOWN")


# ── _render_legal_email_de ────────────────────────────────────────────────────

def test_render_legal_email_basic():
    header = {
        "TITLE": "Nachreichung Unterlagen",
        "AUTHORITY": "Jobcenter Muster",
        "AKTENZEICHEN": "AZ-2025-001",
        "DOC_TYPE": "letter",
        "DEADLINE": "2025-06-30",
    }
    body = "Ich reiche hiermit die Unterlagen nach."
    result = _render_legal_email_de(header=header, body=body, attachments=["doc1.pdf", "doc2.pdf"])
    assert "Jobcenter Muster" in result
    assert "AZ-2025-001" in result
    assert "doc1.pdf" in result
    assert "Mit freundlichen Grüßen" in result


def test_render_legal_email_no_attachments():
    header = {"AUTHORITY": "Amt", "TITLE": "Test"}
    result = _render_legal_email_de(header=header, body="body text", attachments=[])
    assert "bitte Unterlagen als Anhang" in result


def test_render_legal_email_skips_system_prompt():
    header = {"AUTHORITY": "Amt"}
    body = "Bitte erstelle einen Antrag..."
    result = _render_legal_email_de(header=header, body=body, attachments=[])
    assert "Bitte erstelle" not in result


def test_render_legal_email_unknown_aktenzeichen():
    header = {"AUTHORITY": "Amt", "AKTENZEICHEN": "unbekannt"}
    result = _render_legal_email_de(header=header, body="", attachments=[])
    assert "unbekannt" not in result.lower() or "Aktenzeichen" not in result


# ── _updates_from_header_for_domain ──────────────────────────────────────────

def test_updates_from_header_legal():
    header = {"TITLE": "My Case", "PRIORITY": "high", "DEADLINE": "2025-12-31", "AUTHORITY": "Finanzamt",
              "AKTENZEICHEN": "FA-001", "DOC_TYPE": "brief"}
    updates = _updates_from_header_for_domain(domain="LEGAL", header=header, subject="Subj")
    assert updates["title"] == "My Case"
    assert updates["priority"] == "high"
    assert updates["deadline"] == "2025-12-31"
    assert updates["authority"] == "Finanzamt"


def test_updates_from_header_content():
    header = {"TITLE": "My Video", "PLATFORM": "youtube", "FORMAT": "short", "PRIORITY": "low"}
    updates = _updates_from_header_for_domain(domain="CONTENT", header=header, subject="Subj")
    assert updates["title"] == "My Video"
    assert updates["platform"] == "youtube"


def test_updates_from_header_product():
    header = {"NAME": "MyProduct", "VERSION": "1.2.3", "PRICE": "9.99", "MARKET": "EU"}
    updates = _updates_from_header_for_domain(domain="PRODUCT", header=header, subject="")
    assert updates["title"] == "MyProduct"
    assert updates["version"] == "1.2.3"
    assert updates["market"] == "EU"


def test_updates_from_header_aff():
    header = {"TITLE": "AffDeal", "NETWORK": "digistore", "OFFER": "prod123",
              "URL": "https://example.com", "TRACKING_ID": "TRK001", "DISCLOSURE": "werbung"}
    updates = _updates_from_header_for_domain(domain="AFF", header=header, subject="")
    assert updates["network"] == "digistore"
    assert updates["tracking_id"] == "TRK001"


def test_updates_from_header_empty():
    updates = _updates_from_header_for_domain(domain="LEGAL", header={}, subject="")
    assert updates == {}
