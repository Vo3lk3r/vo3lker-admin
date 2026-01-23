"""
Test dataset type auto-detection in eval runner.

Tests the detect_dataset_type() function for:
- artifactless datasets (prompt/CLI-based)
- artifactbased datasets (with case_dir or artifact_paths)
- mixed datasets (combination)
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add repo root to path for imports
repo_root = Path(__file__).resolve().parents[2]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

# Import must be after sys.path modification (ruff: disable E402)
from eval.runner import detect_dataset_type  # noqa: E402


def test_detect_artifactless():
    """Test detection of artifact-less dataset (prompt/CLI-based)."""
    dataset = [
        {"query_id": "verify_001", "command": "pwsh ./vo3lkr.ps1 verify"},
        {"query_id": "verify_002", "command": "pwsh ./vo3lkr.ps1 verify --smoke"},
    ]

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "artifactless"
    assert di_applicable is False


def test_detect_artifactbased_with_case_dir():
    """Test detection of artifact-based dataset with case_dir."""
    dataset = [
        {
            "query_id": "casepack_001",
            "command": "python -m src.case_pack --case-id C001",
            "case_dir": "01_SYSTEM/cases/C001",
        }
    ]

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "artifactbased"
    assert di_applicable is True


def test_detect_artifactbased_with_artifact_paths():
    """Test detection of artifact-based dataset with artifact_paths."""
    dataset = [
        {
            "query_id": "casepack_002",
            "command": "python -m src.case_pack --case-id C002",
            "artifact_paths": ["data/outbox/msg001/response.json", "data/outbox/msg001/response.manifest.json"],
        }
    ]

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "artifactbased"
    assert di_applicable is True


def test_detect_mixed():
    """Test detection of mixed dataset (some with artifacts, some without)."""
    dataset = [
        {"query_id": "verify_001", "command": "pwsh ./vo3lkr.ps1 verify"},
        {
            "query_id": "casepack_001",
            "command": "python -m src.case_pack --case-id C001",
            "case_dir": "01_SYSTEM/cases/C001",
        },
    ]

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "mixed"
    assert di_applicable is True


def test_detect_empty_dataset():
    """Test detection with empty dataset."""
    dataset = []

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "artifactless"
    assert di_applicable is False


def test_detect_with_fallback_aliases():
    """Test detection with alternative field names (casePath, assets)."""
    dataset = [
        {
            "query_id": "legacy_001",
            "command": "old command",
            "casePath": "legacy/cases/L001",  # Fallback alias for case_dir
        }
    ]

    dataset_type, di_applicable = detect_dataset_type(dataset)

    assert dataset_type == "artifactbased"
    assert di_applicable is True
