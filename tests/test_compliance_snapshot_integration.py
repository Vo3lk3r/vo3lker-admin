"""Integration tests for compliance_snapshot.py.

Task 4 of Phase 4 Week 1 Coverage Sprint.
Target: 379 missed lines (82.4% untested) in compliance_snapshot.py.

Test Strategy:
- Integration-style tests executing main() flow (400+ lines)
- Focus on high-value paths: date range validation, parallel processing, manifest creation
- Mock external dependencies (daily digests, SSOT snapshots)
- Verify deterministic outputs (hashes, manifests, zip)

Expected ROI: +1.5-2.0% coverage gain (0.30-0.40% per test).
"""

from __future__ import annotations

import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import pytest

# Module under test
from src.compliance_snapshot import (
    _compute_hashes,
    _date_range_inclusive,
    _load_ssot_changes_from_digest_manifest,
    _make_zip_deterministic,
    _parse_date,
    _parse_digest_message_and_artifact_counts,
    _write_hashes_sha256,
    _write_inventory_csv,
    build_parser,
    main,
)


class TestComplianceSnapshotDateHandling:
    """Test date parsing and range validation (core logic)."""

    def test_parse_date_valid_format(self):
        """_parse_date accepts YYYY-MM-DD format."""
        result = _parse_date("2026-01-09")
        assert result == date(2026, 1, 9)

    def test_parse_date_invalid_format_raises_value_error(self):
        """_parse_date rejects invalid date formats."""
        with pytest.raises(ValueError) as exc_info:
            _parse_date("09/01/2026")  # Wrong format
        assert "Invalid date" in str(exc_info.value)
        assert "expected YYYY-MM-DD" in str(exc_info.value)

    def test_date_range_inclusive_single_day(self):
        """_date_range_inclusive handles single-day range."""
        start = date(2026, 1, 9)
        end = date(2026, 1, 9)
        result = _date_range_inclusive(start, end)
        assert result == [date(2026, 1, 9)]

    def test_date_range_inclusive_multi_day(self):
        """_date_range_inclusive generates correct sequence."""
        start = date(2026, 1, 9)
        end = date(2026, 1, 11)
        result = _date_range_inclusive(start, end)
        assert len(result) == 3
        assert result == [date(2026, 1, 9), date(2026, 1, 10), date(2026, 1, 11)]

    def test_date_range_inclusive_invalid_range_raises(self):
        """_date_range_inclusive rejects end < start."""
        start = date(2026, 1, 11)
        end = date(2026, 1, 9)
        with pytest.raises(ValueError) as exc_info:
            _date_range_inclusive(start, end)
        assert "--to must be >= --from" in str(exc_info.value)


class TestComplianceSnapshotDigestParsing:
    """Test digest parsing logic (message/artifact counts)."""

    def test_parse_digest_counts_from_valid_markdown(self, tmp_path: Path):
        """_parse_digest_message_and_artifact_counts extracts counts correctly."""
        digest_md = tmp_path / "DAILY_DIGEST.md"
        digest_md.write_text(
            "# Daily Digest\n"
            "### Message 1\n"
            "- data/outbox/msg1/response.manifest.json  (sha256=abc123)\n"
            "### Message 2\n"
            "- data/outbox/msg2/response.manifest.json  (sha256=def456)\n",
            encoding="utf-8",
        )

        msg_count, art_count, art_paths = _parse_digest_message_and_artifact_counts(digest_md)

        assert msg_count == 2
        assert art_count == 2
        assert len(art_paths) == 2
        assert "data/outbox/msg1/response.manifest.json" in art_paths
        assert "data/outbox/msg2/response.manifest.json" in art_paths

    def test_parse_digest_counts_missing_file(self, tmp_path: Path):
        """_parse_digest_message_and_artifact_counts handles missing file."""
        digest_md = tmp_path / "nonexistent.md"
        msg_count, art_count, art_paths = _parse_digest_message_and_artifact_counts(digest_md)

        assert msg_count == 0
        assert art_count == 0
        assert art_paths == []

    def test_load_ssot_changes_from_manifest(self, tmp_path: Path):
        """_load_ssot_changes_from_digest_manifest extracts SSOT changes."""
        manifest = tmp_path / "digest.manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "context": {
                        "ssot_changes": [
                            {"operation": "append", "target": "legal_cases.csv", "row_id": "case_001"},
                            {"operation": "update", "target": "deadlines.csv", "row_id": "dl_001"},
                        ]
                    }
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

        changes = _load_ssot_changes_from_digest_manifest(manifest)

        assert len(changes) == 2
        assert changes[0]["operation"] == "append"
        assert changes[0]["target"] == "legal_cases.csv"
        assert changes[1]["operation"] == "update"


