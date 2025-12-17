from __future__ import annotations

from pathlib import Path

from .base import Message, now_iso, safe_message_id_from_path


def _parse_simple_headers(text: str) -> tuple[str, str, str]:
    """Parse a minimal email-like format.

    Supported headers (optional, case-insensitive):
    - FROM:
    - SUBJECT:

    Header block ends at the first blank line.
    """

    sender = ""
    subject = ""

    lines = text.splitlines()
    body_start = 0
    for i, line in enumerate(lines):
        if not line.strip():
            body_start = i + 1
            break

        lower = line.lower()
        if lower.startswith("from:"):
            sender = line.split(":", 1)[1].strip()
        elif lower.startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
        else:
            body_start = 0
            break

    body = "\n".join(lines[body_start:]).strip() if lines else ""
    if not sender:
        sender = "email"
    if not subject:
        subject = (body.splitlines()[0].strip() if body.strip() else "(no subject)")

    return sender, subject, body


class EmailMockConnector:
    name = "email"

    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / "email").resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / "email").resolve()

    def list_messages(self, project_root: Path):
        inbox = self.inbox_dir(project_root)
        if not inbox.exists():
            return []

        messages: list[Message] = []
        for path in sorted(inbox.glob("*.txt")):
            if path.name.startswith("_"):
                continue

            try:
                raw = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                raw = ""

            sender, subject, body = _parse_simple_headers(raw) if raw else ("email", "(invalid utf-8)", "")

            messages.append(
                Message(
                    connector=self.name,
                    message_id=safe_message_id_from_path(path),
                    received_at_iso=now_iso(),
                    sender=sender,
                    subject=subject,
                    body=body,
                    source_path=path,
                    attachments=(),
                )
            )

        return messages

    def mark_processed(self, message: Message, project_root: Path) -> None:
        inbox = self.inbox_dir(project_root)
        processed = inbox / "_processed"
        processed.mkdir(parents=True, exist_ok=True)

        src = message.source_path
        if not src.exists():
            return

        dest = processed / src.name
        if dest.exists():
            dest = processed / f"{src.stem}__processed{src.suffix}"

        src.replace(dest)
