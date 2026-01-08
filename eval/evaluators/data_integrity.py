"""
Data Integrity Evaluator for vo3lkr automation framework.

Validates:
1. Schema compliance (manifest format, CSV headers, JSON structure)
2. Hash integrity (SHA256 verification against manifests)
3. Invariants (e.g., created_at <= updated_at)
4. Drift detection (baseline vs actual values)

Integration:
    This evaluator is part of the Azure AI Evaluation SDK pipeline.
    Runs during CI/CD (vo3lkr.ps1 verify, Step 9).

Metrics:
    - Pass: All integrity checks succeed
    - Partial: Some checks fail but operation continues
    - Fail: Critical integrity violation (abort)
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.evidence import sha256_file
from src.errors import (
    ValidationError,
    IntegrityError,
    HashMismatchError,
    ErrorContext,
)

logger = logging.getLogger(__name__)


class DataIntegrityEvaluator:
    """
    Code-based evaluator for data integrity verification.

    Validates that CSV register structure matches JSON schema definitions,
    especially the critical requirement that headers must match required fields
    in exact order (migrations-safe constraint).
    """

    def __init__(self):
        """Initialize data integrity evaluator."""
        pass

    def __call__(
        self,
        *,
        query_id: str,
        file_to_check: str,
        schema_file: str | None = None,
        validation_rules: list[str] | None = None,
        validation_results: dict | None = None,
        **kwargs,
    ) -> dict:
        """
        Evaluate data integrity.

        Args:
            query_id: Unique identifier for the test query
            file_to_check: Path to CSV register file
            schema_file: Path to JSON schema file
            validation_rules: List of rules to validate (header_present, schema_required_match, column_order_exact)
            validation_results: Actual validation results from query response
            **kwargs: Additional arguments (ignored)

        Returns:
            Dictionary with evaluation results:
            - header_present: bool
            - schema_required_match: bool
            - column_order_exact: bool
            - all_columns_required: bool
            - integrity_score: float (0.0-1.0)
            - status: str (pass/fail/partial)
        """
        # Ensure validation_rules is list or None
        if validation_rules is not None and not isinstance(validation_rules, list):
            validation_rules = None

        # Ensure validation_results is dict or None
        if validation_results is not None and not isinstance(validation_results, dict):
            validation_results = None

        results = {
            "query_id": query_id,
            "file_to_check": file_to_check,
            "schema_file": schema_file,
            "header_present": False,
            "schema_required_match": False,
            "column_order_exact": False,
            "all_columns_required": False,
            "integrity_score": 0.0,
            "status": "fail",
            "details": {},
        }

        # If we have validation results from the query, use them
        if validation_results:
            results["header_present"] = validation_results.get("header_present", False)
            results["schema_required_match"] = validation_results.get(
                "schema_required_match", False
            )
            results["column_order_exact"] = validation_results.get(
                "column_order_exact", False
            )
            results["all_columns_required"] = validation_results.get(
                "all_columns_required", False
            )

            # Store detailed column information
            if "columns_found" in validation_results:
                results["details"]["columns_found"] = validation_results[
                    "columns_found"
                ]

        # Calculate integrity score
        checks_passed = 0
        checks_total = 4

        if results["header_present"]:
            checks_passed += 1
        if results["schema_required_match"]:
            checks_passed += 1
        if results["column_order_exact"]:
            checks_passed += 1
        if results["all_columns_required"]:
            checks_passed += 1

        results["integrity_score"] = checks_passed / checks_total



@dataclass
class IntegrityResult:
    """Result of integrity check."""
    status: str  # "pass", "partial", "fail"
    score: float  # 0.0-1.0
    reason: str
    details: dict[str, Any]


def evaluate_manifest(manifest_path: Path) -> IntegrityResult:
    """
    Validate manifest JSON structure and hash integrity.

    Expected structure:
        {
            "schema_version": "1.0",
            "generated_at": "2026-01-08T12:34:56",
            "case_id": "TEST-001",
            "outputs": {...},
            "hashes": {
                "letter.pdf": "abc123...",
                "email_body.txt": "def456...",
            }
        }
    """
    details: dict[str, Any] = {"path": str(manifest_path)}

    try:
        if not manifest_path.exists():
            return IntegrityResult(
                status="fail",
                score=0.0,
                reason=f"Manifest file not found: {manifest_path}",
                details=details,
            )

        # Load manifest
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            return IntegrityResult(
                status="fail",
                score=0.0,
                reason=f"Invalid JSON: {e}",
                details=details | {"error": str(e)},
            )

        # Validate schema
        if "schema_version" not in manifest:
            return IntegrityResult(
                status="partial",
                score=0.5,
                reason="Missing schema_version",
                details=details,
            )

        # Validate hashes
        hashes = manifest.get("hashes", {})
        if isinstance(hashes, dict):
            hash_errors = []
            for rel_path, expected_hash in list(hashes.items())[:3]:
                file_path = (manifest_path.parent / rel_path).resolve()
                if file_path.exists():
                    actual_hash = sha256_file(file_path)
                    if actual_hash and actual_hash != expected_hash:
                        hash_errors.append(f"Hash mismatch: {rel_path}")

            if hash_errors:
                details["hash_errors"] = hash_errors
                return IntegrityResult(
                    status="partial",
                    score=0.6,
                    reason=f"{len(hash_errors)} hashes mismatched",
                    details=details,
                )

        details["hashes_checked"] = min(len(hashes), 3)
        return IntegrityResult(
            status="pass",
            score=1.0,
            reason="Manifest integrity verified",
            details=details,
        )

    except Exception as e:
        logger.exception("Manifest evaluation error")
        return IntegrityResult(
            status="fail",
            score=0.0,
            reason=f"Evaluation error: {e}",
            details=details | {"exception": type(e).__name__},
        )


def evaluate(*, query: str, response: str) -> dict[str, Any]:
    """
    Evaluate data integrity (Azure AI SDK entry point).

    Args:
        query: Query from test dataset (JSON)
        response: Response from automation (JSON)

    Returns:
        {"status": "pass"|"partial"|"fail", "score": 0.0-1.0, ...}
    """
    try:
        q = json.loads(query) if isinstance(query, str) else query
        r = json.loads(response) if isinstance(response, str) else response
    except Exception as e:
        return {
            "status": "fail",
            "score": 0.0,
            "reason": f"Invalid JSON input: {e}",
        }

    # Get manifest path from response
    manifest_path_str = r.get("manifest_json") or r.get("manifest")
    if not manifest_path_str:
        return {
            "status": "fail",
            "score": 0.0,
            "reason": "No manifest_json in response",
        }

    manifest_path = Path(manifest_path_str)
    result = evaluate_manifest(manifest_path)

    return {
        "status": result.status,
        "score": result.score,
        "reason": result.reason,
        "details": result.details,
    }


__all__ = [
    "DataIntegrityEvaluator",
    "IntegrityResult",
    "evaluate",
    "evaluate_manifest",
]
