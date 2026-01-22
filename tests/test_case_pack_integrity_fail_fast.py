import pytest

from src.case_pack import _parse_attachments_from_response_manifest
from src.errors import IntegrityError


def test_manifest_parse_fail_fast(tmp_path):
    """Ensure IntegrityError is raised for corrupt manifest instead of silent failure."""
    manifest = tmp_path / "corrupt.manifest.json"
    manifest.write_text("{ invalid json ", encoding="utf-8")

    with pytest.raises(IntegrityError) as excinfo:
        _parse_attachments_from_response_manifest(manifest)

    assert "Failed to parse response manifest" in str(excinfo.value)
    assert excinfo.value.context.file_path == str(manifest)


def test_manifest_parse_missing_file_fail_fast(tmp_path):
    """Ensure OSError/FileNotFoundError raises IntegrityError."""
    manifest = tmp_path / "missing.manifest.json"

    with pytest.raises(IntegrityError) as excinfo:
        _parse_attachments_from_response_manifest(manifest)

    assert "Failed to parse response manifest" in str(excinfo.value)
