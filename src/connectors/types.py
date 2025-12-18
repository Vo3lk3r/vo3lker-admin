from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class AttachmentRef:
    name: str
    path: Path
    kind: str = ""
    declared_from: str = ""


@dataclass(frozen=True)
class MessageIngest:
    msg_id: str
    created_at_iso: str
    text: str
    attachments: tuple[AttachmentRef, ...] = ()
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConnectorResult:
    messages: list[MessageIngest]
    errors: list[str]


class ConnectorV2(Protocol):
    name: str

    def list_messages(self, inbox_dir: Path) -> Sequence[MessageIngest]: ...
