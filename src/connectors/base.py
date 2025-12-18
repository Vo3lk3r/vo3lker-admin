from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol, Sequence


@dataclass(frozen=True)
class Attachment:
    name: str
    path: Path
    kind: str = ""
    declared_from: str = ""


@dataclass(frozen=True)
class Message:
    """A message pulled from a connector inbox."""

    connector: str
    message_id: str
    received_at_iso: str
    sender: str
    subject: str
    body: str
    source_path: Path
    tags: tuple[str, ...] = ()
    header: dict[str, str] = field(default_factory=dict)
    attachments: tuple[Attachment, ...] = ()


@dataclass(frozen=True)
class Result:
    """Result of processing a message."""

    connector: str
    message_id: str
    status: str  # ok | skipped | fail
    processed_at_iso: str
    outbox_dir: Path
    artifacts: tuple[Path, ...]
    error: str | None = None


class Connector(Protocol):
    """Connector interface.

    This project ships only offline mocks; real integrations can be added later.
    """

    name: str

    def inbox_dir(self, project_root: Path) -> Path: ...

    def outbox_dir(self, project_root: Path) -> Path: ...

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None) -> Sequence[Message]: ...

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None: ...


def now_iso() -> str:
    return datetime.now().isoformat()


def safe_message_id_from_path(path: Path) -> str:
    stem = path.stem
    safe = []
    for ch in stem:
        if ch.isalnum() or ch in ("_", "-"):
            safe.append(ch)
        else:
            safe.append("_")
    out = "".join(safe)
    return out or "message"
