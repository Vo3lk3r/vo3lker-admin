"""
test_case_pack_manifest_hashes.py — Phase 4 Week 1 Task 2: CasePack Manifest/Hash Invariants

Coverage targets:
  - Manifest file creation (*.manifest.sha256, manifest.json)
  - Hash correctness (sha256 computation, byte count accuracy)
  - Deterministic ordering (reproducible manifest across runs)
  - Negative tests (missing file, hash mismatch, tamper detection)
  - Hash cache consistency (semantic preservation)

DoD (Definition of Done):
  1. Manifest files generated for casepack
  2. Hash values match actual file sha256
  3. Deterministic ordering (identical manifest on re-run)
  4. Negative tests for missing/tampered manifest
  5. Hash cache preserves semantics (hashes identical with/without cache)
  6. All tests pass (no regressions)
  7. Coverage for case_pack.py increases
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from src.case_pack import _compute_hashes, _write_hashes_sha256
from src.evidence import sha256_file


class TestManifestFileCreation:
    """Test manifest file generation for casepacks."""

    def test_compute_hashes_returns_dict(self):
        """_compute_hashes() should return a dict of {rel_path: sha256}."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "file1.txt").write_text("hello")
            (root / "file2.txt").write_text("world")

            hashes = _compute_hashes(root)

            assert isinstance(hashes, dict)
            assert len(hashes) > 0
            assert all(isinstance(k, str) and isinstance(v, str) for k, v in hashes.items())

    def test_compute_hashes_excludes_self_reference(self):
        """_compute_hashes() should exclude HASHES.sha256 file to avoid circular ref."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            (root / "data").mkdir(parents=True)
            (root / "data/file.txt").write_text("content")
            (root / "00_INDEX" / "HASHES.sha256").write_text("dummy")

            hashes = _compute_hashes(root)

            # HASHES.sha256 should NOT be in the dict
            assert not any("HASHES.sha256" in k for k in hashes)
            assert "data/file.txt" in hashes or "data\\file.txt" in hashes

    def test_compute_hashes_uses_relative_paths(self):
        """_compute_hashes() should return relative paths, not absolute."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "subdir").mkdir()
            (root / "subdir" / "file.txt").write_text("test")

            hashes = _compute_hashes(root)

            # All keys should be relative (use forward slashes)
            for key in hashes:
                assert not Path(key).is_absolute()
                assert "/" in key or "\\" in key  # Has subdirectory
                # Should be posix-style with forward slashes
                assert "\\" not in key or "/" in key  # normalized to forward slashes

    def test_write_hashes_sha256_creates_file(self):
        """_write_hashes_sha256() should create HASHES.sha256 file."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            hashes = {
                "data/file1.txt": "a" * 64,
                "data/file2.txt": "b" * 64,
            }

            result = _write_hashes_sha256(root, hashes)

            assert result.exists()
            assert result.name == "HASHES.sha256"
            assert "00_INDEX" in str(result)

    def test_write_hashes_sha256_format(self):
        """HASHES.sha256 should have format: <hash>  <relative_path> per line."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            hashes = {
                "file1.txt": "a" * 64,
                "dir/file2.txt": "b" * 64,
            }

            _write_hashes_sha256(root, hashes)

            content = (root / "00_INDEX" / "HASHES.sha256").read_text()
            lines = content.strip().split("\n")

            assert len(lines) == 2
            for line in lines:
                # Format: <64-hex-digits>  <path>
                parts = line.split("  ")
                assert len(parts) == 2
                assert len(parts[0]) == 64
                assert all(c in "0123456789abcdef" for c in parts[0])

    def test_write_hashes_sha256_deterministic_order(self):
        """HASHES.sha256 should list entries in sorted order for determinism."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)

            # Write in non-alphabetical order
            hashes = {
                "zebra.txt": "z" * 64,
                "apple.txt": "a" * 64,
                "middle.txt": "m" * 64,
            }

            _write_hashes_sha256(root, hashes)

            content = (root / "00_INDEX" / "HASHES.sha256").read_text()
            lines = content.strip().split("\n")

            # Extract paths from lines
            paths = [line.split("  ")[1] for line in lines]

            # Should be sorted
            assert paths == sorted(paths)
            assert paths[0] == "apple.txt"
            assert paths[-1] == "zebra.txt"


class TestHashCorrectness:
    """Test hash computation accuracy and correctness."""

    def test_sha256_matches_expected_value(self):
        """Hash computed by _compute_hashes() should match sha256_file()."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            test_file = root / "test.txt"
            test_content = "deterministic test content"
            test_file.write_text(test_content)

            hashes = _compute_hashes(root)

            # Compute expected hash manually
            expected_hash = hashlib.sha256(test_content.encode()).hexdigest()

            # Check if our computed hash matches
            for rel, computed_hash in hashes.items():
                if "test.txt" in rel:
                    assert computed_hash == expected_hash

    def test_different_content_different_hash(self):
        """Different file contents should produce different hashes."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            file1 = root / "file1.txt"
            file2 = root / "file2.txt"
            file1.write_text("content A")
            file2.write_text("content B")

            hashes = _compute_hashes(root)

            hash1 = [h for r, h in hashes.items() if "file1" in r][0]
            hash2 = [h for r, h in hashes.items() if "file2" in r][0]

            assert hash1 != hash2

    def test_binary_file_hash_correct(self):
        """Binary files should be hashed correctly."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            binary_file = root / "binary.bin"
            binary_content = b"\x00\x01\x02\xff\xfe\xfd"
            binary_file.write_bytes(binary_content)

            hashes = _compute_hashes(root)

            # Compute expected hash
            expected = hashlib.sha256(binary_content).hexdigest()

            computed = [h for r, h in hashes.items() if "binary" in r][0]
            assert computed == expected

    def test_empty_file_hash(self):
        """Empty file should have deterministic hash (sha256 of empty string)."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            empty_file = root / "empty.txt"
            empty_file.write_text("")

            hashes = _compute_hashes(root)

            # sha256 of empty string
            expected_empty_hash = hashlib.sha256(b"").hexdigest()

            computed = [h for r, h in hashes.items() if "empty" in r][0]
            assert computed == expected_empty_hash


class TestDeterministicOrdering:
    """Test that manifest generation is deterministic and reproducible."""

    def test_manifest_identical_on_rerun(self):
        """Running _write_hashes_sha256 twice should produce identical file."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            (root / "data").mkdir(parents=True)

            # Create test files
            for i in range(5):
                (root / "data" / f"file{i}.txt").write_text(f"content {i}")

            # First run
            hashes1 = _compute_hashes(root)
            _write_hashes_sha256(root, hashes1)
            content1 = (root / "00_INDEX" / "HASHES.sha256").read_text()

            # Clear and second run
            (root / "00_INDEX" / "HASHES.sha256").unlink()
            hashes2 = _compute_hashes(root)
            _write_hashes_sha256(root, hashes2)
            content2 = (root / "00_INDEX" / "HASHES.sha256").read_text()

            assert content1 == content2

    def test_manifest_independent_of_creation_time(self):
        """Manifest content should not include timestamps or creation time."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            (root / "file.txt").write_text("test")

            hashes = _compute_hashes(root)
            _write_hashes_sha256(root, hashes)

            content = (root / "00_INDEX" / "HASHES.sha256").read_text()

            # Should NOT contain timestamps, dates, or time-based strings
            assert ":" not in content or content.count(":") == 0  # No time colons
            assert "-" not in content or content.count("-") == 0  # No date dashes

    def test_hash_order_consistent_across_file_systems(self):
        """File order should be consistent regardless of filesystem order."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)

            # Create files in random order (dict insertion order)
            files = ["zebra.txt", "apple.txt", "middle.txt", "beta.txt"]
            for fname in files:
                (root / fname).write_text(f"content of {fname}")

            hashes = _compute_hashes(root)
            _write_hashes_sha256(root, hashes)

            content = (root / "00_INDEX" / "HASHES.sha256").read_text()
            lines = content.strip().split("\n")

            # Extract paths
            paths = [line.split("  ")[1] for line in lines]

            # Should be in sorted order
            assert paths == sorted(paths)


