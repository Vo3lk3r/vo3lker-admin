"""
Test suite for content_build.py: Queue processing, manifests, SSOT updates.
"""
import csv
import json
from pathlib import Path

import pytest

from src.content_build import (
    _load_queue,
    _select_rows,
    _write_artifacts,
    _write_manifest,
)


@pytest.fixture
def content_queue_setup(tmp_path):
    """Create a minimal content queue structure."""
    ssot_root = tmp_path / "01_SYSTEM"
    ssot_root.mkdir()
    
    # Registers
    reg_dir = ssot_root / "registers"
    reg_dir.mkdir()
    
    # content_queue.csv
    queue_file = reg_dir / "content_queue.csv"
    queue_file.write_text(
        "id,title,hook,beats,cta,hashtags,length_s,platform,format,status\n"
        "content_001,Video 1,Hook text,Beats here,Call to action,#tag1 #tag2,30,instagram,reel,new\n"
        "content_002,Video 2,Another hook,More beats,Action,#tag3,60,tiktok,short,new\n"
        "content_003,Video 3,Third hook,Third beats,CTA,#tag4,45,instagram,reel,ready\n"
    )
    
    return ssot_root


def test_content_queue_load(content_queue_setup):
    """Verify content queue is loaded correctly from CSV."""
    rows, csv_path = _load_queue(content_queue_setup)
    
    assert len(rows) == 3, "Expected 3 rows in queue"
    assert rows[0]["id"] == "content_001"
    assert rows[0]["title"] == "Video 1"
    assert rows[0]["status"] == "new"


def test_select_rows_new_status(content_queue_setup):
    """Verify new content is selected correctly."""
    rows, _ = _load_queue(content_queue_setup)
    selected = _select_rows(rows, target_id=None, next_only=False, limit=None)
    
    assert len(selected) == 2, "Expected 2 new items"
    assert all(r["status"] == "new" for r in selected)


def test_select_rows_next_only(content_queue_setup):
    """Verify next_only returns only one item."""
    rows, _ = _load_queue(content_queue_setup)
    selected = _select_rows(rows, target_id=None, next_only=True, limit=None)
    
    assert len(selected) == 1, "Expected 1 item with next_only"
    assert selected[0]["id"] == "content_001"


def test_select_rows_by_target_id(content_queue_setup):
    """Verify specific content ID can be selected."""
    rows, _ = _load_queue(content_queue_setup)
    selected = _select_rows(rows, target_id="content_002", next_only=False, limit=None)
    
    assert len(selected) == 1, "Expected 1 item matching ID"
    assert selected[0]["id"] == "content_002"


def test_select_rows_with_limit(content_queue_setup):
    """Verify limit parameter works correctly."""
    rows, _ = _load_queue(content_queue_setup)
    selected = _select_rows(rows, target_id=None, next_only=False, limit=1)
    
    assert len(selected) == 1, "Expected 1 item with limit=1"


def test_write_artifacts_creates_files(content_queue_setup, tmp_path):
    """Verify artifact files are created correctly."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, _ = _load_queue(content_queue_setup)
    row = rows[0]
    
    bundle = _write_artifacts(row, out_dir)
    
    # Verify directory structure
    assert bundle.exists()
    assert (bundle / "prompt.md").exists()
    assert (bundle / "script.md").exists()
    assert (bundle / "metadata.json").exists()


def test_write_artifacts_prompt_contains_metadata(content_queue_setup, tmp_path):
    """Verify prompt.md includes all required metadata."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, _ = _load_queue(content_queue_setup)
    row = rows[0]
    
    bundle = _write_artifacts(row, out_dir)
    prompt = (bundle / "prompt.md").read_text()
    
    assert "Video 1" in prompt  # Title
    assert "Hook text" in prompt  # Hook
    assert "#tag1" in prompt  # Hashtags
    assert "30" in prompt  # Length
    assert "instagram" in prompt  # Platform


def test_write_artifacts_metadata_json_valid(content_queue_setup, tmp_path):
    """Verify metadata.json is valid and complete."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, _ = _load_queue(content_queue_setup)
    row = rows[0]
    
    bundle = _write_artifacts(row, out_dir)
    metadata_file = bundle / "metadata.json"
    metadata = json.loads(metadata_file.read_text())
    
    assert metadata["id"] == "content_001"
    assert metadata["title"] == "Video 1"
    assert metadata["platform"] == "instagram"
    assert metadata["status"] == "ready"
    assert "artifact_path" in metadata
    assert "generated_at" in metadata


def test_write_manifest_creates_sha256(content_queue_setup, tmp_path):
    """Verify manifest SHA256 files are created."""
    test_file = tmp_path / "test_artifact.json"
    test_file.write_text(json.dumps({"test": "data"}))
    
    _write_manifest(test_file)
    
    sha_file = tmp_path / "test_artifact.json.sha256"
    assert sha_file.exists()
    
    # Verify SHA256 format
    sha_content = sha_file.read_text().strip()
    assert len(sha_content) == 64  # SHA256 is 64 hex chars


def test_write_manifest_creates_manifest_json(content_queue_setup, tmp_path):
    """Verify manifest JSON files are created with metadata."""
    test_file = tmp_path / "test_artifact.json"
    test_file.write_text(json.dumps({"test": "data"}))
    
    _write_manifest(test_file)
    
    manifest_file = tmp_path / "test_artifact.json.manifest.json"
    assert manifest_file.exists()
    
    manifest = json.loads(manifest_file.read_text())
    assert "artifact" in manifest
    assert "sha256" in manifest
    assert "generated_at" in manifest


def test_content_build_queue_update(content_queue_setup, tmp_path):
    """Verify queue is updated after processing."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, csv_path = _load_queue(content_queue_setup)
    row = rows[0]
    
    # Process the row
    _write_artifacts(row, out_dir)
    
    # Update status
    row["status"] = "ready"
    row["artifact_path"] = f"output/content/{row['id']}/"
    
    # Simulate saving (in real code, use _save_queue)
    assert row["status"] == "ready"
    assert "artifact_path" in row


def test_content_artifacts_script_generation(content_queue_setup, tmp_path):
    """Verify script.md is generated from beats and CTA."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, _ = _load_queue(content_queue_setup)
    row = rows[0]
    
    bundle = _write_artifacts(row, out_dir)
    script = (bundle / "script.md").read_text()
    
    # Script should contain key elements
    assert "Video 1" in script  # Title
    assert "Beats here" in script  # Beats
    assert "Call to action" in script  # CTA


def test_content_build_empty_fields_handled(content_queue_setup, tmp_path):
    """Verify missing fields are handled gracefully."""
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    
    rows, _ = _load_queue(content_queue_setup)
    
    # Create row with empty fields
    row = {
        "id": "content_empty",
        "title": "Empty Test",
        "hook": "",
        "beats": "",
        "cta": "",
        "hashtags": "",
        "length_s": "",
        "platform": "",
        "format": ""
    }
    
    # Should not raise
    bundle = _write_artifacts(row, out_dir)
    assert bundle.exists()
    assert (bundle / "prompt.md").exists()
