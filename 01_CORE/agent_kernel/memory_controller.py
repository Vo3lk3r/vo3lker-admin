from __future__ import annotations

import hashlib
import json
from collections import deque
from datetime import datetime, timezone
from typing import Any

try:
    from .root_config import ROOT
except ImportError:
    from root_config import ROOT


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryController:
    def __init__(self, root: Path = ROOT, short_limit: int = 50) -> None:
        self.root = root.resolve()
        self.short_limit = short_limit
        self.base = self.root / "01_CORE" / "agent_kernel" / "memory"
        self.short_file = self.base / "short_term.json"
        self.long_file = self.base / "long_term.json"
        self.vector_file = self.base / "vector_memory.json"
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

    def remember_short(self, agent: str, entry: dict[str, Any]) -> None:
        payload = self._read(self.short_file, {})
        if not isinstance(payload, dict):
            payload = {}
        rows = payload.get(agent, [])
        if not isinstance(rows, list):
            rows = []
        dq = deque(rows, maxlen=self.short_limit)
        dq.append({"timestamp": _now(), **entry})
        payload[agent] = list(dq)
        self._write(self.short_file, payload)

    def remember_long(self, agent: str, key: str, value: Any) -> None:
        payload = self._read(self.long_file, {})
        if not isinstance(payload, dict):
            payload = {}
        if agent not in payload or not isinstance(payload.get(agent), dict):
            payload[agent] = {}
        payload[agent][key] = {"updated_at": _now(), "value": value}
        self._write(self.long_file, payload)

    def remember_vector(self, agent: str, text: str, metadata: dict[str, Any] | None = None) -> None:
        payload = self._read(self.vector_file, [])
        if not isinstance(payload, list):
            payload = []
        payload.append(
            {
                "id": hashlib.sha256(f"{agent}:{text}".encode("utf-8", errors="ignore")).hexdigest()[:16],
                "agent": agent,
                "text": text,
                "metadata": metadata or {},
                "vector_hint": hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest(),
                "created_at": _now(),
            }
        )
        self._write(self.vector_file, payload)

    def snapshot(self, agent: str) -> dict[str, Any]:
        s = self._read(self.short_file, {})
        l = self._read(self.long_file, {})
        v = self._read(self.vector_file, [])
        if not isinstance(s, dict):
            s = {}
        if not isinstance(l, dict):
            l = {}
        if not isinstance(v, list):
            v = []
        return {
            "short_term": s.get(agent, []),
            "long_term": l.get(agent, {}),
            "vector": [x for x in v if isinstance(x, dict) and x.get("agent") == agent][-100:],
        }