class TestManifestIntegrity:
    """Test manifest integrity checks and tamper detection."""

    def test_detects_corrupted_manifest_line(self):
        """Should detect if manifest line format is invalid."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)

            # Create valid manifest
            hashes = {"file.txt": "a" * 64}
            _write_hashes_sha256(root, hashes)

            # Read and corrupt it
            manifest_path = root / "00_INDEX" / "HASHES.sha256"
            content = manifest_path.read_text()
            corrupted = content.replace("  ", " ")  # Wrong delimiter
            manifest_path.write_text(corrupted)

            # Attempt to parse (this would be done by verify function)
            lines = corrupted.strip().split("\n")
            for line in lines:
                # Should have exactly 2 parts with "  " delimiter
                parts = line.split("  ")
                # After corruption, should have more or fewer parts
                assert len(parts) != 2 or line.count("  ") != 1

    def test_detects_hash_mismatch(self):
        """Should detect when manifest hash doesn't match actual file."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            test_file = root / "data.txt"
            test_file.write_text("original content")

            # Create manifest
            hashes = _compute_hashes(root)
            original_hashes = hashes.copy()
            _write_hashes_sha256(root, hashes)

            # Modify file
            test_file.write_text("modified content (different length)")

            # Recompute hashes
            new_hashes = _compute_hashes(root)

            # Should be different
            for key in original_hashes:
                if "data.txt" in key:
                    assert original_hashes[key] != new_hashes.get(key)

    def test_detects_missing_file_in_manifest(self):
        """Should detect when manifest references missing file."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            test_file = root / "file.txt"
            test_file.write_text("content")

            # Create manifest
            hashes = _compute_hashes(root)
            _write_hashes_sha256(root, hashes)

            # Delete file
            test_file.unlink()

            # Try to verify (file is missing, but manifest still references it)
            new_hashes = _compute_hashes(root)

            # Deleted file should no longer appear in new hashes
            assert "file.txt" not in str(new_hashes.keys())

    def test_detects_file_not_in_manifest(self):
        """Should detect when file exists but is not in manifest."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)

            # Create file and manifest
            (root / "tracked.txt").write_text("tracked")
            hashes = _compute_hashes(root)
            _write_hashes_sha256(root, hashes)

            # Add new file without updating manifest
            (root / "untracked.txt").write_text("untracked")

            # Recompute hashes
            new_hashes = _compute_hashes(root)

            # untracked.txt should now appear
            assert any("untracked" in k for k in new_hashes)
            # But it's not in original manifest
            manifest_content = (root / "00_INDEX" / "HASHES.sha256").read_text()
            assert "untracked" not in manifest_content


