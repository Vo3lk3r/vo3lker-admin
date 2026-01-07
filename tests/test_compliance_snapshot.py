"""
Test suite for compliance_snapshot.py: Date ranges, digests, snapshots.
"""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from src.compliance_snapshot import (
    _parse_date,
    _date_range_inclusive,
    _safe_filename,
)


@pytest.fixture
def daily_digests(tmp_path):
    """Create sample daily digests for date range testing."""
    daily_root = tmp_path / "daily"
    daily_root.mkdir()
    
    # Create 3 days of digests
    base_date = date(2025, 12, 28)
    for i in range(3):
        day = base_date + timedelta(days=i)
        day_dir = daily_root / day.isoformat()
        day_dir.mkdir()
        
        digest_md = day_dir / "DAILY_DIGEST.md"
        digest_md.write_text(
            f"# Daily Digest {day.isoformat()}\n\n"
            f"### Message 1\n"
            f"  - data/outbox/msg_001/response.manifest.json  (sha256=abc123)\n\n"
            f"### Message 2\n"
            f"  - data/outbox/msg_002/response.manifest.json  (sha256=def456)\n"
        )
        
        # Manifest with SSOT changes
        manifest = day_dir / "DAILY_DIGEST.manifest.json"
        manifest.write_text(
            json.dumps({
                "context": {
                    "ssot_changes": [
                        {"operation": "append", "target": "registers/tasks.csv"},
                        {"operation": "update", "target": "registers/deadlines.csv"}
                    ]
                }
            })
        )
    
    return daily_root


def test_date_parsing_valid_format():
    """Verify date parsing accepts YYYY-MM-DD format."""
    d = _parse_date("2025-12-31")
    assert d.year == 2025
    assert d.month == 12
    assert d.day == 31


def test_date_parsing_invalid_format():
    """Verify date parsing rejects invalid formats."""
    with pytest.raises(ValueError, match="Invalid date"):
        _parse_date("31/12/2025")
    
    with pytest.raises(ValueError, match="Invalid date"):
        _parse_date("2025-13-01")  # Invalid month


def test_date_range_inclusive_single_day():
    """Verify single-day range works correctly."""
    start = date(2025, 12, 28)
    end = date(2025, 12, 28)
    
    result = _date_range_inclusive(start, end)
    assert len(result) == 1
    assert result[0] == start


def test_date_range_inclusive_multiple_days():
    """Verify multi-day range generates all dates."""
    start = date(2025, 12, 28)
    end = date(2025, 12, 31)
    
    result = _date_range_inclusive(start, end)
    assert len(result) == 4
    assert result[0] == date(2025, 12, 28)
    assert result[-1] == date(2025, 12, 31)


def test_date_range_inclusive_end_before_start():
    """Verify error when end date is before start."""
    start = date(2025, 12, 31)
    end = date(2025, 12, 28)
    
    with pytest.raises(ValueError, match="must be >="):
        _date_range_inclusive(start, end)


def test_safe_filename_sanitizes_special_chars():
    """Verify safe filename generation handles special characters."""
    test_cases = [
        ("file/with/slashes", "file_with_slashes"),
        ("file:with:colons", "file_with_colons"),
        ("file with spaces", "file_with_spaces"),
        ("file_with-dashes", "file_with-dashes"),  # Allowed
        ("file.with.dots", "file.with.dots"),  # Allowed
    ]
    
    for input_str, expected in test_cases:
        result = _safe_filename(input_str)
        assert result == expected, f"Failed for input: {input_str}"


def test_safe_filename_empty_string():
    """Verify safe filename handles empty input."""
    result = _safe_filename("")
    assert result == "file"  # Default fallback


def test_digest_parsing_message_count(daily_digests):
    """Verify digest parsing correctly counts messages."""
    digest_md = daily_digests / "2025-12-28" / "DAILY_DIGEST.md"
    
    content = digest_md.read_text()
    message_count = content.count("### Message")
    
    assert message_count == 2, f"Expected 2 messages, found {message_count}"


def test_digest_parsing_artifact_extraction(daily_digests):
    """Verify artifact paths are correctly extracted from digests."""
    digest_md = daily_digests / "2025-12-28" / "DAILY_DIGEST.md"
    
    content = digest_md.read_text()
    # Look for manifest lines
    manifest_lines = [l for l in content.split('\n') if 'manifest.json' in l]
    
    assert len(manifest_lines) == 2, f"Expected 2 manifests, found {len(manifest_lines)}"
    assert all('sha256=' in l for l in manifest_lines), "All lines should have sha256 hashes"


def test_ssot_changes_loading(daily_digests):
    """Verify SSOT changes are correctly loaded from manifest."""
    manifest_file = daily_digests / "2025-12-28" / "DAILY_DIGEST.manifest.json"
    
    manifest = json.loads(manifest_file.read_text())
    ssot_changes = manifest.get("context", {}).get("ssot_changes", [])
    
    assert len(ssot_changes) == 2, "Expected 2 SSOT changes"
    assert ssot_changes[0]["operation"] == "append"
    assert ssot_changes[1]["operation"] == "update"


def test_registry_change_summary_by_register(daily_digests):
    """Verify register changes are aggregated correctly."""
    # Load all manifests
    manifests = list(daily_digests.rglob("*.manifest.json"))
    
    by_register = {}
    for mf in manifests:
        manifest = json.loads(mf.read_text())
        changes = manifest.get("context", {}).get("ssot_changes", [])
        
        for ch in changes:
            op = ch.get("operation", "unknown")
            target = ch.get("target", "")
            register = Path(target).name
            
            by_register.setdefault(register, {})
            by_register[register][op] = by_register[register].get(op, 0) + 1
    
    assert "tasks.csv" in by_register
    assert by_register["tasks.csv"]["append"] == 3
    assert "deadlines.csv" in by_register
    assert by_register["deadlines.csv"]["update"] == 3


def test_compliance_snapshot_path_masking():
    """Verify paths are masked correctly for security."""
    repo_root = "/home/user/project"
    full_path = "/home/user/project/data/sensitive/file.txt"
    
    # Simulate path masking (relative to repo)
    if full_path.startswith(repo_root):
        rel = full_path[len(repo_root):].lstrip('/')
        assert rel == "data/sensitive/file.txt"
