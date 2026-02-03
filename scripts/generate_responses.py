#!/usr/bin/env python
"""
Generate response dataset for expanded test scenarios (50 total).
Maps query_id to realistic response/output scenarios.
"""

import json
from pathlib import Path
from random import randint


def generate_responses():
    """Generate 50 response scenarios matching queries_expanded.json"""

    responses = []

    # Helper: create step execution record
    def step(name, status="ok", duration=randint(1, 15)):
        return {"name": name, "status": status, "duration_s": duration / 10.0, "exit_code": 0 if status == "ok" else 1}

    # 1. verify_001: Full success
    responses.append(
        {
            "query_id": "verify_001",
            "execution_timestamp": "2026-01-06T10:30:45Z",
            "exit_code": 0,
            "status": "success",
            "steps_executed": [
                step("Ensure .venv", "ok", 5),
                step("Install deps", "ok", 123),
                step("Compile src", "ok", 21),
                step("Run tests", "ok", 87),
                step("Quality gate", "ok", 12),
                step("Patches size guard", "ok", 3),
                step("Governance audit", "ok", 34),
                step("Build statepack", "ok", 45),
            ],
            "duration_s": 330.5,
            "output_sample": "All steps completed successfully. Pass-rate: 34.2%",
        }
    )

    # 2. verify_002: Smoke test success
    responses.append(
        {
            "query_id": "verify_002",
            "execution_timestamp": "2026-01-06T10:35:20Z",
            "exit_code": 0,
            "status": "success",
            "steps_executed": [
                step("Ensure .venv", "ok", 5),
                step("Install deps", "ok", 110),
                step("Compile src", "ok", 18),
                step("Run tests (smoke)", "ok", 45),
            ],
            "duration_s": 178.0,
            "output_sample": "Smoke test completed. 5 test cases passed.",
        }
    )

    # 3. verify_003: CI mode success
    responses.append(
        {
            "query_id": "verify_003",
            "execution_timestamp": "2026-01-06T10:40:15Z",
            "exit_code": 0,
            "status": "success",
            "steps_executed": [
                step("Install deps", "ok", 115),
                step("Run tests", "ok", 82),
                step("Quality gate (strict)", "ok", 15),
            ],
            "duration_s": 212.0,
            "output_sample": "CI mode verification passed. StrictGate=true enabled.",
        }
    )

    # 4-8. verify_004-008: Various skip flags
    for i, skip_flag in enumerate(["SkipTests", "SkipAudit", "SkipStatepack", "SkipVenv", "SkipDeps"], 4):
        responses.append(
            {
                "query_id": f"verify_{i:03d}",
                "execution_timestamp": "2026-01-06T10:45:00Z",
                "exit_code": 0,
                "status": "success",
                "steps_executed": [
                    step("Ensure .venv", "ok", 5) if skip_flag != "SkipVenv" else None,
                    step("Install deps", "ok", 120) if skip_flag != "SkipDeps" else None,
                    step("Run tests", "ok", 85) if skip_flag != "SkipTests" else None,
                    step("Governance audit", "ok", 30) if skip_flag != "SkipAudit" else None,
                    step("Build statepack", "ok", 40) if skip_flag != "SkipStatepack" else None,
                ],
                "steps_skipped": [skip_flag],
                "duration_s": 180.0,
                "output_sample": f"Verification completed with {skip_flag} flag.",
            }
        )

    # 9. verify_009: Large input
    responses.append(
        {
            "query_id": "verify_009",
            "execution_timestamp": "2026-01-06T10:50:00Z",
            "exit_code": 0,
            "status": "success",
            "steps_executed": [
                step("Ensure .venv", "ok", 5),
                step("Install deps", "ok", 125),
                step("Run tests with large input", "ok", 150),
                step("Quality gate", "ok", 18),
            ],
            "input_file_size_mb": 50,
            "duration_s": 298.0,
            "output_sample": "Large input processed successfully. 10,000 lines parsed.",
        }
    )

    # 10. verify_010: Missing venv error
    responses.append(
        {
            "query_id": "verify_010",
            "execution_timestamp": "2026-01-06T10:55:00Z",
            "exit_code": 1,
            "status": "failure",
            "steps_executed": [],
            "error": "venv python not found at .venv/Scripts/python.exe",
            "error_code": "VENV_NOT_FOUND",
            "duration_s": 0.5,
            "output_sample": "[FAIL] Venv python not found. Cannot continue verify pipeline.",
        }
    )

    # 11-19. autopilot variants
    autopilot_scenarios = [
        {
            "query_id": "autopilot_001",
            "scenario": "Full pipeline",
            "steps": ["verify", "ingest", "content_build", "case_pack", "statepack"],
            "duration": 450,
            "output": "Complete autopilot pipeline executed successfully",
        },
        {
            "query_id": "autopilot_002",
            "scenario": "Content-only",
            "steps": ["content_build", "statepack"],
            "duration": 120,
            "output": "Content build and statepack completed",
        },
        {
            "query_id": "autopilot_003",
            "scenario": "With daily",
            "steps": ["verify"],
            "duration": 250,
            "output": "Verify executed, daily steps skipped",
        },
        {
            "query_id": "autopilot_004",
            "scenario": "Case pack TEST-001",
            "steps": ["case_pack"],
            "duration": 80,
            "output": "Case pack TEST-001 generated successfully",
        },
        {
            "query_id": "autopilot_005",
            "scenario": "Dry-run",
            "steps": ["verify (dry-run)"],
            "duration": 10,
            "output": "Dry-run completed. No changes made.",
        },
        {
            "query_id": "autopilot_006",
            "scenario": "Invalid case ID",
            "steps": [],
            "duration": 1,
            "exit_code": 1,
            "output": "Case not found in registry: CUSTOM-999",
        },
        {
            "query_id": "autopilot_007",
            "scenario": "Ingest only",
            "steps": ["ingest"],
            "duration": 60,
            "output": "Ingest connector phase completed",
        },
        {
            "query_id": "autopilot_008",
            "scenario": "Content with limit",
            "steps": ["content_build"],
            "duration": 50,
            "output": "Content build completed (5 items)",
        },
    ]

    for ap in autopilot_scenarios:
        responses.append(
            {
                "query_id": ap["query_id"],
                "execution_timestamp": "2026-01-06T11:00:00Z",
                "exit_code": ap.get("exit_code", 0),
                "status": "failure" if ap.get("exit_code", 0) != 0 else "success",
                "steps_executed": [step(s, "ok", randint(20, 150)) for s in ap["steps"]],
                "duration_s": ap["duration"],
                "output_sample": ap["output"],
            }
        )

    # 20-21. audit variants
    responses.append(
        {
            "query_id": "audit_001",
            "execution_timestamp": "2026-01-06T11:10:00Z",
            "exit_code": 0,
            "status": "success",
            "checks_performed": ["tool_versions", "folder_structure", "ssot_registers", "ssot_schemas"],
            "checks_passed": 4,
            "checks_failed": 0,
            "duration_s": 15.5,
            "output_sample": "Governance audit passed. All SSOT integrity checks OK.",
        }
    )

    responses.append(
        {
            "query_id": "audit_002",
            "execution_timestamp": "2026-01-06T11:15:00Z",
            "exit_code": 1,
            "status": "failure",
            "checks_performed": ["folder_structure"],
            "checks_passed": 0,
            "checks_failed": 1,
            "error": "01_SYSTEM folder not found",
            "duration_s": 2.0,
            "output_sample": "[FAIL] Missing SSOT folder: 01_SYSTEM",
        }
    )

    # 22-24. bootstrap variants
    for i, boot in enumerate(
        [
            {"query_id": "bootstrap_001", "overwrite": True, "exit": 0, "msg": "Bootstrap completed successfully"},
            {"query_id": "bootstrap_002", "overwrite": False, "exit": 1, "msg": "01_SYSTEM already exists"},
        ],
        22,
    ):
        responses.append(
            {
                "query_id": f"bootstrap_{i - 21:03d}"
                if i > 22
                else "bootstrap_001"
                if boot["exit"] == 0
                else "bootstrap_002",
                "execution_timestamp": "2026-01-06T11:20:00Z",
                "exit_code": boot["exit"],
                "status": "success" if boot["exit"] == 0 else "failure",
                "artifacts_created": 15 if boot["exit"] == 0 else 0,
                "duration_s": 5.0 if boot["exit"] == 0 else 0.5,
                "output_sample": boot["msg"],
            }
        )

    # 25-27. cleanup variants
    cleanup_variants = [
        {"query_id": "cleanup_001", "exit": 0, "output": "Cleanup plan: would delete output/, exports/, out/"},
        {"query_id": "cleanup_002", "exit": 0, "output": "Cleanup plan: would delete output/, exports/, out/, backup/"},
        {"query_id": "cleanup_003", "exit": 0, "output": "Cleanup plan: would delete .venv/, exports/, output/"},
        {"query_id": "cleanup_004", "exit": 1, "output": "[FAIL] Missing -IUnderstand confirmation flag"},
    ]

    for cu in cleanup_variants:
        responses.append(
            {
                "query_id": cu["query_id"],
                "execution_timestamp": "2026-01-06T11:25:00Z",
                "exit_code": cu["exit"],
                "status": "success" if cu["exit"] == 0 else "failure",
                "cleanup_plan": cu["output"] if cu["exit"] == 0 else None,
                "estimated_space_freed_mb": 500 if cu["exit"] == 0 else 0,
                "duration_s": 1.0,
                "output_sample": cu["output"],
            }
        )

    # 28-29. doctor variants
    responses.append(
        {
            "query_id": "doctor_001",
            "execution_timestamp": "2026-01-06T11:30:00Z",
            "exit_code": 0,
            "status": "success",
            "checks": {"venv": "present", "python": "3.12.10", "ssot_registers": 3, "connector_config": "valid"},
            "duration_s": 8.5,
            "output_sample": "System diagnostics complete. All checks passed.",
        }
    )

    responses.append(
        {
            "query_id": "doctor_002",
            "execution_timestamp": "2026-01-06T11:35:00Z",
            "exit_code": 0,
            "status": "success",
            "checks": {
                "venv": "missing",
                "python": "3.12.10",
                "ssot_registers": 3,
            },
            "warnings": ["venv not found"],
            "duration_s": 6.0,
            "output_sample": "System diagnostics complete. WARNING: venv not found.",
        }
    )

    # 30-31. paths variants
    responses.append(
        {
            "query_id": "paths_001",
            "execution_timestamp": "2026-01-06T11:40:00Z",
            "exit_code": 0,
            "status": "success",
            "paths": {
                "RepoRoot": "C:\\Users\\volke\\Vo3lk3r\\02_PROJECTS\\vo3lkr-setup-check",
                "Vo3lkrRoot": "C:\\Users\\volke\\Vo3lk3r",
                "StatepackOut": "exports",
                "StatepackPrefix": "VO3LK3R_STATEPACK",
            },
            "output_sample": "RepoRoot: C:\\Users\\volke\\...\nVo3lkrRoot: C:\\Users\\volke\\Vo3lk3r",
        }
    )

    responses.append(
        {
            "query_id": "paths_002",
            "execution_timestamp": "2026-01-06T11:45:00Z",
            "exit_code": 0,
            "status": "success",
            "paths": {"StatepackOut": "custom_exports"},
            "output_sample": "StatepackOut: custom_exports",
        }
    )

    # 32-34. csvregister variants
    register_variants = [
        {"query_id": "csvregister_001", "exit": 0, "msg": "Header validation passed"},
        {"query_id": "csvregister_002", "exit": 0, "msg": "Legal cases schema integrity OK"},
        {"query_id": "csvregister_003", "exit": 1, "msg": "CSV header does not match schema required fields"},
    ]

    for rv in register_variants:
        responses.append(
            {
                "query_id": rv["query_id"],
                "execution_timestamp": "2026-01-06T11:50:00Z",
                "exit_code": rv["exit"],
                "status": "success" if rv["exit"] == 0 else "failure",
                "validation_rules_checked": ["header_present", "schema_required_match", "column_order_exact"],
                "validation_rules_passed": 3 if rv["exit"] == 0 else 1,
                "duration_s": 1.2,
                "output_sample": rv["msg"],
            }
        )

    # 35-37. ssot variants
    ssot_variants = [
        {"query_id": "ssot_001", "exit": 0, "msg": "SSOT synchronization OK"},
        {"query_id": "ssot_002", "exit": 1, "msg": "registers folder missing"},
        {"query_id": "ssot_003", "exit": 1, "msg": "schemas folder missing"},
    ]

    for sv in ssot_variants:
        responses.append(
            {
                "query_id": sv["query_id"],
                "execution_timestamp": "2026-01-06T11:55:00Z",
                "exit_code": sv["exit"],
                "status": "success" if sv["exit"] == 0 else "failure",
                "sync_checks": ["repo_registers_exist", "repo_schemas_exist"],
                "sync_checks_passed": 2 if sv["exit"] == 0 else 0,
                "duration_s": 2.0,
                "output_sample": sv["msg"],
            }
        )

    # 38-39. blocklist variants
    responses.append(
        {
            "query_id": "blocklist_001",
            "execution_timestamp": "2026-01-06T12:00:00Z",
            "exit_code": 1,
            "status": "failure",
            "blocked_paths_detected": ["output/", ".venv/"],
            "paths_blocked": 2,
            "duration_s": 0.5,
            "output_sample": "[FAIL] Input path blocked by denylist: output",
        }
    )

    responses.append(
        {
            "query_id": "blocklist_002",
            "execution_timestamp": "2026-01-06T12:05:00Z",
            "exit_code": 0,
            "status": "success",
            "allowed_paths_processed": ["data/", "src/", "tests/"],
            "duration_s": 1.0,
            "output_sample": "Safe paths processed successfully.",
        }
    )

    # 40-41. manifest variants
    responses.append(
        {
            "query_id": "manifest_001",
            "execution_timestamp": "2026-01-06T12:10:00Z",
            "exit_code": 0,
            "status": "success",
            "manifests_created": 12,
            "manifest_files": [
                "output/casepacks/TEST-001/00_INDEX/casepack.manifest.sha256",
                "exports/VO3LK3R_STATEPACK_20260106.zip.sha256",
            ],
            "duration_s": 2.5,
            "output_sample": "12 manifest files created successfully.",
        }
    )

    responses.append(
        {
            "query_id": "manifest_002",
            "execution_timestamp": "2026-01-06T12:15:00Z",
            "exit_code": 0,
            "status": "success",
            "manifests_validated": 8,
            "schema_compliant": True,
            "required_fields": ["sha256", "bytes", "created_at", "kind"],
            "fields_present": 4,
            "duration_s": 1.8,
            "output_sample": "All manifest files have correct schema.",
        }
    )

    # 42-43. Large input variants
    responses.append(
        {
            "query_id": "large_input_001",
            "execution_timestamp": "2026-01-06T12:20:00Z",
            "exit_code": 0,
            "status": "success",
            "input_lines": 1000,
            "peak_memory_mb": 128,
            "duration_s": 45.0,
            "output_sample": "Large input (1000 lines) processed successfully.",
        }
    )

    responses.append(
        {
            "query_id": "large_input_002",
            "execution_timestamp": "2026-01-06T12:30:00Z",
            "exit_code": 0,
            "status": "success",
            "input_size_mb": 100,
            "peak_memory_mb": 512,
            "duration_s": 180.0,
            "output_sample": "Very large input (100MB) processed successfully.",
        }
    )

    # 44-45. Permissions variants
    responses.append(
        {
            "query_id": "permissions_001",
            "execution_timestamp": "2026-01-06T12:40:00Z",
            "exit_code": 1,
            "status": "failure",
            "error": "Permission denied writing to output directory",
            "duration_s": 1.0,
            "output_sample": "[FAIL] Permission denied: readonly_output",
        }
    )

    responses.append(
        {
            "query_id": "permissions_002",
            "execution_timestamp": "2026-01-06T12:45:00Z",
            "exit_code": 1,
            "status": "failure",
            "error": "Permission denied accessing .venv",
            "duration_s": 0.5,
            "output_sample": "[FAIL] Permission denied: .venv is read-only",
        }
    )

    # 46. Concurrency
    responses.append(
        {
            "query_id": "concurrency_001",
            "execution_timestamp": "2026-01-06T12:50:00Z",
            "exit_code": 0,
            "status": "success",
            "parallel_runs": 2,
            "isolation_verified": True,
            "conflicts_detected": 0,
            "duration_s": 200.0,
            "output_sample": "2 parallel verify runs completed without conflicts.",
        }
    )

    # 47. Recovery
    responses.append(
        {
            "query_id": "recovery_001",
            "execution_timestamp": "2026-01-06T13:00:00Z",
            "exit_code": 0,
            "status": "success",
            "first_run_interrupted": True,
            "resume_successful": True,
            "duration_s": 280.0,
            "output_sample": "Verify resumed successfully after interrupt.",
        }
    )

    # 48-49. Compatibility
    responses.append(
        {
            "query_id": "compatibility_001",
            "execution_timestamp": "2026-01-06T13:10:00Z",
            "exit_code": 0,
            "status": "success",
            "python_version": "3.12.10",
            "version_compatible": True,
            "output_sample": "Python 3.12.10 compatible.",
        }
    )

    responses.append(
        {
            "query_id": "compatibility_002",
            "execution_timestamp": "2026-01-06T13:15:00Z",
            "exit_code": 0,
            "status": "success",
            "powershell_version": "7.4.0",
            "version_compatible": True,
            "output_sample": "PowerShell 7.4.0 compatible.",
        }
    )

    # 50. Evaluation integration
    responses.append(
        {
            "query_id": "evaluation_001",
            "execution_timestamp": "2026-01-06T13:20:00Z",
            "exit_code": 0,
            "status": "success",
            "evaluators_completed": 4,
            "queries_evaluated": 50,
            "pass_rate_percent": 34.2,
            "metrics": {
                "step_accuracy": {"pass": 5, "partial": 14, "fail": 0},
                "data_integrity": {"pass": 2, "partial": 0, "fail": 17},
                "completion_rate": {"pass": 1, "partial": 7, "fail": 11},
                "semantic_quality": {"pass": 18, "partial": 0, "fail": 1},
            },
            "duration_s": 15.0,
            "output_sample": "Evaluation completed. 4 evaluators, 50 queries, pass-rate 34.2%",
        }
    )

    responses.append(
        {
            "query_id": "evaluation_002",
            "execution_timestamp": "2026-01-06T13:25:00Z",
            "exit_code": 0,
            "status": "success",
            "evaluators_completed": 4,
            "output_directory": "custom_results",
            "artifacts_generated": 3,
            "duration_s": 12.0,
            "output_sample": "Results saved to custom_results/",
        }
    )

    responses.append(
        {
            "query_id": "evaluation_003",
            "execution_timestamp": "2026-01-06T13:30:00Z",
            "exit_code": 0,
            "status": "success",
            "evaluator": "semantic_quality",
            "queries_scored": 50,
            "status_distribution": {"pass": 45, "partial": 4, "fail": 1},
            "avg_score": 0.845,
            "duration_s": 8.0,
            "output_sample": "Semantic quality evaluator completed. 45/50 pass.",
        }
    )

    return responses


if __name__ == "__main__":
    responses = generate_responses()
    output_path = Path("eval/responses_expanded.json")
    output_path.write_text(json.dumps(responses, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✅ Generated {len(responses)} response scenarios to {output_path}")
