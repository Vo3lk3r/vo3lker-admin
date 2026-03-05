from __future__ import annotations

import json
import re
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agent_factory.agent_generator import generate_from_template
from agent_factory.deploy.deploy_agent import deploy_agent
from agent_factory.deploy.stop_agent import stop_agent
from agent_factory.tests.agent_test_engine import test_single_agent

ROOT = Path(__file__).resolve().parents[3]
REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
REQUESTS_FILE = ROOT / "01_CORE" / "agent_factory" / "requests" / "agent_requests.json"
TEMPLATES_DIR = ROOT / "01_CORE" / "agent_factory" / "templates"
PORT_FILE = ROOT / "01_CORE" / "agent_factory" / "port.txt"
API_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_factory_deploy.log"
AGENT_LOGS_DIR = ROOT / "01_CORE" / "monitoring" / "logs" / "agents"
KPI_STATE_FILE = ROOT / "01_CORE" / "agent_factory" / "telemetry" / "kpi_state.json"
VALID_AGENT_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALLOWED_TEXT_EXTENSIONS = {".txt", ".md", ".json", ".csv", ".log"}
MAX_READ_BYTES = 200 * 1024
STRICT_OUTPUT_ROOTS = {
    (ROOT / "04_OUTPUT" / "research").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "content").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "revenue").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "agents").resolve(strict=False),
}

try:
    from agent_factory.security.agent_sandbox_enforcer import allowed_paths_for
except Exception:
    def allowed_paths_for(_agent_id: str) -> list[str]:
        return []

try:
    from agent_factory.telemetry.kpi_engine import generate_kpi_state
except Exception:
    def generate_kpi_state() -> dict[str, Any]:
        return _read_json(KPI_STATE_FILE, {"generated_at": "", "agents": []})

app = FastAPI(title="VO3LK3R Agent Factory API", version="1.0")


class AgentRequestIn(BaseModel):
    agent_name: str
    role: str = Field(pattern="^(planner|executor|verifier|repair)$")
    purpose: str
    allowed_actions: list[str]
    risk_ceiling: str = Field(pattern="^(low|med)$")


class BuildIn(BaseModel):
    request_id: str


class AgentIdIn(BaseModel):
    agent_id: str


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _log(event: str, payload: dict[str, Any]) -> None:
    API_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with API_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _next_request_id(rows: list[dict[str, Any]]) -> str:
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    max_no = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("request_id", ""))
        if not rid.startswith(f"REQ-{date_part}-"):
            continue
        try:
            max_no = max(max_no, int(rid.split("-")[-1]))
        except ValueError:
            continue
    return f"REQ-{date_part}-{max_no + 1:04d}"


