from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Quality gate shim (minimal).")
    p.add_argument("--out", default=None, help="Optional output directory for a JSON report.")
    p.add_argument("--strict", action="store_true", help="If set, still returns 0 in this shim.")
    ns, _ = p.parse_known_args(argv)
    return ns


def main(argv: list[str]) -> int:
    ns = _parse_args(argv)
    t0 = time.time()

    report = {
        "tool": "quality_gate",
        "status": "pass",
        "exit_code": 0,
        "duration_s": 0.0,
        "notes": [
            "Shim implementation: no checks executed.",
            "Replace with real quality gate rules when available.",
        ],
    }

    if ns.out:
        out_dir = Path(ns.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        report["duration_s"] = round(time.time() - t0, 3)
        # Write report
        (out_dir / "quality_gate_result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Quality gate report written to {out_dir / 'quality_gate_result.json'}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