class TestComplianceSnapshotHashingAndManifests:
    """Test hashing, inventory, and manifest generation."""

    def test_compute_hashes_deterministic(self, tmp_path: Path):
        """_compute_hashes produces consistent SHA256 hashes."""
        packet_root = tmp_path / "packet"
        packet_root.mkdir()
        (packet_root / "test.txt").write_text("test content\n", encoding="utf-8")

        hashes = _compute_hashes(packet_root)

        assert "test.txt" in hashes
        assert len(hashes["test.txt"]) == 64  # SHA256 is 64 hex chars

        # Re-compute should be identical
        hashes2 = _compute_hashes(packet_root)
        assert hashes == hashes2

    def test_compute_hashes_excludes_prefixes(self, tmp_path: Path):
        """_compute_hashes respects exclude_rel_prefixes."""
        packet_root = tmp_path / "packet"
        (packet_root / "00_INDEX").mkdir(parents=True)
        (packet_root / "00_INDEX" / "HASHES.sha256").write_text("placeholder\n", encoding="utf-8")
        (packet_root / "test.txt").write_text("keep\n", encoding="utf-8")

        hashes = _compute_hashes(packet_root, exclude_rel_prefixes=["00_INDEX/"])

        assert "test.txt" in hashes
        assert "00_INDEX/HASHES.sha256" not in hashes

    def test_write_hashes_sha256_format(self, tmp_path: Path):
        """_write_hashes_sha256 writes correct format (hash<space><space>filename)."""
        packet_root = tmp_path / "packet"
        packet_root.mkdir()
        hashes = {"file1.txt": "abc123", "file2.txt": "def456"}

        hashes_path = _write_hashes_sha256(packet_root, hashes)

        assert hashes_path.exists()
        content = hashes_path.read_text(encoding="utf-8")
        assert "abc123  file1.txt\n" in content
        assert "def456  file2.txt\n" in content

    def test_write_inventory_csv_structure(self, tmp_path: Path):
        """_write_inventory_csv creates valid CSV with expected columns."""
        packet_root = tmp_path / "packet"
        packet_root.mkdir()
        rows = [
            {
                "dest_rel": "01_ACTIVITY/digest.md",
                "bytes": "1234",
                "sha256": "abc123",
                "source_path": "output/daily/2026-01-09/DAILY_DIGEST.md",
                "description": "activity",
            }
        ]

        inv_path = _write_inventory_csv(packet_root, rows)

        assert inv_path.exists()
        content = inv_path.read_text(encoding="utf-8")
        assert "dest_rel,bytes,sha256,source_path,description" in content
        assert "01_ACTIVITY/digest.md" in content
        assert "abc123" in content


class TestComplianceSnapshotZipGeneration:
    """Test deterministic ZIP creation."""

    def test_make_zip_deterministic_creates_valid_zip(self, tmp_path: Path):
        """_make_zip_deterministic creates valid ZIP with deterministic timestamps."""
        packet_root = tmp_path / "packet"
        packet_root.mkdir()
        (packet_root / "test.txt").write_text("content\n", encoding="utf-8")

        zip_path = tmp_path / "output.zip"
        _make_zip_deterministic(zip_path, packet_root, include_rel_prefix="COMPLIANCE")

        assert zip_path.exists()
        assert zip_path.stat().st_size > 0

        # Verify ZIP contents
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            assert "COMPLIANCE/test.txt" in names

            # Check deterministic timestamp (1980-01-01)
            info = zf.getinfo("COMPLIANCE/test.txt")
            assert info.date_time == (1980, 1, 1, 0, 0, 0)

    def test_make_zip_deterministic_reproducibility(self, tmp_path: Path):
        """_make_zip_deterministic produces identical ZIPs for same input."""
        packet_root = tmp_path / "packet"
        packet_root.mkdir()
        (packet_root / "file1.txt").write_text("a\n", encoding="utf-8")
        (packet_root / "file2.txt").write_text("b\n", encoding="utf-8")

        zip1 = tmp_path / "out1.zip"
        zip2 = tmp_path / "out2.zip"

        _make_zip_deterministic(zip1, packet_root, include_rel_prefix="")
        _make_zip_deterministic(zip2, packet_root, include_rel_prefix="")

        # Compare file sizes (should be identical)
        assert zip1.stat().st_size == zip2.stat().st_size

        # Compare contents byte-by-byte
        assert zip1.read_bytes() == zip2.read_bytes()


class TestComplianceSnapshotCLIArguments:
    """Test CLI argument parsing and validation."""

    def test_build_parser_required_args(self):
        """build_parser requires --from and --to dates."""
        parser = build_parser()

        # Missing required arguments should raise SystemExit
        with pytest.raises(SystemExit):
            parser.parse_args([])

        # Valid arguments should parse correctly
        args = parser.parse_args(["--from", "2026-01-01", "--to", "2026-01-31"])
        assert args.from_date == "2026-01-01"
        assert args.to_date == "2026-01-31"

    def test_build_parser_optional_flags(self):
        """build_parser handles optional --zip and --pdf flags."""
        parser = build_parser()

        args = parser.parse_args(["--from", "2026-01-01", "--to", "2026-01-31", "--zip", "--pdf"])
        assert args.zip is True
        assert args.pdf is True


