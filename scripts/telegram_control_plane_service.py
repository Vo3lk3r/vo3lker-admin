from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.connectors.telegram_control_plane import dispatch
from src.connectors.telegram_mock import TelegramMockConnector


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _allowlisted_chat_ids(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {part.strip() for part in raw.split(",") if part.strip()}


def _extract_chat_id(header: dict[str, str]) -> str:
    for key in ("CHAT_ID", "FROM_ID", "FROM"):
        value = (header.get(key) or "").strip()
        if value:
            return value
    return ""


def _first_command_line(text: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("/"):
            return s
    return ""


def _should_execute() -> bool:
    return os.getenv("TELEGRAM_EXECUTE", "").strip().lower() in {"1", "true", "on"}


def run_once(*, repo_root: Path, execute: bool, poll_seconds: int) -> int:
    connector = TelegramMockConnector()
    inbox = connector.inbox_dir(repo_root)
    outbox = connector.outbox_dir(repo_root)
    outbox.mkdir(parents=True, exist_ok=True)

    allow = _allowlisted_chat_ids(os.getenv("TELEGRAM_ALLOW_CHAT_IDS"))
    if not allow:
        print("[telegram-service] TELEGRAM_ALLOW_CHAT_IDS missing; skipping processing.")
        time.sleep(max(1, int(poll_seconds)))
        return 0

    messages = connector.list_messages(repo_root, inbox_dir=inbox)
    if not messages:
        return 0

    for msg in messages:
        chat_id = _extract_chat_id(msg.header)
        command_text = _first_command_line(msg.body or "")
        if not command_text:
            # Fallback: allow simple command in subject for tests/manual flows.
            command_text = (msg.subject or "").strip()

        result = dispatch(
            message_text=command_text,
            chat_id=chat_id,
            allowed_chat_ids=allow,
            execute=execute,
        )

        response_name = f"{msg.message_id}__response__{_now_stamp()}.txt"
        response_path = outbox / response_name
        lines = [
            f"MESSAGE_ID: {msg.message_id}",
            f"CHAT_ID: {chat_id or '(missing)'}",
            f"COMMAND: {command_text or '(missing)'}",
            f"OK: {result.ok}",
            f"EXECUTED: {result.executed}",
            f"RESULT: {result.message}",
        ]
        if result.command:
            lines.append(f"COMMANDLINE: {' '.join(result.command)}")
        response_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        print(f"[telegram-service] processed {msg.message_id} -> {response_path}")
        connector.mark_processed(msg, repo_root, inbox_dir=inbox)

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Local telegram control-plane file service")
    parser.add_argument(
        "--repo-root",
        default=str(REPO_ROOT),
        help="Project root (default: parent of scripts/)",
    )
    parser.add_argument("--poll-seconds", type=int, default=4, help="Polling interval")
    parser.add_argument("--once", action="store_true", help="Process one tick and exit")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute mapped commands (default uses TELEGRAM_EXECUTE env)",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    execute = bool(args.execute) or _should_execute()
    poll_seconds = max(1, int(args.poll_seconds))

    if args.once:
        return run_once(repo_root=repo_root, execute=execute, poll_seconds=poll_seconds)

    while True:
        code = run_once(repo_root=repo_root, execute=execute, poll_seconds=poll_seconds)
        if code != 0:
            return code
        time.sleep(poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
