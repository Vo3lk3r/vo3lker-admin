from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.connectors.telegram_control_plane import dispatch


def _allowlisted_chat_ids(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {part.strip() for part in raw.split(",") if part.strip()}


def _is_execute_enabled() -> bool:
    return os.getenv("TELEGRAM_EXECUTE", "").strip().lower() in {"1", "true", "on"}


def _read_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"offset": 0}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"offset": 0}


def _write_state(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _api_call(token: str, method: str, data: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    body = None
    headers = {"Content-Type": "application/x-www-form-urlencoded; charset=utf-8"}
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")

    req = urllib.request.Request(url=url, data=body, method="POST" if body is not None else "GET", headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    payload = json.loads(raw)
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram API {method} failed")
    return payload


def _extract_message(update: dict[str, Any]) -> tuple[str, str] | None:
    msg = update.get("message") or update.get("edited_message")
    if not isinstance(msg, dict):
        return None
    chat = msg.get("chat") or {}
    chat_id = str(chat.get("id", "")).strip()
    text = (msg.get("text") or "").strip()
    if not chat_id or not text:
        return None
    return chat_id, text


def _shorten(text: str, limit: int = 3500) -> str:
    t = text.strip()
    if len(t) <= limit:
        return t
    return t[: limit - 3] + "..."


def run_once(*, token: str, allowed_chat_ids: set[str], execute: bool, state_path: Path, poll_timeout: int) -> int:
    state = _read_state(state_path)
    offset = int(state.get("offset", 0))

    updates_payload = _api_call(
        token,
        "getUpdates",
        data={"timeout": max(1, int(poll_timeout)), "offset": offset},
        timeout=max(10, int(poll_timeout) + 10),
    )
    updates = updates_payload.get("result") or []
    if not updates:
        return 0

    max_update_id = offset
    for upd in updates:
        update_id = int(upd.get("update_id", 0))
        if update_id >= max_update_id:
            max_update_id = update_id + 1

        parsed = _extract_message(upd)
        if not parsed:
            continue
        chat_id, text = parsed

        result = dispatch(
            message_text=text,
            chat_id=chat_id,
            allowed_chat_ids=allowed_chat_ids,
            execute=execute,
        )
        response = _shorten(result.message)
        try:
            _api_call(
                token,
                "sendMessage",
                data={
                    "chat_id": chat_id,
                    "text": response,
                    "disable_web_page_preview": "true",
                },
                timeout=30,
            )
        except Exception:
            # Keep loop resilient; state still advances to avoid duplicate processing storms.
            pass

    _write_state(state_path, {"offset": max_update_id})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Telegram bot polling bridge for vo3lkr control-plane")
    parser.add_argument("--once", action="store_true", help="Run one polling cycle and exit")
    parser.add_argument("--poll-seconds", type=int, default=20, help="Telegram getUpdates timeout")
    parser.add_argument("--sleep-seconds", type=int, default=2, help="Idle sleep between cycles")
    parser.add_argument(
        "--state-path",
        default=str(REPO_ROOT / "state" / "telegram_bot_state.json"),
        help="Offset state file",
    )
    args = parser.parse_args()

    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        print("Missing TELEGRAM_BOT_TOKEN")
        return 3

    allowed = _allowlisted_chat_ids(os.getenv("TELEGRAM_ALLOW_CHAT_IDS"))
    if not allowed:
        print("Missing TELEGRAM_ALLOW_CHAT_IDS")
        return 3

    execute = _is_execute_enabled()
    state_path = Path(args.state_path).resolve()
    poll_seconds = max(1, int(args.poll_seconds))
    sleep_seconds = max(1, int(args.sleep_seconds))

    if args.once:
        try:
            return run_once(
                token=token,
                allowed_chat_ids=allowed,
                execute=execute,
                state_path=state_path,
                poll_timeout=poll_seconds,
            )
        except urllib.error.URLError as e:
            print(f"Telegram network error: {e}")
            return 4
        except Exception as e:
            print(f"Telegram bridge error: {e}")
            return 5

    while True:
        try:
            run_once(
                token=token,
                allowed_chat_ids=allowed,
                execute=execute,
                state_path=state_path,
                poll_timeout=poll_seconds,
            )
        except Exception:
            # Supervisor handles restart; keep this loop soft.
            time.sleep(sleep_seconds)
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    raise SystemExit(main())

