from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

try:
    from tools.telegram_runtime import send_telegram_message
except ModuleNotFoundError:
    from telegram_runtime import send_telegram_message


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create approval request and notify via Telegram.")
    parser.add_argument("--request-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--details", default="")
    parser.add_argument("--on-approve-cmd", default="")
    parser.add_argument("--on-deny-cmd", default="")
    parser.add_argument("--json-out", default="output/autopilot/approvals_pending.json")
    args = parser.parse_args()

    root = _repo_root()
    path = root / args.json_out
    path.parent.mkdir(parents=True, exist_ok=True)

    payload: dict[str, object]
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            payload = {"requests": []}
    else:
        payload = {"requests": []}

    requests = payload.setdefault("requests", [])
    if not isinstance(requests, list):
        requests = []
        payload["requests"] = requests

    entry = {
        "request_id": args.request_id,
        "title": args.title,
        "details": args.details,
        "status": "pending",
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "on_approve_cmd": args.on_approve_cmd.strip(),
        "on_deny_cmd": args.on_deny_cmd.strip(),
    }
    requests = [r for r in requests if str(r.get("request_id", "")) != args.request_id]
    requests.append(entry)
    payload["requests"] = requests
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    text = (
        f"🛂 Approval Request\n"
        f"ID: {args.request_id}\n"
        f"Titel: {args.title}\n"
        f"Details: {args.details or '-'}\n\n"
        f"Antwort mit:\n"
        f"A {args.request_id}  (approve)\n"
        f"B {args.request_id}  (approve with limits)\n"
        f"C {args.request_id}  (deny)"
    )
    result = send_telegram_message(text)
    print(json.dumps({"saved": True, "sent": bool(result.get("ok")), "request_id": args.request_id}, ensure_ascii=False))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
