from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
VIOLATIONS_FILE = ROOT / "01_CORE" / "civilization" / "governance" / "violations.jsonl"
AUDIT_FILE = ROOT / "01_CORE" / "civilization" / "audits" / "audit_log.jsonl"
ACTION_LOG = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log_action(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(
        ACTION_LOG,
        {"ts": _now_iso8601(), "component": "api", "event": event, "payload": payload},
    )


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


class CivApiHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any] | list[Any]) -> None:
        body = json.dumps(payload, ensure_ascii=True, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *args: Any) -> None:
        _log_action("http_access", {"message": _format % args})

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        _log_action("request", {"method": "GET", "path": path})

        if path == "/api/civ/tickets":
            self._send_json(200, _read_json(TICKETS_FILE, []))
            return
        if path == "/api/civ/workflows":
            self._send_json(200, _read_json(WORKFLOWS_FILE, {"workflows": []}))
            return
        if path == "/api/civ/violations":
            self._send_json(200, _read_jsonl(VIOLATIONS_FILE))
            return
        if path == "/api/civ/audit":
            self._send_json(200, _read_jsonl(AUDIT_FILE))
            return

        self._send_json(404, {"error": "not_found", "path": path})


def run_server(host: str = "127.0.0.1", port: int = 8791) -> None:
    server = ThreadingHTTPServer((host, port), CivApiHandler)
    _log_action("api_start", {"bind": host, "port": port})
    try:
        server.serve_forever()
    finally:
        _log_action("api_stop", {"bind": host, "port": port})
        server.server_close()


if __name__ == "__main__":
    run_server()
