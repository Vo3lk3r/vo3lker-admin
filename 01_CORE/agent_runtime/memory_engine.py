from __future__ import annotations

import hashlib
import json
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryEngine:
    def __init__(self, root: Path = ROOT, short_term_limit: int = 50) -> None:
        self.root = root.resolve()
        self.short_term_limit = short_term_limit

        self.base_dir = self.root / "01_CORE" / "agent_runtime" / "memory_engine"
        self.short_file = self.base_dir / "short_term.json"
        self.long_file = self.base_dir / "long_term.json"
        self.vector_file = self.base_dir / "vector_memory.json"

        self.base_dir.mkdir(parents=True, exist_ok=True)
        for path, seed in (
            (self.short_file, {}),
            (self.long_file, {}),
            (self.vector_file, []),
        ):
            if not path.exists():
                path.write_text(json.dumps(seed, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _read_json(self, path: Path, default: Any) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default

    def _write_json(self, path: Path, value: Any) -> None:
        path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def append_short_term(self, agent_id: str, entry: dict[str, Any]) -> list[dict[str, Any]]:
        payload = self._read_json(self.short_file, {})
        if not isinstance(payload, dict):
            payload = {}

        items = payload.get(agent_id, [])
        if not isinstance(items, list):
            items = []

        row = {"timestamp": _now(), **entry}
        buf = deque(items, maxlen=self.short_term_limit)
        buf.append(row)
        payload[agent_id] = list(buf)
        self._write_json(self.short_file, payload)
        return payload[agent_id]

    def upsert_long_term(self, agent_id: str, key: str, value: Any) -> dict[str, Any]:
        payload = self._read_json(self.long_file, {})
        if not isinstance(payload, dict):
            payload = {}

        if agent_id not in payload or not isinstance(payload.get(agent_id), dict):
            payload[agent_id] = {}

        payload[agent_id][key] = {"updated_at": _now(), "value": value}
        self._write_json(self.long_file, payload)
        return payload[agent_id]

    def add_vector_memory(self, agent_id: str, text: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = self._read_json(self.vector_file, [])
        if not isinstance(payload, list):
            payload = []

        item_id = hashlib.sha256(f"{agent_id}:{text}".encode("utf-8", errors="ignore")).hexdigest()[:16]
        item = {
            "id": item_id,
            "agent_id": agent_id,
            "text": text,
            "metadata": metadata or {},
            "vector_hint": hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest(),
            "created_at": _now(),
        }
        payload.append(item)
        self._write_json(self.vector_file, payload)
        return item

    def get_snapshot(self, agent_id: str) -> dict[str, Any]:
        short = self._read_json(self.short_file, {})
        long_mem = self._read_json(self.long_file, {})
        vector = self._read_json(self.vector_file, [])

        if not isinstance(short, dict):
            short = {}
        if not isinstance(long_mem, dict):
            long_mem = {}
        if not isinstance(vector, list):
            vector = []

        return {
            "short_term": short.get(agent_id, []),
            "long_term": long_mem.get(agent_id, {}),
            "vector_memory": [x for x in vector if isinstance(x, dict) and x.get("agent_id") == agent_id][-100:],
        }
