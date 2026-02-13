from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from tools.telegram_runtime import send_telegram_message
except ModuleNotFoundError:
    from telegram_runtime import send_telegram_message


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build_message(summary: dict, label: str) -> str:
    ok = bool(summary.get("ok", False))
    icon = "✅" if ok else "❌"
    failed = []
    failed.extend(summary.get("doctor_failed_checks", []) or [])
    failed.extend(summary.get("lint_failed_checks", []) or [])
    failed_txt = ", ".join(str(x) for x in failed) if failed else "-"
    ts = str(summary.get("timestamp_utc", "unknown"))
    return f"{icon} {label}\nZeit: {ts}\nStatus: {'OK' if ok else 'FAIL'}\nFailed checks: {failed_txt}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Send ops alert to Telegram.")
    parser.add_argument("--summary", default="output/autopilot/docker_health/latest_summary.json")
    parser.add_argument("--label", default="Docker Health")
    parser.add_argument("--text", default="")
    args = parser.parse_args()

    root = _repo_root()
    summary_path = root / args.summary
    text = str(args.text or "").strip()
    if not text:
        summary = _load_json(summary_path)
        if not summary:
            text = f"⚠️ {args.label}\nKeine Summary gefunden: {args.summary}"
        else:
            text = _build_message(summary, label=args.label)

    result = send_telegram_message(text)
    print(json.dumps({"sent": bool(result.get("ok")), "result": result}, ensure_ascii=False))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
