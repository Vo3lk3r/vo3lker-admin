"""Tests for evaluator profile loading and policy enforcement."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from eval.run_evaluators import _apply_profile_policy, _load_profile


def test_load_profile_by_name():
    temp_root = Path(".pytest_tmp_agent_profiles") / f"eval_profile_test_{uuid.uuid4().hex}"
    try:
        temp_root.mkdir(parents=True, exist_ok=True)
        profile_dir = temp_root / "profiles"
        profile_dir.mkdir()
        profile_path = profile_dir / "domain_a.json"
        profile_path.write_text(
            json.dumps(
                {
                    "name": "domain_a",
                    "include_evaluators": ["data_integrity", "completion_rate"],
                    "required_status": {"data_integrity": "pass"},
                }
            ),
            encoding="utf-8",
        )

        profile = _load_profile("domain_a", profile_dir)
        assert profile is not None
        assert profile["name"] == "domain_a"
        assert profile["_profile_path"].endswith("domain_a.json")
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def test_apply_profile_policy_marks_fail_on_violation():
    results = {
        "evaluators": {
            "data_integrity": {"status": "pass"},
            "completion_rate": {"status": "partial"},
        },
        "overall_status": "pass",
    }
    profile = {
        "name": "strict_profile",
        "required_status": {
            "data_integrity": "pass",
            "completion_rate": "pass",
        },
    }

    _apply_profile_policy(results, profile)

    assert results["overall_status"] == "fail"
    assert results["profile_policy"]["ok"] is False
    assert len(results["profile_policy"]["violations"]) == 1
    assert results["profile_policy"]["violations"][0]["evaluator"] == "completion_rate"