class TestComplianceSnapshotIntegrationFlow:
    """Integration tests for full compliance snapshot generation."""

    def test_main_integration_minimal_snapshot(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """main() generates compliance snapshot with minimal valid inputs."""
        # Setup: Create minimal SSOT and daily digest structure
        ssot_root = tmp_path / "ssot"
        registers_dir = ssot_root / "registers"
        registers_dir.mkdir(parents=True)

        # Create minimal legal_cases.csv (empty except header)
        legal_cases_csv = registers_dir / "legal_cases.csv"
        legal_cases_csv.write_text(
            "id,authority,aktenzeichen,deadline,doc_type,created_at,artifact_path,source,extra_paths,status\n",
            encoding="utf-8",
        )

        # Create minimal daily digest
        daily_root = tmp_path / "output" / "daily"
        daily_date = "2026-01-09"
        daily_dir = daily_root / daily_date
        daily_dir.mkdir(parents=True)

        digest_md = daily_dir / "DAILY_DIGEST.md"
        digest_md.write_text(
            f"# Daily Digest {daily_date}\n" "### Message 1\n" "- No artifacts\n",
            encoding="utf-8",
        )

        # Mock sys.argv
        test_args = [
            "compliance_snapshot.py",
            "--from",
            daily_date,
            "--to",
            daily_date,
            "--ssot-root",
            str(ssot_root),
            "--out",
            str(tmp_path / "output" / "compliance"),
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        # Mock repo root to avoid path issues
        monkeypatch.setattr("src.compliance_snapshot._project_root", lambda: tmp_path)

        # Execute main()
        exit_code = main()

        # Verify success
        assert exit_code == 0

        # Verify outputs exist (packet_root is directly under out_dir, not in date subdir)
        compliance_dir = tmp_path / "output" / "compliance"
        packet_root = compliance_dir / f"COMPLIANCE_{daily_date}_{daily_date}"
        assert packet_root.exists()

        # Verify index files
        assert (packet_root / "00_INDEX" / "COMPLIANCE_INDEX.md").exists()
        assert (packet_root / "00_INDEX" / "FILE_INVENTORY.csv").exists()
        assert (packet_root / "00_INDEX" / "HASHES.sha256").exists()
        assert (packet_root / "00_INDEX" / "compliance.manifest.json").exists()

        # Verify manifest structure
        manifest = json.loads((packet_root / "00_INDEX" / "compliance.manifest.json").read_text(encoding="utf-8"))
        assert manifest["schema_version"] == "1.0"
        assert manifest["range"]["from"] == daily_date
        assert manifest["range"]["to"] == daily_date
        assert "totals" in manifest
        assert "hashes" in manifest

    def test_main_integration_with_zip_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """main() creates ZIP when --zip flag is set."""
        # Setup minimal structure (same as above)
        ssot_root = tmp_path / "ssot"
        registers_dir = ssot_root / "registers"
        registers_dir.mkdir(parents=True)

        legal_cases_csv = registers_dir / "legal_cases.csv"
        legal_cases_csv.write_text(
            "id,authority,aktenzeichen,deadline,doc_type,created_at,artifact_path,source,extra_paths,status\n",
            encoding="utf-8",
        )

        daily_root = tmp_path / "output" / "daily"
        daily_date = "2026-01-09"
        daily_dir = daily_root / daily_date
        daily_dir.mkdir(parents=True)

        digest_md = daily_dir / "DAILY_DIGEST.md"
        digest_md.write_text("# Daily Digest\n", encoding="utf-8")

        test_args = [
            "compliance_snapshot.py",
            "--from",
            daily_date,
            "--to",
            daily_date,
            "--ssot-root",
            str(ssot_root),
            "--out",
            str(tmp_path / "output" / "compliance"),
            "--zip",  # Enable ZIP creation
        ]
        monkeypatch.setattr(sys, "argv", test_args)
        monkeypatch.setattr("src.compliance_snapshot._project_root", lambda: tmp_path)

        exit_code = main()

        assert exit_code == 0

        # Verify ZIP exists (packet_root is directly under out_dir)
        compliance_dir = tmp_path / "output" / "compliance"
        packet_root = compliance_dir / f"COMPLIANCE_{daily_date}_{daily_date}"
        export_dir = packet_root / "99_EXPORT"
        assert export_dir.exists()

        zip_files = list(export_dir.glob("COMPLIANCE_*.zip"))
        assert len(zip_files) == 1

        # Verify ZIP is valid
        zip_path = zip_files[0]
        assert zip_path.stat().st_size > 0
        with zipfile.ZipFile(zip_path, "r") as zf:
            assert len(zf.namelist()) > 0  # Contains files

    def test_main_integration_invalid_date_range_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """main() fails with clear error when date range is invalid."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()

        # Invalid range: --to < --from
        test_args = [
            "compliance_snapshot.py",
            "--from",
            "2026-01-15",
            "--to",
            "2026-01-01",  # Earlier than --from
            "--ssot-root",
            str(ssot_root),
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        # Should raise ValueError during date range validation
        with pytest.raises(ValueError) as exc_info:
            main()

        assert "--to must be >= --from" in str(exc_info.value)
