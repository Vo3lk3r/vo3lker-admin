from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from .base import Message


class TelegramExportConnector:
    def inbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "inbox" / "telegram_export").resolve()

    def outbox_dir(self, project_root: Path) -> Path:
        return (project_root / "data" / "outbox" / "telegram_export").resolve()

    def list_messages(self, project_root: Path, inbox_dir: Path | None = None) -> Sequence[Message]:
        return []

    def mark_processed(self, message: Message, project_root: Path, inbox_dir: Path | None = None) -> None:
        pass
