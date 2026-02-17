from __future__ import annotations

from collections.abc import Sequence
from email import policy
from email.parser import BytesParser
from pathlib import Path

from .base import Message, now_iso, safe_message_id_from_path


class EmlConnector:
    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / "eml").resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / "eml").resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None) -> Sequence[Message]:
        try:
            inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        except Exception:
            return []
        if not inbox.exists():
            return []

        messages = []
        for path in sorted(inbox.glob("*.eml")):
            if path.name.startswith("_"):
                continue
            try:
                email_obj = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            except Exception:
                continue

            subject = str(email_obj.get("subject") or "(no subject)")
            sender = str(email_obj.get("from") or "email")
            body = ""
            if email_obj.is_multipart():
                for part in email_obj.walk():
                    content_type = str(part.get_content_type() or "").lower()
                    if content_type == "text/plain":
                        with_body = part.get_content()
                        body = str(with_body or "")
                        break
            else:
                with_body = email_obj.get_content()
                body = str(with_body or "")
            if "\x00" in body:
                continue

            messages.append(
                Message(
                    connector="eml",
                    message_id=safe_message_id_from_path(path),
                    received_at_iso=now_iso(),
                    sender=sender,
                    subject=subject,
                    body=body,
                    tags=(),
                    header={"FROM": sender, "SUBJECT": subject},
                    source_path=path,
                    attachments=(),
                )
            )
        return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        try:
            inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        except Exception:
            return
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