def _find_open_port(start_port: int = 8793, max_port: int = 8810) -> int:
    for port in range(start_port, max_port + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No free port in configured range")


def _load_registry() -> dict[str, Any]:
    data = _read_json(REGISTRY_FILE, {"agents": []})
    if not isinstance(data, dict):
        return {"agents": []}
    if not isinstance(data.get("agents"), list):
        data["agents"] = []
    return data


def _load_requests() -> dict[str, Any]:
    data = _read_json(REQUESTS_FILE, {"requests": []})
    if not isinstance(data, dict):
        return {"requests": []}
    if not isinstance(data.get("requests"), list):
        data["requests"] = []
    return data


def _sanitize_requests(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sanitized = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        sanitized.append(
            {
                "request_id": str(row.get("request_id", "")),
                "agent_name": str(row.get("agent_name", "")),
                "role": str(row.get("role", "")),
                "purpose": str(row.get("purpose", "")),
                "allowed_actions": row.get("allowed_actions", []),
                "risk_ceiling": str(row.get("risk_ceiling", "")),
                "status": str(row.get("status", "")),
            }
        )
    return sanitized


def _registry_agent_ids() -> set[str]:
    data = _load_registry()
    rows = data.get("agents", []) if isinstance(data, dict) else []
    result: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        agent_id = str(row.get("agent_id", "")).strip()
        if VALID_AGENT_ID.match(agent_id):
            result.add(agent_id)
    return result


def _read_agent_log(agent_id: str, lines: int, search: str) -> list[dict[str, Any]]:
    log_path = AGENT_LOGS_DIR / f"{agent_id}.jsonl"
    if not log_path.exists():
        return []
    query = search.strip().lower()
    raw_lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    selected = raw_lines[-lines:]
    rows: list[dict[str, Any]] = []
    for raw in selected:
        text = raw.strip()
        if not text:
            continue
        if query and query not in text.lower():
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _allowed_output_roots(agent_id: str) -> list[Path]:
    roots: list[Path] = []
    for raw in allowed_paths_for(agent_id):
        candidate = Path(str(raw)).resolve(strict=False)
        if candidate in STRICT_OUTPUT_ROOTS:
            roots.append(candidate)
    if not roots:
        default_root = (ROOT / "04_OUTPUT" / "agents").resolve(strict=False)
        if default_root in STRICT_OUTPUT_ROOTS:
            roots.append(default_root)
    unique: list[Path] = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return unique


def _is_text_payload(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    sample = data[:4096]
    if not sample:
        return True
    try:
        sample.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _resolve_output_file(agent_id: str, relative_path: str) -> Path:
    rel = str(relative_path or "").strip().replace("/", "\\")
    if not rel or ".." in Path(rel).parts:
        raise HTTPException(status_code=400, detail="invalid_path")
    if Path(rel).is_absolute():
        raise HTTPException(status_code=400, detail="absolute_path_not_allowed")
    ext = Path(rel).suffix.lower()
    if ext not in ALLOWED_TEXT_EXTENSIONS:
        raise HTTPException(status_code=400, detail="extension_not_allowed")

    roots = _allowed_output_roots(agent_id)
    for root in roots:
        candidate = (root / rel).resolve(strict=False)
        if _within(candidate, root) and candidate.exists() and candidate.is_file():
            return candidate
    raise HTTPException(status_code=404, detail="file_not_found")


def _list_output_files(agent_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for root in _allowed_output_roots(agent_id):
        if not root.exists() or not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in ALLOWED_TEXT_EXTENSIONS:
                continue
            resolved = path.resolve(strict=False)
            if not _within(resolved, root):
                continue
            stat = path.stat()
            rows.append(
                {
                    "name": path.name,
                    "size": int(stat.st_size),
                    "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "relative_path": str(path.relative_to(root)).replace("\\", "/"),
                    "root": str(root.relative_to(ROOT)).replace("\\", "/"),
                }
            )
    rows.sort(key=lambda row: row["modified"], reverse=True)
    return rows


@app.get("/api/agents")
def get_agents() -> dict[str, Any]:
    return _load_registry()


@app.get("/api/agents/requests")
def get_agent_requests() -> dict[str, Any]:
    data = _load_requests()
    return {"requests": _sanitize_requests(data["requests"])}


@app.post("/api/agents/request")
def create_request(payload: AgentRequestIn) -> dict[str, Any]:
    data = _load_requests()
    rows = data["requests"]
    request_id = _next_request_id(rows)
    row = {
        "request_id": request_id,
        "agent_name": payload.agent_name,
        "role": payload.role,
        "purpose": payload.purpose,
        "allowed_actions": payload.allowed_actions,
        "risk_ceiling": payload.risk_ceiling,
        "status": "queued",
    }
    rows.append(row)
    _write_json(REQUESTS_FILE, {"requests": rows})
    _log("api_request_created", {"request_id": request_id, "agent_name": payload.agent_name})
    return {"ok": True, "request": row}


@app.post("/api/agents/build")
def build_agent(payload: BuildIn) -> dict[str, Any]:
    req_data = _load_requests()
    rows = req_data["requests"]
    row = next((r for r in rows if isinstance(r, dict) and str(r.get("request_id")) == payload.request_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="request_id not found")

    template_name = f"request_{payload.request_id.lower()}.json"
    template_path = TEMPLATES_DIR / template_name
    template = {
        "agent_id": str(row.get("agent_name", "")).strip().lower().replace(" ", "_"),
        "name": str(row.get("agent_name", "")).strip(),
        "role": str(row.get("role", "")).strip().lower(),
        "purpose": str(row.get("purpose", "")).strip(),
        "allowed_actions": row.get("allowed_actions", []),
        "risk_ceiling": str(row.get("risk_ceiling", "low")).strip().lower(),
        "entrypoint": "agent.py",
        "version": "1.0",
    }
    _write_json(template_path, template)

    generated = generate_from_template(template_name)
    test_result = test_single_agent(str(Path("01_CORE") / "agents" / template["agent_id"]))

    row["status"] = "built" if test_result["status"] == "PASS" else "blocked"
    _write_json(REQUESTS_FILE, {"requests": rows})

    result = {"ok": test_result["status"] == "PASS", "generated": generated, "test": test_result}
    _log("api_build_result", {"request_id": payload.request_id, "status": row["status"], "test": test_result["status"]})
    return result


@app.post("/api/agents/deploy")
def deploy_agent_endpoint(payload: AgentIdIn) -> dict[str, Any]:
    result = deploy_agent(payload.agent_id)
    _log("api_deploy_result", {"agent_id": payload.agent_id, "ok": result.get("ok", False)})
    if not result.get("ok", False):
        raise HTTPException(status_code=400, detail=result)
    return result


@app.post("/api/agents/stop")
def stop_agent_endpoint(payload: AgentIdIn) -> dict[str, Any]:
    result = stop_agent(payload.agent_id)
    _log("api_stop_result", {"agent_id": payload.agent_id, "ok": result.get("ok", False)})
    if not result.get("ok", False):
        raise HTTPException(status_code=400, detail=result)
    return result


@app.get("/api/agents/activity/list")
def get_agent_activity_list() -> dict[str, Any]:
    registered = _registry_agent_ids()
    AGENT_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    available: list[str] = []
    for path in AGENT_LOGS_DIR.glob("*.jsonl"):
        agent_id = path.stem
        if agent_id in registered:
            available.append(agent_id)
    available.sort()
    return {"agent_ids": available}


@app.get("/api/agents/activity")
def get_agent_activity(agent_id: str, lines: int = 200, search: str = "") -> dict[str, Any]:
    safe_agent_id = str(agent_id).strip()
    if not VALID_AGENT_ID.match(safe_agent_id):
        raise HTTPException(status_code=400, detail="invalid_agent_id")
    if safe_agent_id not in _registry_agent_ids():
        raise HTTPException(status_code=404, detail="agent_not_registered")
    safe_lines = max(1, min(int(lines), 1000))
    safe_search = str(search or "")[:120]
    rows = _read_agent_log(safe_agent_id, safe_lines, safe_search)
    return {"agent_id": safe_agent_id, "lines": safe_lines, "search": safe_search, "events": rows}


@app.get("/api/agents/outputs/list")
def get_agent_outputs_list(agent_id: str) -> dict[str, Any]:
    safe_agent_id = str(agent_id).strip()
    if not VALID_AGENT_ID.match(safe_agent_id):
        raise HTTPException(status_code=400, detail="invalid_agent_id")
    if safe_agent_id not in _registry_agent_ids():
        raise HTTPException(status_code=404, detail="agent_not_registered")
    return {"agent_id": safe_agent_id, "files": _list_output_files(safe_agent_id)}


@app.get("/api/agents/outputs/read")
def get_agent_output_read(agent_id: str, path: str) -> dict[str, Any]:
    safe_agent_id = str(agent_id).strip()
    if not VALID_AGENT_ID.match(safe_agent_id):
        raise HTTPException(status_code=400, detail="invalid_agent_id")
    if safe_agent_id not in _registry_agent_ids():
        raise HTTPException(status_code=404, detail="agent_not_registered")

    file_path = _resolve_output_file(safe_agent_id, path)
    size = file_path.stat().st_size
    if size > MAX_READ_BYTES:
        raise HTTPException(status_code=400, detail="file_too_large")
    data = file_path.read_bytes()
    if not _is_text_payload(data):
        raise HTTPException(status_code=400, detail="binary_not_allowed")
    return {
        "agent_id": safe_agent_id,
        "path": str(path).replace("\\", "/"),
        "size": size,
        "content": data.decode("utf-8", errors="replace"),
    }


@app.get("/api/agents/kpi")
def get_agents_kpi() -> dict[str, Any]:
    try:
        payload = generate_kpi_state()
    except Exception as exc:
        _log("api_kpi_error", {"error": str(exc)})
        payload = _read_json(KPI_STATE_FILE, {"generated_at": "", "agents": []})
    return payload


def run_api() -> None:
    import uvicorn

    port = _find_open_port(8793, 8810)
    PORT_FILE.write_text(str(port), encoding="ascii")
    _log("api_start", {"host": "127.0.0.1", "port": port})
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    run_api()
