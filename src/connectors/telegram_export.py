from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .base import Attachment, Message, now_iso
from .tagging_v1 import parse_tagging_spec_v1


def _safe_token(value: str) -> str:
    out: list[str] = []
    for ch in (value or ""):
        if ch.isalnum() or ch in ("_", "-"):
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out).strip("_")
    return s or "chat"


def _parse_dt(value: object) -> datetime | None:
    if value is None:
        return None

    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except Exception:
            return None

    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        # Telegram export often uses ISO strings, sometimes with 'Z'
        s = s.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(s)
        except Exception:
            pass
        # Try common Telegram format: '2025-12-18 10:00:00'
        try:
            return datetime.fromisoformat(s.replace(" ", "T"))
        except Exception:
            return None

    return None


def _normalize_text_field(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts: list[str] = []
        for item in value:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                t = item.get("text")
                if isinstance(t, str):
                    parts.append(t)
        return "".join(parts)
    return ""


def _is_probable_relpath(s: str) -> bool:
    s2 = s.strip()
    if not s2:
        return False
    if len(s2) >= 3 and s2[1] == ":" and s2[2] in {"\\", "/"}:
        return False
    if s2.startswith("\\\\"):
        return False
    if s2.startswith("http://") or s2.startswith("https://"):
        return False
    return ("/" in s2) or ("\\" in s2)


def _extract_media_paths(message_obj: dict[str, Any]) -> list[str]:
    out: list[str] = []

    for key in (
        "file",
        "photo",
        "media",
        "media_file",
        "thumbnail",
        "sticker",
        "video_file",
        "audio_file",
        "voice_message",
        "document",
    ):
        v = message_obj.get(key)
        if isinstance(v, str) and _is_probable_relpath(v):
            out.append(v)
        elif isinstance(v, dict):
            vv = v.get("file")
            if isinstance(vv, str) and _is_probable_relpath(vv):
                out.append(vv)

    # Some exports embed a list of file paths
    v_files = message_obj.get("files")
    if isinstance(v_files, list):
        for item in v_files:
            if isinstance(item, str) and _is_probable_relpath(item):
                out.append(item)

    # Stable order + unique
    seen: set[str] = set()
    uniq: list[str] = []
    for p in out:
        if p not in seen:
            uniq.append(p)
            seen.add(p)
    return uniq


def _resolve_under_root(root: Path, rel: str) -> Path | None:
    try:
        p = (root / rel).resolve()
    except Exception:
        return None

    try:
        root_res = root.resolve()
        if p == root_res or root_res in p.parents:
            return p
    except Exception:
        pass

    return None


def _find_export_json(export_root: Path) -> Path | None:
    for p in sorted(export_root.glob("*.json")):
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict) and isinstance(payload.get("messages"), list):
            return p
        chats = payload.get("chats") if isinstance(payload, dict) else None
        if isinstance(chats, dict) and isinstance(chats.get("list"), list):
            return p
    return None


@dataclass(frozen=True)
class _ExportMsg:
    chat: str
    obj: dict[str, Any]
    index: int


def _iter_export_messages(payload: dict[str, Any]) -> Iterable[_ExportMsg]:
    if isinstance(payload.get("messages"), list):
        msgs = payload.get("messages") or []
        name = str(payload.get("name") or payload.get("chat") or "chat")
        for i, m in enumerate(msgs):
            if isinstance(m, dict):
                yield _ExportMsg(chat=name, obj=m, index=i)
        return

    chats = payload.get("chats")
    if isinstance(chats, dict) and isinstance(chats.get("list"), list):
        for chat_obj in chats.get("list") or []:
            if not isinstance(chat_obj, dict):
                continue
            chat_name = str(chat_obj.get("name") or chat_obj.get("title") or chat_obj.get("id") or "chat")
            msgs = chat_obj.get("messages")
            if not isinstance(msgs, list):
                continue
            for i, m in enumerate(msgs):
                if isinstance(m, dict):
                    yield _ExportMsg(chat=chat_name, obj=m, index=i)


class TelegramExportConnector:
    name = "telegram_export"

    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / self.name).resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / self.name).resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None):
        export_root = inbox_dir.resolve() if inbox_dir is not None else self.inbox_dir(project_root)
        if not export_root.exists():
            return []

        export_json = _find_export_json(export_root)
        if export_json is None:
            return []

        try:
            payload = json.loads(export_json.read_text(encoding="utf-8"))
        except Exception:
            return []

        json_mtime = datetime.fromtimestamp(export_json.stat().st_mtime, tz=timezone.utc)

        messages: list[Message] = []
        for item in _iter_export_messages(payload if isinstance(payload, dict) else {}):
            msg_obj = item.obj

            raw_text = _normalize_text_field(msg_obj.get("text"))

            # Skip empty messages with no media
            media_paths = _extract_media_paths(msg_obj)
            if (not raw_text.strip()) and (not media_paths):
                continue

            sender = str(msg_obj.get("from") or msg_obj.get("sender") or self.name)
            subj = str(msg_obj.get("title") or msg_obj.get("subject") or item.chat or "telegram export")

            dt = (
                _parse_dt(msg_obj.get("date"))
                or _parse_dt(msg_obj.get("date_unixtime"))
                or _parse_dt(msg_obj.get("timestamp"))
                or json_mtime
            )
            received_iso = dt.astimezone(timezone.utc).isoformat() if isinstance(dt, datetime) else now_iso()

            chat_token = _safe_token(item.chat)
            mid = msg_obj.get("id")
            if isinstance(mid, int) or (isinstance(mid, str) and mid.strip().isdigit()):
                msg_id = f"tgx_{chat_token}_{int(mid)}"
            else:
                seed = f"{item.chat}|{received_iso}|{item.index}|{raw_text}".encode("utf-8")
                import hashlib

                msg_id = f"tgx_{hashlib.sha256(seed).hexdigest()[:16]}"

            # If the message already looks like a Tagging Spec v1 payload, keep it.
            if raw_text.lstrip().startswith("#"):
                tagging_text = raw_text.rstrip() + "\n"
            else:
                tagging_text = (
                    "#CONTENT\n"
                    f"FROM: {sender}\n"
                    f"SUBJECT: {subj}\n"
                    f"DATE: {received_iso}\n"
                    f"CHAT: {item.chat}\n"
                    "\n"
                    f"{raw_text.rstrip()}\n"
                )

            parsed = parse_tagging_spec_v1(text=tagging_text, source_path=export_json)

            attachments: list[Attachment] = []
            for rel in media_paths:
                p = _resolve_under_root(export_root, rel)
                if p is None:
                    continue
                attachments.append(
                    Attachment(
                        name=Path(rel).name,
                        path=p,
                        kind="telegram_export",
                        declared_from="export_json",
                    )
                )

            subject = parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or subj

            messages.append(
                Message(
                    connector=self.name,
                    message_id=msg_id,
                    received_at_iso=received_iso,
                    sender=parsed.header.get("FROM") or sender,
                    subject=subject,
                    body=parsed.body,
                    source_path=export_json,
                    tags=tuple(parsed.tags_raw),
                    header=dict(parsed.header),
                    attachments=tuple(attachments),
                )
            )

        return messages

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        # Non-destructive: do not move/modify Telegram export files.
        _ = message
        _ = project_root
        _ = inbox_dir
        return
