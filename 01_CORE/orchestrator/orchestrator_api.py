from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[2]
ORCHESTRATOR_DIR = ROOT / "01_CORE" / "orchestrator"
RUNNER_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_topics_run.ps1"
STOP_MANAGER_SCRIPT = ROOT / "01_CORE" / "orchestrator" / "stop_manager.py"
TOPIC_RUNS_DIR = ROOT / "04_OUTPUT" / "topic_runs"
RUN_STATE_FILE = ORCHESTRATOR_DIR / "topic_api_runs.json"
CURRENT_RUN_STATE_FILE = ORCHESTRATOR_DIR / "run_state.json"
PORT_FILE = ORCHESTRATOR_DIR / "port.txt"
TOPIC_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
CONTROL_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "control_matrix.log"
RUN_LOG_DIR = ORCHESTRATOR_DIR / "runs"
TOPICS = ["AI BUSINESS LAB", "DIGITAL MONEY MAP", "HIDDEN HISTORY"]
MAX_TAIL_LINES = 40
MAX_PORT_TRIES = 25

app = FastAPI(title="VO3LK3R Orchestrator API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _now_iso() -> str:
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


def _append_log(event: str, payload: dict[str, Any]) -> None:
    CONTROL_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso(), "event": event, "payload": payload}
    with CONTROL_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _load_runs() -> dict[str, Any]:
    data = _read_json(RUN_STATE_FILE, {"runs": {}})
    if not isinstance(data, dict):
        return {"runs": {}}
    runs = data.get("runs")
    if not isinstance(runs, dict):
        return {"runs": {}}
    return data


def _save_runs(data: dict[str, Any]) -> None:
    _write_json(RUN_STATE_FILE, data)


def _tail_lines(path: Path, limit: int = MAX_TAIL_LINES) -> list[str]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-limit:]


def _parse_progress(run_id: str) -> int:
    if not TOPIC_LOG.exists():
        return 0
    count = 0
    for line in TOPIC_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if str(row.get("run_id", "")) != run_id:
            continue
        if str(row.get("event", "")) == "topic_run":
            count += 1
    return count


def _pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", f"Get-Process -Id {pid} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=8,
        check=False,
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _pick_port(base: int = 8794) -> int:
    for port in range(base, base + MAX_PORT_TRIES):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("no_free_port_for_orchestrator_api")


def _refresh_run_state(run_row: dict[str, Any]) -> dict[str, Any]:
    pid = int(run_row.get("pid", 0))
    done_file = Path(str(run_row.get("done_file", "")))
    running = _pid_running(pid)
    status = str(run_row.get("status", "unknown"))
    if done_file.exists():
        code_text = done_file.read_text(encoding="utf-8", errors="replace").strip()
        try:
            exit_code = int(code_text)
        except ValueError:
            exit_code = 1
        run_row["exit_code"] = exit_code
        run_row["status"] = "completed" if exit_code == 0 else "failed"
        run_row["finished_at"] = run_row.get("finished_at", _now_iso())
    elif status == "running" and not running:
        run_row["status"] = "failed"
        run_row["exit_code"] = int(run_row.get("exit_code", 1))
        run_row["finished_at"] = run_row.get("finished_at", _now_iso())
    return run_row


@app.on_event("startup")
def on_startup() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    ORCHESTRATOR_DIR.mkdir(parents=True, exist_ok=True)
    RUN_LOG_DIR.mkdir(parents=True, exist_ok=True)
    TOPIC_RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if not RUN_STATE_FILE.exists():
        _write_json(RUN_STATE_FILE, {"runs": {}})
    _append_log("topics_api_startup", {"ok": True})


@app.get("/api/topics/config")
def api_topics_config() -> dict[str, Any]:
    _append_log("topics_api_request", {"method": "GET", "path": "/api/topics/config"})
    return {"topics": TOPICS}


