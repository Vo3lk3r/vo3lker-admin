from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def _parse_args(argv: list[str]) -> tuple[argparse.Namespace, list[str]]:
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("--mode", choices=["smoke", "e2e", "all"], default="all")
    p.add_argument("--input", default=None)
    p.add_argument("--out", default=None)
    ns, rest = p.parse_known_args(argv)
    return ns, rest


def _mode_to_pytest_args(mode: str) -> list[str]:
    if mode == "smoke":
        return ["tests/smoke"]
    if mode == "e2e":
        return ["tests/integration"]
    return []


def main(argv: list[str]) -> int:
    ns, passthrough = _parse_args(argv)

    try:
        import pytest  # type: ignore
    except Exception:
        print("ERROR: pytest is not installed. Install dev deps: pip install -r requirements-dev.txt", file=sys.stderr)
        return 1

    repo_root = Path(__file__).resolve().parents[1]
    out_dir: Path | None = None
    if ns.out:
        out_dir = Path(ns.out)
        out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    pytest_args = _mode_to_pytest_args(ns.mode) + passthrough
    if "--basetemp" not in passthrough:
        # Keep pytest temp artifacts in the workspace to avoid Windows temp permission issues.
        pytest_args += ["--basetemp", str(repo_root / ".pytest_tmp")]
    rc = pytest.main(pytest_args)

    if out_dir is not None:
        summary = {
            "mode": ns.mode,
            "exit_code": int(rc),
            "duration_s": round(time.time() - t0, 3),
            "input": ns.input,
        }
        (out_dir / "TEST_RUNNER_SUMMARY.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
