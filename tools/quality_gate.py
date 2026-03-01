from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Unified quality gate runner.")
    p.add_argument("--out", default=None, help="Optional output directory for a JSON report.")
    p.add_argument("--config", default="config/check_rollout.json", help="Path to rollout/check config JSON.")
    p.add_argument("--base", default="origin/main", help="Diff base ref used by diff-aware checks.")
    p.add_argument("--head", default="HEAD", help="Diff head ref used by diff-aware checks.")
    p.add_argument("--strict", action="store_true", help="Treat warn_only failures as blocking.")
    ns, _ = p.parse_known_args(argv)
    return ns


def _render_cmd(cmd: list[str], base: str, head: str) -> list[str]:
    return [token.replace("{base}", base).replace("{head}", head) for token in cmd]


def _run_check(check_id: str, cmd: list[str]) -> dict:
    t0 = time.time()
    proc = subprocess.run(cmd, text=True, capture_output=True)
    return {
        "id": check_id,
        "cmd": cmd,
        "exit_code": proc.returncode,
        "duration_s": round(time.time() - t0, 3),
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-4000:],
        "status": "pass" if proc.returncode == 0 else "fail",
    }


def main(argv: list[str]) -> int:
    ns = _parse_args(argv)
    t0 = time.time()
    config_path = Path(ns.config)
    if not config_path.exists():
        print(f"[FAIL] missing quality gate config: {config_path}")
        return 2

    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    required = cfg.get("required", [])
    warn_only = cfg.get("warn_only", [])

    required_results = []
    warn_results = []
    for check in required:
        cmd = _render_cmd(check["cmd"], ns.base, ns.head)
        res = _run_check(check["id"], cmd)
        required_results.append(res)
        print(f"[required] {check['id']}: {res['status']} (exit={res['exit_code']})")
    for check in warn_only:
        cmd = _render_cmd(check["cmd"], ns.base, ns.head)
        res = _run_check(check["id"], cmd)
        warn_results.append(res)
        print(f"[warn] {check['id']}: {res['status']} (exit={res['exit_code']})")

    report = {
        "tool": "quality_gate",
        "status": "pass",
        "exit_code": 0,
        "duration_s": 0.0,
        "required": required_results,
        "warn_only": warn_results,
        "summary": {},
    }

    required_failures = [r for r in required_results if r["status"] == "fail"]
    warn_failures = [r for r in warn_results if r["status"] == "fail"]
    blocking_fails = len(required_failures) + (len(warn_failures) if ns.strict else 0)

    report["summary"] = {
        "required_total": len(required_results),
        "required_failures": len(required_failures),
        "warn_total": len(warn_results),
        "warn_failures": len(warn_failures),
        "strict_mode": ns.strict,
    }
    report["duration_s"] = round(time.time() - t0, 3)
    if blocking_fails > 0:
        report["status"] = "fail"
        report["exit_code"] = 2

    if ns.out:
        out_dir = Path(ns.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "quality_gate_result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Quality gate report written to {out_dir / 'quality_gate_result.json'}")

    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
