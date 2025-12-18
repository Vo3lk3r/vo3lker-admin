from __future__ import annotations

from pathlib import Path

from .base import Message, now_iso, safe_message_id_from_path
from .tagging_v1 import parse_tagging_spec_v1


class TelegramMockConnector:
    name = "telegram"

    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / "telegram").resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / "telegram").resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None):
        inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        if not inbox.exists():
            return []

        messages: list[Message] = []
        for path in sorted(inbox.glob("*.txt")):
            if path.name.startswith("_"):
                continue
            # Tagging v1 attachments live alongside the message using naming:
            # <msg_stem>__attach_01.txt, <msg_stem>__attach_02.pdf, ...
            # These are not messages and must not be ingested as such.
            if "__attach_" in path.stem.lower():
                continue

            try:
                raw = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                # skip invalid UTF-8; ingest will record status
                raw = ""

            if raw:
                parsed = parse_tagging_spec_v1(text=raw, source_path=path)
                sender = parsed.header.get("FROM", "telegram")
                subject = parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or "(no subject)"
                body = parsed.body
                tags = parsed.tags_raw
                header = parsed.header
                attachments = parsed.attachments
            else:
                sender = "telegram"
                subject = "(invalid utf-8)"
                body = ""
                tags = ()
                header = {}
                attachments = ()

            messages.append(
                Message(
                    connector=self.name,
                    message_id=safe_message_id_from_path(path),
                    received_at_iso=now_iso(),
                    sender=sender,
                    subject=subject,
                    body=body,
                    tags=tuple(tags),
                    header=dict(header),
                    source_path=path,
                    attachments=tuple(attachments),
                )
            )

        return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        processed = inbox / "_processed"
        processed.mkdir(parents=True, exist_ok=True)

        src = message.source_path
        if not src.exists():
            return

        dest = processed / src.name
        # Avoid overwrite; keep deterministic.
        if dest.exists():
            dest = processed / f"{src.stem}__processed{src.suffix}"

        src.replace(dest)
