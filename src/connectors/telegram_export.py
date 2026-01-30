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

    def send_dashboard(self, project_root: Path, dashboard_path: Path) -> bool:
        """Simulates sending the dashboard to Telegram by copying it to the outbox."""
        outbox = self.outbox_dir(project_root)
        outbox.mkdir(parents=True, exist_ok=True)

        target = outbox / f"DASHBOARD_EXPORT_{dashboard_path.name}"
        if dashboard_path.exists():
            import shutil

            shutil.copy2(dashboard_path, target)
            print(f"Telegram Simulation: Dashboard exported to {target}")
            return True
        return False