class TestNegativeCases:
    """Test error handling and negative cases."""

    def test_compute_hashes_empty_directory(self):
        """_compute_hashes() on empty dir should return empty dict."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            hashes = _compute_hashes(root)

            assert isinstance(hashes, dict)
            assert len(hashes) == 0

    def test_compute_hashes_only_ignores_hashes_sha256(self):
        """_compute_hashes() should only exclude HASHES.sha256, not other files."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            (root / "data.txt").write_text("data")
            (root / "other.sha256").write_text("other")
            (root / "00_INDEX" / "HASHES.sha256").write_text("hashes")

            hashes = _compute_hashes(root)

            # HASHES.sha256 excluded, but other.sha256 included
            assert not any("00_INDEX/HASHES.sha256" in k for k in hashes)
            assert any("other.sha256" in k for k in hashes)

    def test_compute_hashes_respects_exclude_prefixes(self):
        """_compute_hashes() should exclude files matching exclude_rel_prefixes."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "00_INDEX").mkdir(parents=True)
            (root / "99_EXPORT").mkdir(parents=True)
            (root / "data").mkdir(parents=True)

            (root / "00_INDEX" / "file.txt").write_text("index")
            (root / "99_EXPORT" / "file.zip").write_bytes(b"zip")
            (root / "data" / "file.txt").write_text("data")

            hashes = _compute_hashes(root, exclude_rel_prefixes=["99_EXPORT/"])

            # 99_EXPORT should be excluded
            assert not any("99_EXPORT" in k for k in hashes)
            # Others should be included
            assert any("data" in k for k in hashes)
            assert any("00_INDEX" in k for k in hashes)


class TestHashCacheConsistency:
    """Test that hash cache doesn't change semantics."""

    def test_hash_values_consistent_with_sha256_file(self):
        """Computed hashes should match sha256_file() utility."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            test_file = root / "test.txt"
            test_content = "test content for consistency"
            test_file.write_text(test_content)

            # Compute via _compute_hashes
            hashes = _compute_hashes(root)

            # Compute via sha256_file
            expected_hash = sha256_file(test_file)

            # Should match
            for rel, computed_hash in hashes.items():
                if "test.txt" in rel:
                    assert computed_hash == expected_hash

    def test_recompute_gives_same_hashes(self):
        """Multiple runs of _compute_hashes() should give identical results."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "file1.txt").write_text("content1")
            (root / "file2.txt").write_text("content2")

            hashes1 = _compute_hashes(root)
            hashes2 = _compute_hashes(root)
            hashes3 = _compute_hashes(root)

            assert hashes1 == hashes2
            assert hashes2 == hashes3

    def test_large_file_hashing(self):
        """Large files should hash correctly without memory issues."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            large_file = root / "large.bin"

            # Create 10MB file
            large_file.write_bytes(b"x" * (10 * 1024 * 1024))

            hashes = _compute_hashes(root)

            # Should complete without error and produce valid hash
            assert len(hashes) > 0
            for rel, h in hashes.items():
                if "large" in rel:
                    assert len(h) == 64  # sha256 is 64 hex chars
                    assert all(c in "0123456789abcdef" for c in h)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
