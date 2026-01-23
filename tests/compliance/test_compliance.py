from datetime import date
from unittest.mock import patch

import pytest

from src.compliance_snapshot import _compute_hashes, _date_range_inclusive, _parse_date, build_parser


def test_parse_date_valid():
    """Test _parse_date with valid string."""
    d = _parse_date("2023-01-01")
    assert d == date(2023, 1, 1)


def test_parse_date_invalid():
    """Test _parse_date with invalid format."""
    with pytest.raises(ValueError):
        _parse_date("2023/01/01")
    with pytest.raises(ValueError):
        _parse_date("invalid")


def test_date_range_inclusive():
    """Test _date_range_inclusive logic."""
    start = date(2023, 1, 1)
    end = date(2023, 1, 3)
    dates = _date_range_inclusive(start, end)

    assert len(dates) == 3
    assert dates[0] == date(2023, 1, 1)
    assert dates[1] == date(2023, 1, 2)
    assert dates[2] == date(2023, 1, 3)


def test_date_range_single_day():
    """Test date range with same start and end."""
    start = date(2023, 1, 1)
    dates = _date_range_inclusive(start, start)
    assert len(dates) == 1
    assert dates[0] == start


def test_date_range_invalid():
    """Test date range with start > end."""
    start = date(2023, 1, 2)
    end = date(2023, 1, 1)
    with pytest.raises(ValueError):
        _date_range_inclusive(start, end)


def test_build_parser():
    """Test argument parser."""
    parser = build_parser()
    args = parser.parse_args(["--from", "2023-01-01", "--to", "2023-01-31"])
    assert args.from_date == "2023-01-01"
    assert args.to_date == "2023-01-31"
    assert args.zip is False

    args_zip = parser.parse_args(["--from", "2023-01-01", "--to", "2023-01-31", "--zip"])
    assert args_zip.zip is True


@patch("src.compliance_snapshot.sha256_file")
def test_compute_hashes(mock_sha, tmp_path):
    """Test _compute_hashes."""
    # Create structure
    root = tmp_path / "packet"
    root.mkdir()
    (root / "file1.txt").write_text("content1")
    (root / "subdir").mkdir()
    (root / "subdir" / "file2.txt").write_text("content2")

    # Mock SHA256 return
    mock_sha.return_value = "dummyhash"

    hashes = _compute_hashes(root)

    # Should contain 2 files
    # Note: relative paths use forward slash on all platforms due to .as_posix() in code
    assert len(hashes) == 2
    assert "file1.txt" in hashes
    assert "subdir/file2.txt" in hashes
    assert hashes["file1.txt"] == "dummyhash"
