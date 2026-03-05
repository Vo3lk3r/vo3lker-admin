from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentCommunication:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self._lock = threading.Lock()
        self.base_dir = self.root / "01_CORE" / "agent_runtime" / "communication"
        self.msg_file = self.base_dir / "messages.json"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        if not self.msg_file.exists():
            self.msg_file.write_text("[]\n", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.msg_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.msg_file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def send(self, sender: str, recipient: str, content: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            rows = self._read()
            msg = {
                "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                "timestamp": _now(),
                "sender": sender,
                "recipient": recipient,
                "content": content,
                "status": "queued",
            }
            rows.append(msg)
            self._write(rows)
            return msg

    def broadcast(self, sender: str, recipients: list[str], content: dict[str, Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for recipient in recipients:
            out.append(self.send(sender, recipient, content))
        return out

    def receive(self, recipient: str, mark_delivered: bool = True) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._read()
            inbox: list[dict[str, Any]] = []
            for item in rows:
                if item.get("recipient") != recipient:
                    continue
                if item.get("status") not in {"queued", "sent"}:
                    continue
                inbox.append(item)
                if mark_delivered:
                    item["status"] = "delivered"
            self._write(rows)
            return inbox
