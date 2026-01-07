"""
Test suite for case_pack.py: ZIP creation, manifests, evidence handling.
"""
import json
import tempfile
import zipfile
from pathlib import Path

import pytest

from src.case_pack import build_case_pack, _read_registry_row_by_case_id


@pytest.fixture
def ssot_setup(tmp_path):
    """Create a minimal SSOT structure for case_pack testing."""
    ssot_root = tmp_path / "01_SYSTEM"
    ssot_root.mkdir()
    
    # Registers
    reg_dir = ssot_root / "registers"
    reg_dir.mkdir()
    
    # legal_cases.csv
    legal_cases = reg_dir / "legal_cases.csv"
    legal_cases.write_text(
        "id,authority,aktenzeichen,deadline,doc_type,artifact_path,status\n"
        "TEST-001,Test Authority,2024-001,2025-12-31,letter,,ready\n"
    )
    
    # Schemas
    schema_dir = ssot_root / "schemas"
    schema_dir.mkdir()
    
    legal_schema = schema_dir / "legal_cases.schema.json"
    legal_schema.write_text(
        json.dumps({
            "type": "object",
            "required": ["id", "authority", "aktenzeichen", "deadline", "doc_type"]
        })
    )
    
    return ssot_root


@pytest.fixture
def evidence_files(tmp_path):
    """Create sample evidence files for case packing."""
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    
    # Sample letter
    letter = evidence_dir / "anschreiben.txt"
    letter.write_text("Sehr geehrte Damen und Herren,\n\nHiermit übersende ich...\n")
    
    # Sample attachments
    att_dir = evidence_dir / "attachments"
    att_dir.mkdir()
    (att_dir / "document.pdf").write_bytes(b"%PDF-1.4\n%dummy pdf content")
    (att_dir / "scan.jpg").write_bytes(b"\xFF\xD8\xFF\xE0\n%dummy jpg")
    
    return evidence_dir


def test_case_pack_creates_valid_zip_structure(ssot_setup, evidence_files, tmp_path):
    """Verify case pack creates a properly structured ZIP with required directories."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    result = build_case_pack(
        case_id="TEST-001",
        ssot_root=ssot_setup,
        out_dir=out_dir,
        include_statepack=False,
        pdf=False
    )
    
    # Verify ZIP exists
    assert result.export_zip.exists(), "Export ZIP was not created"
    assert result.export_zip.stat().st_size > 1024, "ZIP is suspiciously small"
    
    # Verify ZIP structure
    with zipfile.ZipFile(result.export_zip, 'r') as zf:
        names = zf.namelist()
        # Should have at least one file in the ZIP
        assert len(names) >= 1, "ZIP contains no files"
        # Should have 01_LETTER and 00_INDEX at minimum
        assert any("01_LETTER" in n for n in names), "Missing 01_LETTER directory"
        assert any("00_INDEX" in n for n in names), "Missing 00_INDEX directory"


def test_case_pack_handles_missing_case_id(ssot_setup, tmp_path):
    """Verify proper error handling for non-existent case ID."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    with pytest.raises(ValueError, match="Case not found"):
        build_case_pack(
            case_id="NONEXISTENT-999",
            ssot_root=ssot_setup,
            out_dir=out_dir
        )


def test_case_pack_includes_evidence_files(ssot_setup, evidence_files, tmp_path):
    """Verify case pack correctly includes evidence files in the package."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    # Update case record with artifact path
    reg_dir = ssot_setup / "registers"
    legal_cases = reg_dir / "legal_cases.csv"
    legal_cases.write_text(
        "id,authority,aktenzeichen,deadline,doc_type,artifact_path,status\n"
        f"TEST-001,Test Authority,2024-001,2025-12-31,letter,{evidence_files},ready\n"
    )
    
    result = build_case_pack(
        case_id="TEST-001",
        ssot_root=ssot_setup,
        out_dir=out_dir
    )
    
    # Verify evidence was packaged
    casepack_root = result.casepack_root
    assert (casepack_root / "02_ATTACHMENTS").exists()
    attachment_files = list((casepack_root / "02_ATTACHMENTS").glob("*"))
    assert len(attachment_files) > 0, "No attachments were packaged"


def test_case_pack_integrity_hashes_valid(ssot_setup, tmp_path):
    """Verify case pack generates correct SHA256 hashes."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    result = build_case_pack(
        case_id="TEST-001",
        ssot_root=ssot_setup,
        out_dir=out_dir
    )
    
    casepack_root = result.casepack_root
    hashes_file = casepack_root / "00_INDEX" / "HASHES.sha256"
    
    assert hashes_file.exists(), "HASHES.sha256 not found"
    
    # Verify hash format (sha256  filepath)
    hashes_content = hashes_file.read_text()
    lines = [l for l in hashes_content.strip().split('\n') if l]
    
    for line in lines:
        parts = line.split()
        assert len(parts) == 2, f"Invalid hash line format: {line}"
        hash_val, path = parts
        assert len(hash_val) == 64, f"Invalid SHA256 hash length: {hash_val}"


def test_registry_row_lookup_by_case_id(ssot_setup):
    """Test case registry lookup functionality."""
    reg_dir = ssot_setup / "registers"
    legal_cases = reg_dir / "legal_cases.csv"
    
    row = _read_registry_row_by_case_id(legal_cases, "TEST-001")
    assert row is not None, "Registry lookup failed"
    assert row["authority"] == "Test Authority"
    assert row["aktenzeichen"] == "2024-001"
    
    # Test missing case
    missing = _read_registry_row_by_case_id(legal_cases, "MISSING-999")
    assert missing is None, "Should return None for missing case"
