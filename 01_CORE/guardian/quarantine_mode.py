from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
POLICY_FILE = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"
LOG_FILE = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "kind": "audit", "event": {"event": event, **payload}}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def set_quarantine(enabled: bool, reason: str = "stability_first") -> dict[str, Any]:
    policy = _read_json(POLICY_FILE, {})
    if not isinstance(policy, dict):
        raise ValueError("guardian_policy.json must be a JSON object")

    policy["quarantine_enabled"] = bool(enabled)
    if not isinstance(policy.get("quarantine_allowlist"), list):
        policy["quarantine_allowlist"] = ["healthcheck", "backup", "trust_report"]
    policy["quarantine_reason"] = str(reason)
    _write_json(POLICY_FILE, policy)
    _log("quarantine_toggle", {"enabled": bool(enabled), "reason": str(reason)})
    return {"ok": True, "quarantine_enabled": bool(enabled), "quarantine_reason": str(reason)}


def get_quarantine_status() -> dict[str, Any]:
    policy = _read_json(POLICY_FILE, {})
    return {
        "quarantine_enabled": bool(policy.get("quarantine_enabled", False)),
        "quarantine_allowlist": policy.get("quarantine_allowlist", []),
        "quarantine_reason": str(policy.get("quarantine_reason", "")),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Toggle Guardian Quarantine Mode")
    parser.add_argument("--enable", action="store_true")
    parser.add_argument("--disable", action="store_true")
    parser.add_argument("--reason", default="stability_first")
    args = parser.parse_args()

    if args.enable == args.disable:
        print(json.dumps({"ok": False, "error": "choose exactly one: --enable or --disable"}, ensure_ascii=True, indent=2))
        raise SystemExit(1)

    result = set_quarantine(enabled=args.enable, reason=args.reason)
    print(json.dumps(result, ensure_ascii=True, indent=2))