@app.post("/api/topics/run")
def api_topics_run() -> dict[str, Any]:
    _append_log("topics_api_request", {"method": "POST", "path": "/api/topics/run"})
    if not RUNNER_SCRIPT.exists():
        raise HTTPException(status_code=500, detail="runner_script_missing")

    run_id = f"TRUN-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
    run_log = RUN_LOG_DIR / f"{run_id}.log"
    done_file = RUN_LOG_DIR / f"{run_id}.exit"
    if done_file.exists():
        done_file.unlink()

    command = (
        f"& '{RUNNER_SCRIPT}' ; "
        f"$code = $LASTEXITCODE ; "
        f"Set-Content -Path '{done_file}' -Value $code -Encoding ASCII ; "
        f"exit $code"
    )
    env = {"VO3LKR_TOPIC_RUN_ID": run_id}
    proc_env = {**os.environ, **env}
    with run_log.open("a", encoding="utf-8") as sink:
        proc = subprocess.Popen(
            ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            cwd=str(ROOT),
            stdout=sink,
            stderr=subprocess.STDOUT,
            text=True,
            env=proc_env,
        )

    state = _load_runs()
    state["runs"][run_id] = {
        "run_id": run_id,
        "started_at": _now_iso(),
        "status": "running",
        "pid": proc.pid,
        "log_file": str(run_log),
        "done_file": str(done_file),
        "script": str(RUNNER_SCRIPT),
    }
    _save_runs(state)
    _append_log("topics_run_started", {"run_id": run_id, "pid": proc.pid})
    return {"run_id": run_id, "status": "running"}


@app.get("/api/topics/status")
def api_topics_status(run_id: str = Query(..., min_length=8, max_length=80)) -> dict[str, Any]:
    _append_log("topics_api_request", {"method": "GET", "path": "/api/topics/status", "run_id": run_id})
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", run_id):
        raise HTTPException(status_code=400, detail="invalid_run_id")
    state = _load_runs()
    run_row = state.get("runs", {}).get(run_id)
    if not isinstance(run_row, dict):
        raise HTTPException(status_code=404, detail="run_not_found")

    run_row = _refresh_run_state(run_row)
    state["runs"][run_id] = run_row
    _save_runs(state)

    topic_index = _parse_progress(run_id)
    log_file = Path(str(run_row.get("log_file", "")))
    tail = _tail_lines(log_file, MAX_TAIL_LINES)
    return {
        "run_id": run_id,
        "status": run_row.get("status", "unknown"),
        "topic_index": topic_index,
        "topic_total": len(TOPICS),
        "last_log_lines": tail,
        "started_at": run_row.get("started_at", ""),
        "finished_at": run_row.get("finished_at", ""),
        "exit_code": run_row.get("exit_code"),
    }


@app.get("/api/topics/results")
def api_topics_results() -> dict[str, Any]:
    _append_log("topics_api_request", {"method": "GET", "path": "/api/topics/results"})
    rows: list[dict[str, Any]] = []
    if TOPIC_RUNS_DIR.exists():
        dirs = [p for p in TOPIC_RUNS_DIR.iterdir() if p.is_dir() and p.name.startswith("TOPIC-")]
        dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for row in dirs[:50]:
            stat = row.stat()
            kpi = _read_json(row / "kpi_score.json", {})
            rows.append(
                {
                    "name": row.name,
                    "path": str(row),
                    "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "score_0_100": int(kpi.get("score_0_100", 0)) if isinstance(kpi, dict) and isinstance(kpi.get("score_0_100"), int) else None,
                    "kpi_status": str(kpi.get("status", "")) if isinstance(kpi, dict) else "",
                }
            )
    return {"results": rows}


@app.post("/api/topics/stop")
def api_topics_stop(payload: dict[str, Any]) -> dict[str, Any]:
    _append_log("topics_api_request", {"method": "POST", "path": "/api/topics/stop"})
    run_id = str(payload.get("run_id", "")).strip()
    if not run_id or not re.fullmatch(r"[A-Za-z0-9._:-]+", run_id):
        raise HTTPException(status_code=400, detail="invalid_run_id")
    current = _read_json(CURRENT_RUN_STATE_FILE, {})
    current_run_id = str(current.get("run_id", "")).strip() if isinstance(current, dict) else ""
    if current_run_id != run_id:
        raise HTTPException(status_code=409, detail="run_id_mismatch_run_state")
    if not STOP_MANAGER_SCRIPT.exists():
        raise HTTPException(status_code=500, detail="stop_manager_missing")

    proc = subprocess.run(
        ["python", str(STOP_MANAGER_SCRIPT), "--run-id", run_id],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    stdout = (proc.stdout or "").strip()
    try:
        result = json.loads(stdout) if stdout else {}
    except json.JSONDecodeError:
        result = {"ok": False, "error": "invalid_stop_manager_output", "stdout": stdout}
    _append_log("topics_run_stop", {"run_id": run_id, "exit_code": proc.returncode, "result": result})
    if proc.returncode != 0 and not result.get("ok", False):
        raise HTTPException(status_code=500, detail=result.get("error", "stop_failed"))
    return result


def run_api() -> None:
    import uvicorn

    port = _pick_port(8794)
    PORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    PORT_FILE.write_text(str(port) + "\n", encoding="ascii")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    run_api()
