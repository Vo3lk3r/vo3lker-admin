from __future__ import annotations

import json
import subprocess
import sys
import uuid
from pathlib import Path

POLICY_TEXT = """default: deny

deny:
  - pattern: "**/.env*"
    reason: "Environment files may contain secrets."
  - pattern: "**/state/**"
    reason: "State artifacts are internal runtime data."
  - pattern: "**/config/**"
    reason: "Config files are internal unless explicitly templated."
  - pattern: "**/reports/**"
    reason: "Reports may contain sensitive internal context."
  - pattern: "**/runtime/**"
    reason: "Runtime artifacts are not publishable."
  - pattern: "**/imports/**"
    reason: "Imported source data is not publishable."
  - pattern: "**/Downloads_von_ChatGPT/**"
    reason: "Downloaded workspace artifacts are not publishable."

deny_exceptions:
  - pattern: "**/config.example*"
    reason: "Example configs are safe templates."

allow_publish:
  - pattern: "exports/public/**"
    reason: "Primary explicit publish export zone."
  - pattern: "docs/public/**"
    reason: "Optional public docs zone."
  - pattern: "README.md"
    reason: "Root project overview is publishable."
  - pattern: "LICENSE"
    reason: "License file is publishable."
  - pattern: "docs/runbooks/**"
    reason: "Runbooks can be published when explicitly selected."
"""


def _setup_repo(base: Path) -> Path:
    repo = base / "repo"
    (repo / "policies").mkdir(parents=True)
    (repo / "tools").mkdir(parents=True)
    (repo / "exports" / "public").mkdir(parents=True)
    (repo / "reports").mkdir(parents=True)
    (repo / "policies" / "publish_policy.yml").write_text(POLICY_TEXT, encoding="utf-8")
    return repo


def _run_guard(repo: Path) -> subprocess.CompletedProcess[str]:
    script = Path(__file__).resolve().parents[1] / "tools" / "publish_guard.py"
    return subprocess.run(
        [sys.executable, str(script), "--repo", str(repo)],
        text=True,
        capture_output=True,
        check=False,
    )


def _local_test_root() -> Path:
    root = Path.cwd() / ".tmp_tests" / "publish_guard_tests" / str(uuid.uuid4())
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_denied_patterns_block() -> None:
    repo = _setup_repo(_local_test_root())
    (repo / "exports" / "public" / ".env.secret").write_text("x", encoding="utf-8")
    result = _run_guard(repo)

    assert result.returncode == 1
    assert "FAIL" in result.stdout
    inventory = (repo / "reports" / "publish_guard" / "PUBLISH_INVENTORY.txt").read_text(encoding="utf-8")
    assert "[BLOCK]" in inventory


def test_allow_patterns_pass() -> None:
    repo = _setup_repo(_local_test_root())
    (repo / "exports" / "public" / "release.txt").write_text("safe", encoding="utf-8")
    result = _run_guard(repo)

    assert result.returncode == 0
    assert "PASS" in result.stdout
    context = json.loads((repo / "reports" / "publish_guard" / "CONTEXT_USED.json").read_text(encoding="utf-8"))
    assert context["violations_count"] == 0


def test_blocked_docs_produce_stubs() -> None:
    repo = _setup_repo(_local_test_root())
    (repo / "exports" / "public" / "release.txt").write_text("safe", encoding="utf-8")
    (repo / "reports" / "internal.md").write_text("internal", encoding="utf-8")
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs" / "private.md").write_text("private", encoding="utf-8")

    result = _run_guard(repo)
    assert result.returncode == 0

    blocked = (repo / "reports" / "publish_guard" / "BLOCKED_DOCS.md").read_text(encoding="utf-8")
    assert "reports/internal.md" in blocked
    assert "docs/private.md" in blocked
    assert "stub: This document is intentionally excluded from publish scope." in blocked
