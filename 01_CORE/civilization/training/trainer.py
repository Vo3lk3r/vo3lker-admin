from __future__ import annotations

from pathlib import Path
from typing import Any

from civilization.civ_common import ROOT, append_text_log, audit_event, now_iso, read_json

PLAYBOOKS_DIR = ROOT / "01_CORE" / "civilization" / "training" / "playbooks"
TEST_SUITES_DIR = ROOT / "01_CORE" / "civilization" / "training" / "test_suites"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "civ_engine.log"


def validate_training_assets() -> dict[str, Any]:
    issues: list[str] = []
    for role_dir in sorted(PLAYBOOKS_DIR.iterdir() if PLAYBOOKS_DIR.exists() else []):
        if not role_dir.is_dir():
            continue
        playbook = role_dir / "playbook.md"
        if not playbook.exists():
            issues.append(f"missing_playbook:{role_dir.name}")
        suite = TEST_SUITES_DIR / role_dir.name / "tests.json"
        if not suite.exists():
            issues.append(f"missing_tests:{role_dir.name}")
        else:
            data = read_json(suite, {"scenarios": []})
            scenarios = data.get("scenarios", []) if isinstance(data, dict) else []
            if not isinstance(scenarios, list) or not scenarios:
                issues.append(f"empty_tests:{role_dir.name}")

    result = {
        "checked_at": now_iso(),
        "ok": len(issues) == 0,
        "issues": issues,
    }
    append_text_log(LOG_FILE, f"training_validation ok={result['ok']} issues={len(issues)}")
    audit_event("training_validation", result)
    return result
