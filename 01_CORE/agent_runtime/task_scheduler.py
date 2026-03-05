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


class TaskScheduler:
    def __init__(self, root: Path = ROOT, max_retries: int = 2) -> None:
        self.root = root.resolve()
        self.max_retries = max_retries
        self._lock = threading.Lock()

        self.base_dir = self.root / "01_CORE" / "agent_runtime" / "task_scheduler"
        self.queue_file = self.base_dir / "task_queue.json"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        if not self.queue_file.exists():
            self.queue_file.write_text("[]\n", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.queue_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.queue_file.write_text(json.dumps(rows, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def queue_task(self, task_type: str, payload: dict[str, Any], preferred_agent: str = "") -> dict[str, Any]:
        with self._lock:
            rows = self._read()
            task = {
                "task_id": f"tsk_{uuid.uuid4().hex[:12]}",
                "task_type": task_type,
                "payload": payload,
                "preferred_agent": preferred_agent,
                "status": "queued",
                "retries": 0,
                "max_retries": self.max_retries,
                "created_at": _now(),
                "updated_at": _now(),
                "assigned_agent": "",
                "last_error": "",
            }
            rows.append(task)
            self._write(rows)
            return task

    def assign_next(self, available_agents: list[str]) -> dict[str, Any] | None:
        with self._lock:
            rows = self._read()
            for item in rows:
                if item.get("status") != "queued":
                    continue
                preferred = str(item.get("preferred_agent", ""))
                chosen = ""
                if preferred and preferred in available_agents:
                    chosen = preferred
                elif available_agents:
                    chosen = available_agents[0]
                if not chosen:
                    continue

                item["assigned_agent"] = chosen
                item["status"] = "assigned"
                item["updated_at"] = _now()
                self._write(rows)
                return item
            return None

    def mark_done(self, task_id: str) -> None:
        with self._lock:
            rows = self._read()
            for item in rows:
                if item.get("task_id") == task_id:
                    item["status"] = "done"
                    item["updated_at"] = _now()
                    break
            self._write(rows)

    def mark_failed(self, task_id: str, error: str) -> dict[str, Any] | None:
        with self._lock:
            rows = self._read()
            updated: dict[str, Any] | None = None
            for item in rows:
                if item.get("task_id") != task_id:
                    continue
                retries = int(item.get("retries", 0)) + 1
                item["retries"] = retries
                item["last_error"] = error
                item["updated_at"] = _now()
                if retries <= int(item.get("max_retries", self.max_retries)):
                    item["status"] = "queued"
                    item["assigned_agent"] = ""
                else:
                    item["status"] = "failed"
                updated = item
                break
            self._write(rows)
            return updated

    def snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read()
