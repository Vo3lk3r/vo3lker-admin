from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _estimate_tokens(value: Any) -> int:
    raw = value if isinstance(value, str) else json.dumps(value, ensure_ascii=True)
    return max(1, len(raw) // 4)


class SessionManager:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.sessions_dir = self.root / "01_CORE" / "mcp_supernode" / "sessions"
        self.sessions_file = self.sessions_dir / "sessions.json"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        if not self.sessions_file.exists():
            self.sessions_file.write_text("{}\n", encoding="utf-8")

    def _read(self) -> dict[str, Any]:
        try:
            payload = json.loads(self.sessions_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}

    def _write(self, payload: dict[str, Any]) -> None:
        self.sessions_file.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def get_or_create(self, agent: str, session_id: str | None = None) -> dict[str, Any]:
        all_sessions = self._read()
        key = session_id or f"{agent}:default"

        if key not in all_sessions or not isinstance(all_sessions[key], dict):
            all_sessions[key] = {
                "session_id": key,
                "agent": agent,
                "created_at": _now(),
                "updated_at": _now(),
                "tokens_used": 0,
                "context": {},
            }
            self._write(all_sessions)

        return all_sessions[key]

    def update_usage(self, session_id: str, context_update: dict[str, Any], token_source: Any) -> dict[str, Any]:
        all_sessions = self._read()
        session = all_sessions.get(session_id, {}) if isinstance(all_sessions.get(session_id), dict) else {}
        if not session:
            session = {
                "session_id": session_id,
                "agent": "unknown",
                "created_at": _now(),
                "updated_at": _now(),
                "tokens_used": 0,
                "context": {},
            }

        if not isinstance(session.get("context"), dict):
            session["context"] = {}
        session["context"].update(context_update)
        session["tokens_used"] = int(session.get("tokens_used", 0)) + _estimate_tokens(token_source)
        session["updated_at"] = _now()

        all_sessions[session_id] = session
        self._write(all_sessions)
        return session

    def snapshot(self) -> dict[str, Any]:
        return self._read()
