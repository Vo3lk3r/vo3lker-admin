from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED = {
    "output/autopilot/master/latest.json": ["run_id", "mode", "status", "steps"],
    "output/autopilot/conversion_report.json": ["conversion_readiness", "clicks", "leads", "sales"],
    "output/autopilot/publish_readiness.json": ["publish_ready_rate", "live_ready_rate", "runs_checked"],
    "output/autopilot/live_signal_gate.json": ["ok", "decision"],
    "output/autopilot/final_cut_gate.json": ["decision", "final_cut_readiness"],
}


def _load(path: Path) -> tuple[dict, list[str]]:
    errors: list[str] = []
    if not path.exists():
        return {}, ["missing_file"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data, []
        return {}, ["not_object"]
    except Exception as exc:  # pragma: no cover
        errors.append(f"json_parse_error:{exc}")
        return {}, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate core report data contracts.")
    parser.add_argument("--json-out", default="output/autopilot/data_contract_guard.json")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    findings = []
    total_failures = 0
    for rel, keys in REQUIRED.items():
        data, errors = _load(root / rel)
        missing = [k for k in keys if k not in data]
        ok = not errors and not missing
        if not ok:
            total_failures += 1
        findings.append(
            {
                "path": rel,
                "ok": ok,
                "errors": errors,
                "missing_keys": missing,
            }
        )

    status = "pass" if total_failures == 0 else "fail"
    payload = {
        "status": status,
        "files_checked": len(REQUIRED),
        "files_failed": total_failures,
        "findings": findings,
        "required_contracts": REQUIRED,
    }

    out_path = root / args.json_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    if args.strict and status != "pass":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
