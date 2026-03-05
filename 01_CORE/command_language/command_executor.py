from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class CommandExecutor:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.core = self.root / "01_CORE"
    self.state_file = self.root / "01_CORE" / "command_language" / "state" / "agents_state.json"
    self.memory_file = self.root / "01_CORE" / "command_language" / "state" / "memory_store.json"

  def system_status(self, parameter: str = "") -> dict[str, Any]:
    modules = [x for x in self.core.iterdir() if x.is_dir()] if self.core.exists() else []
    tools = list((self.root / "tools").rglob("*")) if (self.root / "tools").exists() else []
    return {
      "ok": True,
      "time": _utc_now_iso(),
      "modules_count": len(modules),
      "tools_count": len([x for x in tools if x.is_file()]),
      "system_map_exists": (self.core / "system_map" / "system_map.json").exists(),
    }

  def system_map(self, parameter: str = "") -> dict[str, Any]:
    script = self.core / "system_map" / "system_map_generator.py"
    if not script.exists():
      return {"ok": False, "error": f"Missing map generator: {script}"}
    run = subprocess.run(
      ["python", str(script)],
      cwd=str(self.root),
      capture_output=True,
      text=True,
      check=False,
    )
    return {
      "ok": run.returncode == 0,
      "exit_code": run.returncode,
      "stdout": (run.stdout or "")[-2000:],
      "stderr": (run.stderr or "")[-2000:],
      "map_path": str(self.core / "system_map" / "system_map.json"),
    }

  def system_repair(self, parameter: str = "") -> dict[str, Any]:
    checks: list[str] = []
    repaired: list[str] = []
    required_paths = [
      self.root / "01_CORE" / "command_language" / "logs",
      self.root / "01_CORE" / "command_language" / "state",
      self.root / "01_CORE" / "system_map",
    ]
    for path in required_paths:
      checks.append(str(path))
      if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
        repaired.append(str(path))
    return {"ok": True, "checked": checks, "repaired": repaired}

  def agent_list(self, parameter: str = "") -> dict[str, Any]:
    state = self._read_json(self.state_file, {"agents": {}})
    return {"ok": True, "agents": state.get("agents", {})}

  def agent_start(self, parameter: str) -> dict[str, Any]:
    agent_id = parameter.strip()
    state = self._read_json(self.state_file, {"agents": {}})
    agents = state.setdefault("agents", {})
    agents[agent_id] = {"status": "running", "updated_at": _utc_now_iso()}
    self._write_json(self.state_file, state)
    return {"ok": True, "agent_id": agent_id, "status": "running"}

  def agent_stop(self, parameter: str) -> dict[str, Any]:
    agent_id = parameter.strip()
    state = self._read_json(self.state_file, {"agents": {}})
    agents = state.setdefault("agents", {})
    agents[agent_id] = {"status": "stopped", "updated_at": _utc_now_iso()}
    self._write_json(self.state_file, state)
    return {"ok": True, "agent_id": agent_id, "status": "stopped"}

  def tool_list(self, parameter: str = "") -> dict[str, Any]:
    tools_root = self.root / "tools"
    scripts: list[str] = []
    if tools_root.exists():
      for item in tools_root.rglob("*"):
        if item.is_file() and item.suffix.lower() in {".ps1", ".py", ".bat", ".cmd", ".sh"}:
          scripts.append(str(item.relative_to(self.root)).replace("\\", "/"))
    return {"ok": True, "tools": sorted(scripts)}

  def tool_run(self, parameter: str) -> dict[str, Any]:
    script = self._resolve_script(parameter)
    run = self._run_script(script)
    run["path"] = str(script)
    return run

  def workflow_run(self, parameter: str) -> dict[str, Any]:
    workflow = parameter.strip()
    if not workflow:
      return {"ok": False, "error": "workflow parameter is required"}
    candidates = [
      self.root / workflow,
      self.root / "tools" / workflow,
      self.root / "05_SCRIPTS" / workflow,
      self.root / "01_CORE" / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "scripts" / workflow,
    ]
    script = next((x for x in candidates if x.exists() and x.is_file()), None)
    if script is None:
      return {"ok": False, "error": f"workflow not found: {workflow}"}
    run = self._run_script(script)
    run["workflow"] = workflow
    return run

  def memory_search(self, parameter: str) -> dict[str, Any]:
    query = parameter.strip().lower()
    data = self._read_json(self.memory_file, {"items": []})
    rows = data.get("items", [])
    hits = [
      item
      for item in rows
      if query in str(item.get("key", "")).lower() or query in str(item.get("value", "")).lower()
    ]
    return {"ok": True, "query": query, "hits": hits, "count": len(hits)}

  def memory_store(self, parameter: str) -> dict[str, Any]:
    text = parameter.strip()
    if "=" not in text:
      return {"ok": False, "error": "memory store expects key=value"}
    key, value = text.split("=", 1)
    row = {"key": key.strip(), "value": value.strip(), "stored_at": _utc_now_iso()}
    data = self._read_json(self.memory_file, {"items": []})
    data.setdefault("items", []).append(row)
    self._write_json(self.memory_file, data)
    return {"ok": True, "stored": row}

  def _resolve_script(self, parameter: str) -> Path:
    raw = parameter.strip().replace("/", "\\")
    candidate = (self.root / raw).resolve(strict=False)
    if not self._within(candidate, self.root):
      raise PermissionError("Tool path outside workspace root.")
    if not candidate.exists() or not candidate.is_file():
      raise FileNotFoundError(f"Tool not found: {candidate}")
    if candidate.suffix.lower() not in {".ps1", ".py", ".cmd", ".bat", ".sh"}:
      raise ValueError(f"Unsupported tool type: {candidate.suffix}")
    return candidate

  def _run_script(self, script: Path) -> dict[str, Any]:
    ext = script.suffix.lower()
    if ext == ".py":
      cmd = ["python", str(script)]
    elif ext == ".ps1":
      cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    else:
      cmd = [str(script)]
    run = subprocess.run(
      cmd,
      cwd=str(self.root),
      capture_output=True,
      text=True,
      check=False,
    )
    return {
      "ok": run.returncode == 0,
      "exit_code": run.returncode,
      "stdout": (run.stdout or "")[-3000:],
      "stderr": (run.stderr or "")[-3000:],
    }

  def _within(self, path: Path, root: Path) -> bool:
    try:
      path.resolve(strict=False).relative_to(root.resolve(strict=False))
      return True
    except ValueError:
      return False

  def _read_json(self, path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
      return dict(default)
    try:
      data = json.loads(path.read_text(encoding="utf-8"))
      if isinstance(data, dict):
        return data
      return dict(default)
    except json.JSONDecodeError:
      return dict(default)

  def _write_json(self, path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
