from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from agent_status_api import get_agent_status
from dashboard_api import get_control_center_payload, get_dashboard_payload
from economy_api import get_economy_metrics
from logs_api import append_dashboard_log, get_logs
from metrics_api import collect_metrics
from strategy_api import get_strategy
from workflow_api import get_task_queue, get_workflows

HOST = "127.0.0.1"
PORT = 8181
BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "dashboard.log"


class DashboardRequestHandler(BaseHTTPRequestHandler):
  server_version = "VO3LK3RDashboard/1.0"

  def log_message(self, fmt: str, *args) -> None:  # noqa: A003
    append_dashboard_log(LOG_PATH, fmt % args, level="INFO")

  def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
    body = json.dumps(payload, ensure_ascii=True, indent=2).encode("utf-8")
    self.send_response(status)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Cache-Control", "no-store")
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    self.wfile.write(body)

  def _send_file(self, file_path: Path, content_type: str) -> None:
    if not file_path.exists():
      self.send_error(HTTPStatus.NOT_FOUND, "File not found")
      return
    data = file_path.read_bytes()
    self.send_response(HTTPStatus.OK)
    self.send_header("Content-Type", content_type)
    self.send_header("Cache-Control", "no-store")
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    self.wfile.write(data)

  def do_GET(self) -> None:  # noqa: N802
    path = urlparse(self.path).path
    try:
      if path in {"/", "/dashboard.html"}:
        return self._send_file(BASE_DIR / "dashboard.html", "text/html; charset=utf-8")
      if path == "/dashboard.js":
        return self._send_file(BASE_DIR / "dashboard.js", "application/javascript; charset=utf-8")
      if path == "/dashboard.css":
        return self._send_file(BASE_DIR / "dashboard.css", "text/css; charset=utf-8")
      if path == "/api/dashboard":
        append_dashboard_log(LOG_PATH, "dashboard payload requested")
        return self._send_json(get_dashboard_payload(WORKSPACE_ROOT, LOG_PATH))
      if path == "/api/control-center":
        return self._send_json(get_control_center_payload(WORKSPACE_ROOT))
      if path == "/api/metrics":
        return self._send_json(collect_metrics(WORKSPACE_ROOT, LOG_PATH))
      if path == "/api/agents":
        return self._send_json(get_agent_status(WORKSPACE_ROOT))
      if path == "/api/workflows":
        return self._send_json(get_workflows(WORKSPACE_ROOT))
      if path == "/api/queue":
        return self._send_json(get_task_queue(WORKSPACE_ROOT))
      if path == "/api/logs":
        return self._send_json(get_logs(LOG_PATH, limit=200))
      if path == "/api/economy":
        return self._send_json(get_economy_metrics(WORKSPACE_ROOT))
      if path == "/api/strategy":
        return self._send_json(get_strategy(WORKSPACE_ROOT))
      self.send_error(HTTPStatus.NOT_FOUND, "Unknown route")
    except Exception as exc:  # noqa: BLE001
      append_dashboard_log(LOG_PATH, f"request failure for path={path}: {exc}", level="ERROR")
      self._send_json({"status": "error", "message": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)


def main() -> None:
  append_dashboard_log(LOG_PATH, "starting dashboard server")
  httpd = ThreadingHTTPServer((HOST, PORT), DashboardRequestHandler)
  append_dashboard_log(LOG_PATH, f"listening on http://{HOST}:{PORT}")
  try:
    httpd.serve_forever()
  except KeyboardInterrupt:
    append_dashboard_log(LOG_PATH, "dashboard server interrupted")
  finally:
    httpd.server_close()
    append_dashboard_log(LOG_PATH, "dashboard server stopped")


if __name__ == "__main__":
  main()
