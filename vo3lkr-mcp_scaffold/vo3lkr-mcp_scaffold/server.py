from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "Vo3lk3r Orchestrator",
    json_response=True,
)

# ---- Safety guardrails (no arbitrary shell) ---------------------------------

ALLOWED_COMMANDS = {
    "doctor": ["doctor"],
    "doctor_install": ["doctor:install"],
    "meta_governor": ["meta:governor"],
}

@dataclass
class CmdResult:
    ok: bool
    exit_code: int
    stdout: str
    stderr: str
    cmd: List[str]
    cwd: str


def _run_pwsh(repo_root: str, args: List[str], timeout_s: int = 900) -> CmdResult:
    """
    Execute vo3lkr.ps1 with a fixed subcommand list.
    Uses argument arrays (no shell=True) to avoid quoting/injection issues.
    """
    repo_root = os.path.abspath(repo_root)

    script = os.path.join(repo_root, "vo3lkr.ps1")
    if not os.path.isfile(script):
        return CmdResult(
            ok=False,
            exit_code=2,
            stdout="",
            stderr=f"vo3lkr.ps1 not found at: {script}",
            cmd=[],
            cwd=repo_root,
        )

    # Prefer pwsh, allow override
    pwsh = os.getenv("VO3LK3R_PWSH") or "pwsh"

    cmd = [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script] + args

    try:
        p = subprocess.run(
            cmd,
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        return CmdResult(
            ok=(p.returncode == 0),
            exit_code=p.returncode,
            stdout=p.stdout.strip(),
            stderr=p.stderr.strip(),
            cmd=cmd,
            cwd=repo_root,
        )
    except FileNotFoundError as e:
        return CmdResult(
            ok=False,
            exit_code=2,
            stdout="",
            stderr=f"Failed to start pwsh. Set VO3LK3R_PWSH or install PowerShell 7. Details: {e}",
            cmd=cmd,
            cwd=repo_root,
        )
    except subprocess.TimeoutExpired:
        return CmdResult(
            ok=False,
            exit_code=124,
            stdout="",
            stderr=f"Timeout after {timeout_s}s",
            cmd=cmd,
            cwd=repo_root,
        )


def _resolve_repo_root(repo_root: Optional[str]) -> str:
    return repo_root or os.getenv("VO3LK3R_SETUP_CHECK_ROOT") or os.getcwd()


@mcp.tool()
def vo3lkr_ping() -> Dict[str, Any]:
    """Lightweight diagnostic."""
    return {
        "ok": True,
        "server": "vo3lkr-mcp",
        "hint": "Use vo3lkr_doctor_run / vo3lkr_doctor_install / vo3lkr_meta_governor",
    }


@mcp.tool()
def vo3lkr_doctor_run(repo_root: str | None = None) -> Dict[str, Any]:
    """Run `vo3lkr.ps1 doctor` and return structured output."""
    root = _resolve_repo_root(repo_root)
    res = _run_pwsh(root, ALLOWED_COMMANDS["doctor"])
    return res.__dict__


@mcp.tool()
def vo3lkr_doctor_install(repo_root: str | None = None) -> Dict[str, Any]:
    """Run `vo3lkr.ps1 doctor:install` and return structured output."""
    root = _resolve_repo_root(repo_root)
    res = _run_pwsh(root, ALLOWED_COMMANDS["doctor_install"])
    return res.__dict__


@mcp.tool()
def vo3lkr_meta_governor(repo_root: str | None = None) -> Dict[str, Any]:
    """Run `vo3lkr.ps1 meta:governor` and return structured output."""
    root = _resolve_repo_root(repo_root)
    res = _run_pwsh(root, ALLOWED_COMMANDS["meta_governor"])
    return res.__dict__


def main() -> None:
    # Default transport is stdio (best for local MCP hosts).
    mcp.run()


if __name__ == "__main__":
    main()
