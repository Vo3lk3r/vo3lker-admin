from __future__ import annotations

import hashlib
import re
from datetime import datetime
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path

from .base import Message, now_iso
from .tagging_v1 import parse_tagging_spec_v1


def _safe_filename(name: str) -> str:
    n = (name or "").strip()
    if not n:
        return "attachment.bin"
    n = n.replace("\\", "_").replace("/", "_")
    n = re.sub(r"[^A-Za-z0-9._ -]+", "_", n)
    n = n.strip(" ._")
    return (n[:120] or "attachment.bin")


def _strip_html_simple(html: str) -> str:
    s = html
    s = re.sub(r"(?is)<(script|style).*?>.*?</\1>", "", s)
    s = re.sub(r"(?is)<br\s*/?>", "\n", s)
    s = re.sub(r"(?is)</p>", "\n\n", s)
    s = re.sub(r"(?is)<.*?>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return "\n".join([ln.rstrip() for ln in s.splitlines()]).strip()


def _preferred_body(msg) -> str:
    text_plain: str | None = None
    text_html: str | None = None

    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_maintype() == "multipart":
                continue
            disp = (part.get_content_disposition() or "").lower()
            if disp == "attachment":
                continue
            ctype = (part.get_content_type() or "").lower()
            try:
                content = part.get_content()
            except Exception:
                continue
            if not isinstance(content, str):
                continue
            if ctype == "text/plain" and text_plain is None:
                text_plain = content
            if ctype == "text/html" and text_html is None:
                text_html = content
    else:
        try:
            content = msg.get_content()
            if isinstance(content, str):
                text_plain = content
        except Exception:
            pass

    if text_plain is not None:
        return text_plain.strip()
    if text_html is not None:
        return _strip_html_simple(text_html)
    return ""


class EmlConnector:
    name = "eml"

    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / self.name).resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / self.name).resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None):
        inbox = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        if not inbox.exists():
            return []

        messages: list[Message] = []
        for path in sorted(inbox.glob("*.eml")):
            try:
                raw_bytes = path.read_bytes()
            except Exception:
                continue

            try:
                msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)
            except Exception:
                continue

            msg_id_hdr = (msg.get("Message-ID") or msg.get("Message-Id") or "").strip()
            if msg_id_hdr:
                digest = hashlib.sha256(msg_id_hdr.encode("utf-8", errors="ignore")).hexdigest()
            else:
                digest = hashlib.sha256(raw_bytes).hexdigest()
            msg_id = f"eml_{digest[:16]}"

            subject_hdr = (msg.get("Subject") or "").strip() or "(no subject)"
            from_hdr = (msg.get("From") or "").strip() or self.name
            to_hdr = (msg.get("To") or "").strip()
            date_hdr = (msg.get("Date") or "").strip()

            received_at = now_iso()
            try:
                if date_hdr:
                    dt = parsedate_to_datetime(date_hdr)
                    if isinstance(dt, datetime):
                        received_at = dt.isoformat()
            except Exception:
                pass

            body = _preferred_body(msg)

            if body.lstrip().startswith("#"):
                first, *rest = body.splitlines()
                tagging_text = (
                    f"{first.rstrip()}\n"
                    f"SUBJECT: {subject_hdr}\n"
                    f"FROM: {from_hdr}\n"
                    f"TO: {to_hdr}\n"
                    f"DATE: {date_hdr}\n"
                    f"MESSAGE_ID: {msg_id_hdr}\n"
                    "\n"
                    + "\n".join(rest).rstrip()
                    + "\n"
                )
            else:
                tagging_text = (
                    "#CONTENT\n"
                    f"SUBJECT: {subject_hdr}\n"
                    f"FROM: {from_hdr}\n"
                    f"TO: {to_hdr}\n"
                    f"DATE: {date_hdr}\n"
                    f"MESSAGE_ID: {msg_id_hdr}\n"
                    "\n"
                    + body.rstrip()
                    + "\n"
                )

            parsed = parse_tagging_spec_v1(text=tagging_text, source_path=path)
            subject = parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or subject_hdr
            sender = parsed.header.get("FROM") or from_hdr

            messages.append(
                Message(
                    connector=self.name,
                    message_id=msg_id,
                    received_at_iso=received_at,
                    sender=sender,
                    subject=subject,
                    body=parsed.body,
                    source_path=path.resolve(),
                    tags=tuple(parsed.tags_raw),
                    header=dict(parsed.header),
                    attachments=(),
                )
            )

        return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        # Non-destructive: do not move/modify .eml inputs.
        _ = message
        _ = project_root
        _ = inbox_dir
        return
