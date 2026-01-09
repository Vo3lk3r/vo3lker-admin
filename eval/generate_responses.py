#!/usr/bin/env python3
"""
Generate realistic response data for all evaluation queries (base + edge cases).
Extends responses.json with synthetic responses for edge case scenarios.

Run: python eval/generate_responses.py
"""

import json
from datetime import datetime
from pathlib import Path


def generate_edge_case_responses():
    """Generate response data for edge case scenarios"""

    repo_root = Path(__file__).parent.parent
    queries_path = repo_root / "eval" / "queries.json"
    responses_path = repo_root / "eval" / "responses.json"

    # Load queries
    with open(queries_path) as f:
        queries = json.load(f)

    # Load existing responses
    with open(responses_path) as f:
        responses = json.load(f)

    existing_ids = {r.get("query_id") for r in responses}
    print(f"Existing responses: {len(responses)}")

    # Edge case response templates
    edge_case_templates = {
        "network_timeout": {
            "exit_code": 1,
            "status": "failed",
            "error": "Connection timeout after 3 retries",
            "duration_ms": 15000,
            "steps": ["verify", "ingest_connect_retry", "timeout_error"],
        },
        "db_connection": {
            "exit_code": 1,
            "status": "failed",
            "error": "Connection pool exhausted (1 connections, 5 concurrent requests)",
            "duration_ms": 5000,
            "steps": ["connect", "queue_or_fail"],
        },
        "race_condition": {
            "exit_code": 1,
            "status": "failed",
            "error": "Lock file conflict or serialization timeout",
            "duration_ms": 3000,
            "steps": ["verify_start", "autopilot_start", "lock_detected"],
        },
        "disk_full": {
            "exit_code": 1,
            "status": "failed",
            "error": "No space left on device",
            "duration_ms": 10000,
            "steps": ["verify_partial", "disk_full_error", "cleanup"],
        },
        "corrupted_utf8": {
            "exit_code": 1,
            "status": "failed",
            "error": "Invalid UTF-8 sequence in CSV at line 5",
            "duration_ms": 1000,
            "steps": ["audit_csv_read", "encoding_error"],
        },
        "symlink": {
            "exit_code": 0,
            "status": "partial",
            "warning": "Circular symlink skipped",
            "duration_ms": 2000,
            "steps": ["gather_files", "symlink_detected", "skip"],
        },
        "permission": {
            "exit_code": 1,
            "status": "failed",
            "error": "Access denied: readonly output directory",
            "duration_ms": 500,
            "steps": ["verify_start", "write_output", "permission_error"],
        },
        "malformed_json": {
            "exit_code": 1,
            "status": "failed",
            "error": "JSON decode error at line 15: expected ',' delimiter",
            "duration_ms": 500,
            "steps": ["load_queries", "json_parse_error"],
        },
        "missing_schema": {
            "exit_code": 1,
            "status": "failed",
            "error": "Schema file not found: legal_cases.schema.json",
            "duration_ms": 800,
            "steps": ["audit_load_schema", "schema_missing"],
        },
        "huge_response": {
            "exit_code": 0,
            "status": "success",
            "warning": "Large response (100MB) streamed successfully",
            "duration_ms": 25000,
            "steps": ["load_response", "size_check", "stream_process"],
            "artifacts": 1,
            "counts": 1,
        },
        "unicode": {
            "exit_code": 0,
            "status": "success",
            "warning": "Unicode filenames (CJK/Arabic) handled with UTF-8 encoding",
            "duration_ms": 5000,
            "steps": ["gather_files", "encode_utf8", "create_zip"],
            "artifacts": 15,
            "counts": 1,
        },
        "long_path": {
            "exit_code": 0,
            "status": "success",
            "warning": "Path length 300 chars > MAX_PATH, using UNC prefix",
            "duration_ms": 4000,
            "steps": ["path_length_check", "unc_conversion"],
            "artifacts": 8,
            "counts": 1,
        },
        "empty_input": {
            "exit_code": 0,
            "status": "success",
            "warning": "Input file empty (0 bytes), skipping automation",
            "duration_ms": 100,
            "steps": ["read_input", "empty_file_detected"],
        },
        "duplicate_id": {
            "exit_code": 1,
            "status": "failed",
            "error": "Duplicate case_id found: TEST-001 appears 2 times",
            "duration_ms": 800,
            "steps": ["audit_unique_check", "duplicate_found"],
        },
        "checksum_mismatch": {
            "exit_code": 1,
            "status": "failed",
            "error": "SHA256 mismatch: expected abc123..., got xyz789...",
            "duration_ms": 2000,
            "steps": ["verify_manifest", "checksum_mismatch"],
        },
        "missing_artifact": {
            "exit_code": 0,
            "status": "success",
            "warning": "Artifact path missing, skipping case-pack-generation",
            "duration_ms": 1500,
            "steps": ["case_pack_gather", "artifact_missing_detected"],
        },
        "concurrent_zip": {
            "exit_code": 0,
            "status": "success",
            "message": "Both statepack zip files created with unique timestamps",
            "duration_ms": 8000,
            "steps": ["statepack_write_1", "statepack_write_2_delayed", "rename"],
            "artifacts": 2,
            "counts": 2,
        },
        "temp_cleanup": {
            "exit_code": 0,
            "status": "success",
            "warning": "Temp folder cleanup incomplete (PDF file locked), will retry",
            "duration_ms": 12000,
            "steps": ["render_complete", "cleanup_temp", "locked_file_warning"],
        },
        "rate_limit": {
            "exit_code": 1,
            "status": "failed",
            "error": "Rate limit exceeded (HTTP 429) after 3 exponential backoff retries",
            "duration_ms": 7000,
            "steps": ["ingest_api_call", "rate_limit_429", "exponential_backoff"],
        },
        "memory_spike": {
            "exit_code": 1,
            "status": "failed",
            "error": "Out of memory: requested 1GB allocation, only 512MB available",
            "duration_ms": 5000,
            "steps": ["read_input", "memory_limit_exceeded"],
        },
        "missing_schema_case": {
            "exit_code": 1,
            "status": "failed",
            "error": "Validation schema not found: inventory.schema.json",
            "duration_ms": 1200,
            "steps": ["case_pack_validate", "schema_not_found"],
        },
        "recursive_folder": {
            "exit_code": 0,
            "status": "success",
            "warning": "Deep nesting detected (depth=10), using iterative approach",
            "duration_ms": 3500,
            "steps": ["gather_recursive", "depth_limit_check"],
            "artifacts": 120,
            "counts": 1,
        },
        "concurrent_eval": {
            "exit_code": 0,
            "status": "success",
            "message": "Both evaluation runs merged via temp file coordination",
            "duration_ms": 9000,
            "steps": ["eval_start_1", "eval_start_2", "temp_file_merge"],
            "artifacts": 1,
            "counts": 1,
        },
        "invalid_metadata": {
            "exit_code": 1,
            "status": "failed",
            "error": "Invalid date format in legal_cases.csv row 12: 'invalid-date' (expected YYYY-MM-DD)",
            "duration_ms": 600,
            "steps": ["validate_metadata", "date_format_error"],
        },
        "stale_lock": {
            "exit_code": 0,
            "status": "success",
            "warning": "Stale lock file detected (PID 99999 not found), lock removed",
            "duration_ms": 800,
            "steps": ["check_lock", "stale_lock_detected", "proceed"],
        },
        "missing_response": {
            "exit_code": 1,
            "status": "failed",
            "error": "Missing response for query_id: edgecase_eval_missing_response_025",
            "duration_ms": 300,
            "steps": ["load_responses", "missing_response"],
        },
        "patch_size_limit": {
            "exit_code": 1,
            "status": "failed",
            "error": "Patch exceeds size limit",
            "duration_ms": 900,
            "steps": ["patches_size_guard", "guard_failed"],
        },
        "denylist_nested": {
            "exit_code": 1,
            "status": "failed",
            "error": "denylist: input path under output/",
            "duration_ms": 200,
            "steps": ["scan_input", "denylist_hit"],
        },
        "manifest_missing": {
            "exit_code": 1,
            "status": "failed",
            "error": "statepack manifest missing",
            "duration_ms": 1200,
            "steps": ["statepack", "manifest_missing"],
        },
    }

    # Map edge case query IDs to templates
    template_mapping = {
        "edgecase_network_timeout_001": "network_timeout",
        "edgecase_db_connection_002": "db_connection",
        "edgecase_race_condition_001": "race_condition",
        "edgecase_disk_full_003": "disk_full",
        "edgecase_corrupted_csv_004": "corrupted_utf8",
        "edgecase_circular_symlink_005": "symlink",
        "edgecase_permission_denied_006": "permission",
        "edgecase_json_malformed_007": "malformed_json",
        "edgecase_missing_schema_008": "missing_schema",
        "edgecase_huge_response_009": "huge_response",
        "edgecase_unicode_filenames_010": "unicode",
        "edgecase_very_long_path_011": "long_path",
        "edgecase_empty_input_file_012": "empty_input",
        "edgecase_duplicate_case_id_013": "duplicate_id",
        "edgecase_manifest_checksum_mismatch_014": "checksum_mismatch",
        "edgecase_missing_artifact_015": "missing_artifact",
        "edgecase_concurrent_statepack_016": "concurrent_zip",
        "edgecase_temp_cleanup_fail_017": "temp_cleanup",
        "edgecase_connector_api_rate_limit_018": "rate_limit",
        "edgecase_memory_spike_019": "memory_spike",
        "edgecase_case_pack_missing_schema_020": "missing_schema_case",
        "edgecase_recursive_case_folder_021": "recursive_folder",
        "edgecase_concurrent_evaluation_022": "concurrent_eval",
        "edgecase_invalid_case_metadata_023": "invalid_metadata",
        "edgecase_stale_lock_file_024": "stale_lock",
        "edgecase_eval_missing_response_025": "missing_response",
        "edgecase_patch_size_guard_026": "patch_size_limit",
        "edgecase_blocklist_nested_027": "denylist_nested",
        "edgecase_statepack_manifest_missing_028": "manifest_missing",
    }

    # Generate responses for edge cases
    new_count = 0
    for query_id, template_key in template_mapping.items():
        if query_id in existing_ids:
            continue

        template = edge_case_templates.get(template_key, {})
        response = {
            "query_id": query_id,
            "command_type": query_id.split("_")[1],  # extract: network, db, race, etc.
            "exit_code": template.get("exit_code", 0),
            "status": template.get("status", "unknown"),
            "error": template.get("error"),
            "warning": template.get("warning"),
            "message": template.get("message"),
            "duration_ms": template.get("duration_ms", 1000),
            "steps": template.get("steps", []),
            "artifacts": template.get("artifacts", 0),
            "counts": template.get("counts", 0),
            "timestamp": datetime.now().isoformat(),
        }

        # Clean up None values
        response = {k: v for k, v in response.items() if v is not None}
        responses.append(response)
        new_count += 1

    # Save updated responses
    with open(responses_path, "w") as f:
        json.dump(responses, f, indent=2, ensure_ascii=False)

    print(f"Generated: {new_count} new edge case responses")
    print(f"Total responses: {len(responses)}")
    print(f"Saved to {responses_path}")


if __name__ == "__main__":
    generate_edge_case_responses()
