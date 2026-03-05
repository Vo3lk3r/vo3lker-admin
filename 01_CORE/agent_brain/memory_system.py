from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemorySystem:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "memory_system"
        self.short_file = self.base / "short_term.json"
        self.long_file = self.base / "long_term.json"
        self.vector_file = self.base / "vector_store.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        for path, seed in ((self.short_file, {}), (self.long_file, {}), (self.vector_file, [])):
            if not path.exists():
                path.write_text(json.dumps(seed, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _read(self, path: Path, default: Any) -> Any:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data
        except Exception:
            return default

    def _write(self, path: Path, value: Any) -> None:
        path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "engine": "memory", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def store_short(self, namespace: str, item: dict[str, Any]) -> None:
        data = self._read(self.short_file, {})
        if not isinstance(data, dict):
            data = {}
        rows = data.get(namespace, [])
        if not isinstance(rows, list):
            rows = []
        rows.append({"timestamp": _now(), **item})
        data[namespace] = rows[-100:]
        self._write(self.short_file, data)
        self._log("store_short", {"namespace": namespace})

    def store_long(self, namespace: str, key: str, value: Any) -> None:
        data = self._read(self.long_file, {})
        if not isinstance(data, dict):
            data = {}
        if namespace not in data or not isinstance(data.get(namespace), dict):
            data[namespace] = {}
        data[namespace][key] = {"value": value, "updated_at": _now()}
        self._write(self.long_file, data)
        self._log("store_long", {"namespace": namespace, "key": key})

    def store_vector(self, namespace: str, text: str, metadata: dict[str, Any] | None = None) -> None:
        data = self._read(self.vector_file, [])
        if not isinstance(data, list):
            data = []
        item = {
            "id": hashlib.sha256(f"{namespace}:{text}".encode("utf-8", errors="ignore")).hexdigest()[:16],
            "namespace": namespace,
            "text": text,
            "metadata": metadata or {},
            "vector_hint": hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest(),
            "created_at": _now(),
        }
        data.append(item)
        self._write(self.vector_file, data)
        self._log("store_vector", {"namespace": namespace, "item_id": item["id"]})

    def recall(self, namespace: str) -> dict[str, Any]:
        short = self._read(self.short_file, {})
        longm = self._read(self.long_file, {})
        vector = self._read(self.vector_file, [])
        if not isinstance(short, dict):
            short = {}
        if not isinstance(longm, dict):
            longm = {}
        if not isinstance(vector, list):
            vector = []
        return {
            "short_term": short.get(namespace, []),
            "long_term": longm.get(namespace, {}),
            "vector": [x for x in vector if isinstance(x, dict) and x.get("namespace") == namespace][-200:],
        }
