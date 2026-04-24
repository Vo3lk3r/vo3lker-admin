import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _run(cmd: list[str], cwd: Path, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _load_schema(repo: Path) -> dict:
    schema_path = repo / "schemas" / "session_runner_result.schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


def test_session_runner_json_waiting_approval():
    """Runner JSON mode should return waiting_approval with exit 20 when no token is provided."""
    if sys.platform != "win32":
        pytest.skip("session-runner-json tests require Windows (.bat stability gate)")
    if not shutil.which("pwsh"):
        pytest.skip("pwsh not available")
    if not isinstance(Path.cwd().anchor, str) or not Path.cwd().anchor:
        pytest.skip("unexpected runtime environment")

    repo = _repo_root()

    # Ensure gate precondition. If gate fails, this test should not fail with a false negative.
    gate_script = repo / "tools" / "stability_core" / "run" / "STABILITY_CHECK_SILENT.bat"
    if not gate_script.exists():
        pytest.skip("stability gate script not available on this platform")
    gate = _run([str(gate_script)], cwd=repo)
    if gate.returncode != 0:
        pytest.skip("stability gate failed; skipping session-runner-json contract test")

    proc = _run(
        [
            "pwsh",
            "./scripts/ops_cleanup_publish.ps1",
            "-Mode",
            "session-runner-json",
            "-RunnerMode",
            "minimal",
        ],
        cwd=repo,
    )

    assert proc.returncode == 20, f"unexpected exit={proc.returncode}, stderr={proc.stderr}"
    payload = json.loads(proc.stdout)
    schema = _load_schema(repo)
    Draft202012Validator(schema).validate(payload)
    assert payload["exit_code"] == 20
    assert payload["status"] == "waiting_approval"
    assert payload["phase"] == "preview"
    assert payload["mode"] == "minimal"
    assert payload["preview_report"]


def test_session_runner_json_with_approval_token():
    """Runner JSON mode should return ok with exit 0 when approval token is provided."""
    if sys.platform != "win32":
        pytest.skip("session-runner-json tests require Windows (.bat stability gate)")
    if not shutil.which("pwsh"):
        pytest.skip("pwsh not available")
    if not isinstance(Path.cwd().anchor, str) or not Path.cwd().anchor:
        pytest.skip("unexpected runtime environment")

    repo = _repo_root()

    gate_script = repo / "tools" / "stability_core" / "run" / "STABILITY_CHECK_SILENT.bat"
    if not gate_script.exists():
        pytest.skip("stability gate script not available on this platform")
    gate = _run([str(gate_script)], cwd=repo)
    if gate.returncode != 0:
        pytest.skip("stability gate failed; skipping session-runner-json contract test")

    proc = _run(
        [
            "pwsh",
            "./scripts/ops_cleanup_publish.ps1",
            "-Mode",
            "session-runner-json",
            "-RunnerMode",
            "minimal",
            "-ApprovalToken",
            "APPROVED: EXECUTE",
        ],
        cwd=repo,
    )

    assert proc.returncode == 0, f"unexpected exit={proc.returncode}, stderr={proc.stderr}"
    payload = json.loads(proc.stdout)
    schema = _load_schema(repo)
    Draft202012Validator(schema).validate(payload)
    assert payload["exit_code"] == 0
    assert payload["status"] == "ok"
    assert payload["phase"] == "done"
    assert payload["mode"] == "minimal"
    assert payload["preview_report"]
    assert payload["done_report"]


def test_session_runner_json_approval_timeout():
    """Runner JSON mode should return approval_timeout with exit 21 when wait times out."""
    if sys.platform != "win32":
        pytest.skip("session-runner-json tests require Windows (.bat stability gate)")
    if not shutil.which("pwsh"):
        pytest.skip("pwsh not available")
    if not isinstance(Path.cwd().anchor, str) or not Path.cwd().anchor:
        pytest.skip("unexpected runtime environment")

    repo = _repo_root()

    gate_script = repo / "tools" / "stability_core" / "run" / "STABILITY_CHECK_SILENT.bat"
    if not gate_script.exists():
        pytest.skip("stability gate script not available on this platform")
    gate = _run([str(gate_script)], cwd=repo)
    if gate.returncode != 0:
        pytest.skip("stability gate failed; skipping session-runner-json timeout contract test")

    proc = _run(
        [
            "pwsh",
            "./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1",
            "-Mode",
            "minimal",
            "-Json",
            "-WaitForApproval",
            "-ApprovalFile",
            "reports/stability_core/NO_APPROVAL_TOKEN.txt",
            "-ApprovalTimeoutSeconds",
            "2",
            "-PollSeconds",
            "1",
        ],
        cwd=repo,
        timeout=240,
    )

    assert proc.returncode == 21, f"unexpected exit={proc.returncode}, stderr={proc.stderr}"
    payload = json.loads(proc.stdout)
    schema = _load_schema(repo)
    Draft202012Validator(schema).validate(payload)
    assert payload["exit_code"] == 21
    assert payload["status"] == "approval_timeout"
    assert payload["phase"] == "preview"
    assert payload["mode"] == "minimal"
    assert payload["preview_report"]
