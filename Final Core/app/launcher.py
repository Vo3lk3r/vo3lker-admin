from __future__ import annotations

import subprocess
from pathlib import Path


def autopilot_off(repo_root: Path) -> bool:
    return (repo_root / "AUTOPILOT_OFF").exists()


def approve_gate_c(repo_root: Path) -> bool:
    return (repo_root / "APPROVE_GATE_C").exists()


def risk_level(r: str) -> int:
    try:
        return int(str(r).upper().replace("R", "").strip())
    except Exception:
        return 99


def launch_in_terminal(paths: dict, repo_root: Path, title: str, cmd_list: list[str]) -> None:
    use_wt = bool(paths.get("use_windows_terminal", True))
    wt = paths.get("wt", "wt")
    cmd_str = " ".join(cmd_list)
    if use_wt:
        subprocess.Popen(
            [wt, "-w", "0", "new-tab", "--title", title, "cmd", "/k", f'cd /d "{repo_root}" && {cmd_str}'],
            cwd=str(repo_root),
        )
    else:
        subprocess.Popen(["cmd", "/k", f'cd /d "{repo_root}" && {cmd_str}'], cwd=str(repo_root))


def set_flag(repo_root: Path, name: str, on: bool) -> None:
    p = repo_root / name
    if on:
        p.write_text("", encoding="utf-8")
    else:
        if p.exists():
            p.unlink()
