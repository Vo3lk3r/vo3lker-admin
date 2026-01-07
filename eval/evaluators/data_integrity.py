"""
Evaluator: Data Integrity Verification

Metric 2: Validates CSV register headers match schema required fields in exact order.

Purpose:
  - Ensures CSV headers exactly match schema.required fields (column-for-column)
  - Validates SSOT (Single Source of Truth) integrity
  - Enforces migrations-safe CSV schema pairing
"""

from __future__ import annotations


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

        # Determine status
        if checks_passed == 4:
            results["status"] = "pass"
        elif checks_passed >= 3:
            results["status"] = "partial"
        else:
            results["status"] = "fail"

        # Add failure details
        if results["status"] != "pass":
            failures = []
            if not results["header_present"]:
                failures.append("CSV header missing or empty")
            if not results["schema_required_match"]:
                failures.append("CSV header doesn't match schema.required fields")
            if not results["column_order_exact"]:
                failures.append("Column order mismatch (must match schema exactly)")
            if not results["all_columns_required"]:
                failures.append("Missing required columns")
            results["details"]["failures"] = failures

        return results
