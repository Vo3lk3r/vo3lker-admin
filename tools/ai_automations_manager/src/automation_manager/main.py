from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib import request as urlrequest
from urllib.error import URLError

import yaml


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def append_log(log_file: Path, line: str) -> None:
    ensure_dir(log_file.parent)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def is_autopilot_off() -> bool:
    return os.getenv("AUTOPILOT_OFF", "").strip() in {"1", "true", "TRUE", "on", "ON"}


def path_is_allowlisted(path: Path, allowlist_bases: List[str]) -> bool:
    try:
        p = path.resolve()
    except Exception:
        return False
    for base in allowlist_bases:
        try:
            b = Path(base).resolve()
            if str(p).lower().startswith(str(b).lower()):
                return True
        except Exception:
            continue
    return False


@dataclass
class TaskResult:
    ok: bool
    summary: str
    details: str = ""


class PluginError(RuntimeError):
    pass


# ---------------- Plugins (safe) ----------------

def plugin_git_guard_status(repo_path: str) -> TaskResult:
    """Run 'git status' and return a short summary. Read-only."""
    rp = Path(repo_path)
    if not (rp / ".git").exists():
        return TaskResult(False, "Kein Git-Repo gefunden", f"Pfad: {repo_path}")
    try:
        cp = subprocess.run(
            ["git", "-C", str(rp), "status", "--porcelain=v1", "--branch"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        out = (cp.stdout or "").strip()
        err = (cp.stderr or "").strip()
        if cp.returncode != 0:
            return TaskResult(False, "git status fehlgeschlagen", err[:500])
        dirty = any(line and not line.startswith("##") for line in out.splitlines())
        summary = "Git: CLEAN" if not dirty else "Git: DIRTY (Änderungen vorhanden)"
        return TaskResult(True, summary, out[:2000])
    except Exception as e:
        return TaskResult(False, "git status Exception", str(e)[:500])


def plugin_file_watch_scan_folder(folder: str, pattern: str) -> TaskResult:
    """List matching files. Read-only."""
    fp = Path(folder)
    if not fp.exists():
        return TaskResult(False, "Ordner existiert nicht", f"Pfad: {folder}")
    matches: List[str] = []
    for p in fp.iterdir():
        if p.is_file() and fnmatch.fnmatch(p.name, pattern):
            matches.append(p.name)
    matches.sort()
    summary = f"Gefunden: {len(matches)} Datei(en) ({pattern})"
    return TaskResult(True, summary, "\n".join(matches[:200]))


def plugin_http_probe_get_json(
    endpoint: str,
    expect_key: str = "ok",
    expect_value: Any = True,
    timeout_seconds: int = 5,
) -> TaskResult:
    """Probe a JSON endpoint via GET and validate one expected key/value pair."""
    if not endpoint.lower().startswith(("http://", "https://")):
        return TaskResult(False, "Ungültiger Endpoint", endpoint)
    try:
        req = urlrequest.Request(endpoint, method="GET")
        with urlrequest.urlopen(req, timeout=max(1, int(timeout_seconds))) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")
        if status < 200 or status >= 300:
            return TaskResult(False, f"HTTP Probe fehlgeschlagen (status={status})", body[:500])
        try:
            data = json.loads(body)
        except Exception:
            return TaskResult(False, "HTTP Probe: Antwort ist kein JSON", body[:500])
        actual = data.get(expect_key)
        ok = actual == expect_value
        summary = f"HTTP Probe: {expect_key}={actual!r} (expected {expect_value!r})"
        return TaskResult(ok, summary, json.dumps(data, ensure_ascii=False)[:2000])
    except URLError as e:
        return TaskResult(False, "HTTP Probe URLError", str(e)[:500])
    except Exception as e:
        return TaskResult(False, "HTTP Probe Exception", str(e)[:500])


def plugin_process_guard_ensure_http_service(
    endpoint: str,
    start_script: str,
    port: int = 8787,
    timeout_seconds: int = 3,
) -> TaskResult:
    """
    Ensure an HTTP service is up; if probe fails, start the service script and probe again.
    Includes one retry and a short stderr log tail in failure details.
    """
    runtime_dir = Path(start_script).resolve().parent.parent / "runtime"
    stderr_log = runtime_dir / "broker.stderr.log"

    first = plugin_http_probe_get_json(
        endpoint=endpoint,
        expect_key="ok",
        expect_value=True,
        timeout_seconds=timeout_seconds,
    )
    if first.ok:
        return TaskResult(True, "Service already healthy", first.summary)

    last_probe = first
    for _attempt in range(2):
        try:
            subprocess.Popen(
                [
                    "pwsh",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    start_script,
                    "-Port",
                    str(int(port)),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                cwd=str(Path(start_script).resolve().parent.parent),
                close_fds=True,
            )
        except Exception as e:
            return TaskResult(False, "Service start failed", str(e)[:500])

        time.sleep(2)
        last_probe = plugin_http_probe_get_json(
            endpoint=endpoint,
            expect_key="ok",
            expect_value=True,
            timeout_seconds=timeout_seconds,
        )
        if last_probe.ok:
            return TaskResult(True, "Service restarted and healthy", last_probe.summary)

    log_tail = ""
    try:
        if stderr_log.exists():
            lines = stderr_log.read_text(encoding="utf-8", errors="replace").splitlines()
            log_tail = "\n".join(lines[-20:])
    except Exception:
        log_tail = ""

    details = last_probe.summary
    if log_tail:
        details = f"{details}\n--- broker.stderr.log (tail) ---\n{log_tail}"
    return TaskResult(False, "Service restart attempted, still unhealthy", details[:4000])


# ---------------- Runner ----------------

def load_state(state_path: Path) -> Dict[str, Any]:
    if not state_path.exists():
        return {"tasks": {}}
    try:
        return json.loads(state_path.read_text(encoding="utf-8"))
    except Exception:
        return {"tasks": {}}


def save_state(state_path: Path, state: Dict[str, Any]) -> None:
    ensure_dir(state_path.parent)
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def due(task_id: str, every_minutes: int, state: Dict[str, Any]) -> bool:
    tasks = state.setdefault("tasks", {})
    t = tasks.setdefault(task_id, {})
    last = t.get("last_run_at")
    if not last:
        return True
    try:
        last_dt = datetime.fromisoformat(last)
    except Exception:
        return True
    return now_utc() >= last_dt + timedelta(minutes=every_minutes)


def mark_run(task_id: str, state: Dict[str, Any], ok: bool) -> None:
    tasks = state.setdefault("tasks", {})
    t = tasks.setdefault(task_id, {})
    t["last_run_at"] = iso(now_utc())
    if ok:
        t["error_count"] = 0
        t["paused"] = False
    else:
        t["error_count"] = int(t.get("error_count", 0)) + 1
        if t["error_count"] >= int(t.get("max_failures_before_pause", 3)):
            t["paused"] = True


def run_task(task_cfg: Dict[str, Any], allowlist_bases: List[str]) -> TaskResult:
    ttype = task_cfg.get("type", "plugin_call")
    if ttype != "plugin_call":
        # shell_command is intentionally blocked by default
        return TaskResult(False, "Task-Typ blockiert", f"type={ttype} (nur plugin_call erlaubt)")

    plugin = (task_cfg.get("plugin") or {})
    name = plugin.get("name")
    action = plugin.get("action")
    args = plugin.get("args") or {}

    # Allowlist checks on all path-like args (simple heuristic)
    for k, v in args.items():
        if isinstance(v, str) and (":" in v or v.startswith(("/", "\\"))):
            if v.lower().startswith(("http://", "https://")):
                continue
            if not path_is_allowlisted(Path(v), allowlist_bases):
                return TaskResult(False, "Pfad nicht erlaubt (Allowlist)", f"{k}={v}")

    if name == "git_guard" and action == "status":
        return plugin_git_guard_status(args.get("repo_path", ""))
    if name == "file_watch" and action == "scan_folder":
        return plugin_file_watch_scan_folder(args.get("folder", ""), args.get("pattern", "*"))
    if name == "http_probe" and action == "get_json":
        return plugin_http_probe_get_json(
            endpoint=args.get("endpoint", ""),
            expect_key=args.get("expect_key", "ok"),
            expect_value=args.get("expect_value", True),
            timeout_seconds=int(args.get("timeout_seconds", 5)),
        )
    if name == "process_guard" and action == "ensure_http_service":
        return plugin_process_guard_ensure_http_service(
            endpoint=args.get("endpoint", ""),
            start_script=args.get("start_script", ""),
            port=int(args.get("port", 8787)),
            timeout_seconds=int(args.get("timeout_seconds", 3)),
        )

    return TaskResult(False, "Unbekanntes Plugin/Action", f"{name}.{action}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, help="Path to automations.yaml")
    ap.add_argument("--once", action="store_true", help="Run one tick and exit")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfg = load_yaml(cfg_path)

    allowlist_bases = cfg.get("allowlist_bases") or []
    state_path = Path(cfg.get("state_path", "state/state.json"))
    log_dir = Path(cfg.get("log_dir", "logs"))
    manager_log = log_dir / "manager.log"

    append_log(manager_log, f"[{iso(now_utc())}] manager_start config={cfg_path}")

    if is_autopilot_off():
        append_log(manager_log, f"[{iso(now_utc())}] AUTOPILOT_OFF=1 → no actions")
        return 0

    state = load_state(state_path)

    tasks = cfg.get("tasks") or []
    ran_any = False

    for t in tasks:
        tid = t.get("id", "unknown")
        enabled = bool(t.get("enabled", True))
        schedule = t.get("schedule") or {}
        every = int(schedule.get("every_minutes", 0))
        limits = t.get("limits") or {}
        max_fail = int(limits.get("max_failures_before_pause", 3))

        st = state.setdefault("tasks", {}).setdefault(tid, {})
        st["max_failures_before_pause"] = max_fail

        if not enabled:
            continue
        if st.get("paused"):
            continue
        if every <= 0:
            continue
        if not due(tid, every, state):
            continue

        ran_any = True
        run_log = log_dir / "runs" / f"{tid}_{now_utc().strftime('%Y%m%d_%H%M%S')}.log"
        append_log(run_log, f"[{iso(now_utc())}] task_start id={tid}")

        res = run_task(t, allowlist_bases)
        append_log(run_log, f"[{iso(now_utc())}] ok={res.ok} summary={res.summary}")
        if res.details:
            append_log(run_log, res.details[:5000])

        mark_run(tid, state, res.ok)
        save_state(state_path, state)

        append_log(manager_log, f"[{iso(now_utc())}] task_end id={tid} ok={res.ok} summary={res.summary}")

    if not ran_any:
        append_log(manager_log, f"[{iso(now_utc())}] no_due_tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
