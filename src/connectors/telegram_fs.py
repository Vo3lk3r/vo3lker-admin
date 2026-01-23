from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from src.config import settings
from src.tracing import trace_operation

from .base import Message, now_iso, safe_message_id_from_path
from .tagging_v1 import parse_tagging_spec_v1


class TelegramFsConnector:
    def inbox_dir(self, project_root: Path) -> Path:
        # We prefer settings for configurability, but keep signature for Protocol compliance
        return (settings.data_inbox_dir / "telegram").resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (settings.data_outbox_dir / "telegram").resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None) -> Sequence[Message]:
        with trace_operation("connector.telegram.list_messages"):
            inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
            if not inbox.exists():
                return []

            messages = []
            # ... (glob logic) ...
            # I need to replicate the glob logic inside the trace block
            for path in sorted(inbox.glob("*.txt")):
                if path.name.startswith("_"):
                    continue
                if "__attach_" in path.stem.lower():
                    continue

                try:
                    raw = path.read_text(encoding="utf-8")
                except Exception:
                    raw = ""

                parsed = parse_tagging_spec_v1(text=raw, source_path=path)

                messages.append(
                    Message(
                        connector="telegram",
                        message_id=safe_message_id_from_path(path),
                        received_at_iso=now_iso(),
                        sender=parsed.header.get("FROM", "telegram"),
                        subject=parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or "(no subject)",
                        body=parsed.body,
                        tags=parsed.tags_raw,
                        header=parsed.header,
                        source_path=path,
                        attachments=tuple(parsed.attachments),
                    )
                )
            return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        with trace_operation("connector.telegram.mark_processed", {"message_id": message.message_id}):
            inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
            processed = inbox / "_processed"
            processed.mkdir(parents=True, exist_ok=True)

            src = message.source_path
            if src.exists():
                dest = processed / src.name
                if dest.exists():
                    dest = processed / f"{src.stem}__processed{src.suffix}"
                src.replace(dest)
