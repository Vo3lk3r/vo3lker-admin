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
            try:
                inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
            except Exception:
                return []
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

                try:
                    parsed = parse_tagging_spec_v1(text=raw, source_path=path)
                except Exception:
                    continue
                header = parsed.header if isinstance(parsed.header, dict) else {}
                tags_raw = parsed.tags_raw if isinstance(parsed.tags_raw, tuple) else tuple(parsed.tags_raw or [])
                attachments = parsed.attachments if isinstance(parsed.attachments, list) else []
                body = str(parsed.body or "")

                messages.append(
                    Message(
                        connector="telegram",
                        message_id=safe_message_id_from_path(path),
                        received_at_iso=now_iso(),
                        sender=header.get("FROM", "telegram"),
                        subject=header.get("SUBJECT") or header.get("TITLE") or "(no subject)",
                        body=body,
                        tags=tuple(str(t) for t in tags_raw),
                        header=header,
                        source_path=path,
                        attachments=tuple(attachments),
                    )
                )
            return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        with trace_operation("connector.telegram.mark_processed", {"message_id": message.message_id}):
            inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
            processed = inbox / "_processed"
            processed.mkdir(parents=True, exist_ok=True)

            src = message.source_path
            if not isinstance(src, Path):
                return
            if src.exists():
                dest = processed / src.name
                counter = 1
                while dest.exists():
                    dest = processed / f"{src.stem}__processed{counter}{src.suffix}"
                    counter += 1
                src.replace(dest)
