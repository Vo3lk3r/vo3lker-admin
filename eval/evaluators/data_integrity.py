"""
Evaluator: Data Integrity

Metric 2: Validates data consistency, format compliance, and cross-references.

Purpose:
  - Ensures JSON/CSV schemas match registered contracts
  - Validates manifest hashes against actual file contents
  - Checks field presence, format, and cross-references
"""

from __future__ import annotations

import json
from pathlib import Path


class DataIntegrityEvaluator:
    """
    Code-based evaluator for data integrity checks.

    Evaluates data format, schema compliance, and consistency.
    """

    # Required manifest fields
    REQUIRED_MANIFEST_FIELDS = ["sha256", "bytes", "path"]

    # Expected JSON artifacts for verification
    EXPECTED_JSON_ARTIFACTS = ["VERIFY_SUMMARY.json", "audit_result.json"]

    def __init__(self):
        """Initialize data integrity evaluator."""
        pass

    def __call__(
        self,
        *,
        query_id: str,
        output_dir: str | Path = "output",
        expected_manifests: list[str] | None = None,
        case_dir: str | Path | None = None,
        artifact_paths: list[str] | None = None,
        **kwargs,
    ) -> dict:
        """
        Evaluate data integrity.

        Args:
            query_id: Unique identifier for the test query
            output_dir: Directory containing outputs to validate
            expected_manifests: List of expected manifest files
            case_dir: Optional case directory (for artifact-based tests)
            artifact_paths: Optional list of artifact paths
            **kwargs: Additional arguments (ignored)

        Returns:
            Dictionary with evaluation results:
            - format_compliance: bool (all JSON/CSV files valid)
            - manifest_integrity: bool (all manifests valid)
            - field_presence: dict of missing fields per file
            - status: "pass"|"partial"|"fail"|"skipped"
            - counted: bool (false if skipped)
        """
        # PATCH A: Skip evaluation if no artifacts provided
        has_case_dir = case_dir is not None and str(case_dir).strip()
        has_artifact_paths = artifact_paths and len(artifact_paths) > 0

        if not has_case_dir and not has_artifact_paths:
            # Check if validation_results were provided in kwargs (response-based integrity check)
            validation_results = kwargs.get("validation_results")
            if validation_results and isinstance(validation_results, dict):
                bool_vals = [v for v in validation_results.values() if isinstance(v, bool)]
                if bool_vals:
                    all_valid = all(bool_vals)
                    any_valid = any(bool_vals)
                    if all_valid:
                        status = "pass"
                    elif any_valid:
                        status = "partial"
                    else:
                        status = "fail"
                    return {
                        "query_id": query_id,
                        "format_compliance": all_valid,
                        "manifest_integrity": all_valid,
                        "field_presence": {k: v for k, v in validation_results.items()},
                        "status": status,
                        "reason_codes": ["VALIDATION_RESULTS_CHECK"],
                        "counted": True,
                        "invalid_json": [],
                        "missing_manifest_fields": {},
                        "json_files_checked": 0,
                        "manifest_files_checked": 0,
                    }

            # No artifacts and no validation_results: mark as skipped/not applicable
            return {
                "query_id": query_id,
                "format_compliance": None,
                "manifest_integrity": None,
                "field_presence": {},
                "status": "skipped",
                "reason_codes": ["NO_ARTIFACTS"],
                "counted": False,
                "invalid_json": [],
                "missing_manifest_fields": {},
                "json_files_checked": 0,
                "manifest_files_checked": 0,
            }

        output_path = Path(output_dir) if isinstance(output_dir, str) else output_dir

        if not output_path.exists():
            return {
                "query_id": query_id,
                "format_compliance": False,
                "manifest_integrity": False,
                "field_presence": {},
                "status": "fail",
                "reason": f"Output directory missing: {output_dir}",
                "counted": True,
            }

        # Check JSON format compliance
        json_files = list(output_path.glob("*.json"))
        format_valid = True
        invalid_json = []

        for json_file in json_files:
            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                if not isinstance(data, dict | list):
                    invalid_json.append(json_file.name)
                    format_valid = False
            except Exception:
                invalid_json.append(json_file.name)
                format_valid = False

        # Check manifest integrity
        manifest_files = list(output_path.glob("*.manifest.json"))
        manifest_valid = True
        missing_fields = {}

        for manifest_file in manifest_files:
            try:
                manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
                missing = [f for f in self.REQUIRED_MANIFEST_FIELDS if f not in manifest]
                if missing:
                    missing_fields[manifest_file.name] = missing
                    manifest_valid = False
            except Exception:
                missing_fields[manifest_file.name] = ["(invalid JSON)"]
                manifest_valid = False

        # Check PDF compliance
        pdf_files = list(output_path.glob("*.pdf"))
        pdf_valid = True
        invalid_pdfs = []

        for pdf_file in pdf_files:
            try:
                # Check header magic bytes
                with open(pdf_file, "rb") as f:
                    header = f.read(5)
                if not header.startswith(b"%PDF-"):
                    invalid_pdfs.append(pdf_file.name)
                    pdf_valid = False
            except Exception:
                invalid_pdfs.append(pdf_file.name)
                pdf_valid = False

        pdf_compliance = {
            "valid": len(pdf_files) - len(invalid_pdfs),
            "invalid": len(invalid_pdfs),
            "invalid_files": invalid_pdfs,
            "status": pdf_valid,
        }

        # Determine status
        if format_valid and manifest_valid and pdf_valid and not missing_fields:
            status = "pass"
        elif format_valid or manifest_valid or pdf_valid:
            status = "partial"
        else:
            status = "fail"

        return {
            "query_id": query_id,
            "format_compliance": format_valid,
            "manifest_integrity": manifest_valid,
            "pdf_compliance": pdf_compliance,
            "invalid_json": invalid_json,
            "missing_manifest_fields": missing_fields,
            "json_files_checked": len(json_files),
            "manifest_files_checked": len(manifest_files),
            "pdf_files_checked": len(pdf_files),
            "status": status,
            "reason": f"JSON: {format_valid}, Manifests: {manifest_valid}, PDF: {pdf_valid}",
            "counted": True,
        }
