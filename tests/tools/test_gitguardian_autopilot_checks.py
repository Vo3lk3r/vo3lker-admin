from __future__ import annotations

from pathlib import Path

from tools.gitguardian_autopilot.guardian import CmdResult, Guardian


def _make_repo(tmp_path: Path) -> Guardian:
    (tmp_path / ".git").mkdir(parents=True, exist_ok=True)
    return Guardian(tmp_path)


def test_run_checks_returns_structured_metadata(tmp_path: Path, monkeypatch) -> None:
    g = _make_repo(tmp_path)
    g.config["checks"] = {
        "run_compileall": True,
        "run_pytest": False,
        "run_ruff": False,
        "timeout_seconds": 123,
    }

    calls: list[tuple[tuple[str, ...], int | None]] = []

    def fake_run(args: list[str], check: bool = False, timeout: int | None = None) -> CmdResult:
        calls.append((tuple(args), timeout))
        return CmdResult(True, "ok", "", 0)

    monkeypatch.setattr(g, "_run", fake_run)
    out = g._run_checks()

    assert len(out) == 1
    item = out[0]
    assert item["name"] == "compileall"
    assert item["ok"] is True
    assert item["code"] == 0
    assert isinstance(item["duration_ms"], int)
    assert item["cmd"][1:3] == ["-m", "compileall"]
    assert calls and calls[0][1] == 123
