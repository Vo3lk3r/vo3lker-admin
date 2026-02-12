from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail if publish readiness is below threshold.")
    parser.add_argument("--report", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--min-ready-rate", type=float, default=0.6)
    parser.add_argument(
        "--metric",
        default="publish_ready_rate",
        choices=["publish_ready_rate", "live_ready_rate"],
        help="Readiness metric to enforce.",
    )
    args = parser.parse_args()

    root = _repo_root()
    report_path = root / args.report
    if not report_path.exists():
        print(json.dumps({"ok": False, "reason": "report_missing", "path": str(report_path)}, ensure_ascii=False))
        return 1
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    rate = float(payload.get(args.metric, 0.0))
    ok = rate >= float(args.min_ready_rate)
    print(
        json.dumps(
            {
                "ok": ok,
                "metric": args.metric,
                "rate": rate,
                "min_ready_rate": float(args.min_ready_rate),
            },
            ensure_ascii=False,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
