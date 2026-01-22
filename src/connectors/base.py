from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol


class Attachment:
    name: str
    path: Path
    kind: str = ""
    declared_from: str = ""


@dataclass(frozen=True)
class Message:
    connector: str
    message_id: str
    received_at_iso: str
    sender: str
    subject: str
    body: str
    tags: tuple[str, ...]
    header: dict[str, str]
    source_path: Path
    attachments: tuple[Attachment, ...]


@dataclass(frozen=True)
class Result:
    message: Message
    status: str
    artifacts: list[Path]
    meta: dict[str, object]


class Connector(Protocol):
    def inbox_dir(self, project_root: Path) -> Path: ...

    def outbox_dir(self, project_root: Path) -> Path: ...

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None) -> Sequence[Message]: ...

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None: ...


def now_iso() -> str:
    return datetime.now().isoformat()


def safe_message_id_from_path(path: Path) -> str:
    # Use stem, replace unsafe chars if needed
    return path.stem
