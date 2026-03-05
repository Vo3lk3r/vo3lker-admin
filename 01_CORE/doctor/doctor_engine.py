from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
DOCTOR_DIR = ROOT / "01_CORE" / "doctor"
CHECKS_FILE = DOCTOR_DIR / "doctor_checks.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_in_root(path: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(ROOT)
    except ValueError as exc:
        raise ValueError(f"path outside sandbox root blocked: {resolved}") from exc
    return resolved


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, payload: Any) -> None:
    ensure_in_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_log(path: Path, event: str, payload: dict[str, Any]) -> None:
    ensure_in_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": now_iso(), "event": event, "payload": payload}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def read_port(port_file: Path) -> int | None:
    if not port_file.exists():
        return None
    raw = port_file.read_text(encoding="utf-8", errors="replace").strip()
    if not raw.isdigit():
        return None
    return int(raw)


def http_check(url: str, timeout_sec: int) -> tuple[bool, int, str]:
    try:
        with urlopen(url, timeout=timeout_sec) as response:
            status = int(getattr(response, "status", response.getcode()))
            return status == 200, status, ""
    except URLError as exc:
        return False, 0, str(exc.reason)
    except Exception as exc:  # noqa: BLE001
        return False, 0, str(exc)


def system_metrics() -> dict[str, Any]:
    cpu_info: dict[str, Any] = {"cores": 0}
    ram_info: dict[str, Any] = {"total_mb": 0, "used_mb": 0, "free_mb": 0}
    try:
        import psutil  # type: ignore

        cpu_info["cores"] = int(psutil.cpu_count(logical=True) or 0)
        mem = psutil.virtual_memory()
        ram_info = {
            "total_mb": int(mem.total / (1024 * 1024)),
            "used_mb": int(mem.used / (1024 * 1024)),
            "free_mb": int(mem.available / (1024 * 1024)),
        }
    except Exception:
        cpu_info["cores"] = 0

    disk = shutil.disk_usage(str(ROOT))
    disk_info = {
        "total_gb": round(disk.total / (1024**3), 2),
        "used_gb": round(disk.used / (1024**3), 2),
        "free_gb": round(disk.free / (1024**3), 2),
    }
    return {"cpu": cpu_info, "ram": ram_info, "disk": disk_info}


def check_runners(path: Path) -> dict[str, Any]:
    data = read_json(path, [])
    ok = isinstance(data, list)
    count = len(data) if isinstance(data, list) else 0
    return {"ok": ok, "count": count}


def check_queue(path: Path) -> dict[str, Any]:
    data = read_json(path, [])
    if not isinstance(data, list):
        return {"ok": False, "length": 0}
    return {"ok": True, "length": len(data)}


def check_logs(paths: list[Path]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    all_ok = True
    for path in paths:
        exists = path.exists()
        size = int(path.stat().st_size) if exists else 0
        rows.append({"path": str(path), "exists": exists, "size_bytes": size})
        if not exists:
            all_ok = False
    return {"ok": all_ok, "files": rows}


def check_scripts(paths: list[Path]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    all_ok = True
    for path in paths:
        exists = path.exists()
        rows.append({"path": str(path), "exists": exists})
        if not exists:
            all_ok = False
    return {"ok": all_ok, "files": rows}


def build_repairs(result: dict[str, Any]) -> list[str]:
    suggestions: list[str] = []
    if not result["dashboard"]["ok"]:
        suggestions.append("Run: pwsh -File .\\01_CORE\\monitoring\\scripts\\ensure_dashboard.ps1")
    if not result["runners"]["ok"]:
        suggestions.append("Validate and rebuild: .\\01_CORE\\runners\\runners.json")
    if not result["logs"]["ok"]:
        suggestions.append("Create missing log files under .\\01_CORE\\monitoring\\logs\\")
    if not result["scripts"]["ok"]:
        suggestions.append("Restore missing script(s) in .\\01_CORE\\monitoring\\scripts\\")
    if not result["api"]["ok"]:
        suggestions.append("Restart dashboard and recheck /api/status and /api/actions")
    return suggestions


def build_md(result: dict[str, Any]) -> str:
    status_lines = result["status_lines"]
    repairs = result["repair_suggestions"]
    lines: list[str] = []
    lines.append("# VO3LK3R Health Report")
    lines.append("")
    lines.append(f"- Generated at: `{result['generated_at']}`")
    lines.append("")
    lines.extend([f"- {line}" for line in status_lines])
    lines.append("")
    lines.append("## Details")
    lines.append(f"- SYSTEM: `{json.dumps(result['system'], ensure_ascii=True)}`")
    lines.append(f"- DASHBOARD: `{json.dumps(result['dashboard'], ensure_ascii=True)}`")
    lines.append(f"- RUNNERS: `{json.dumps(result['runners'], ensure_ascii=True)}`")
    lines.append(f"- QUEUE: `{json.dumps(result['queue'], ensure_ascii=True)}`")
    lines.append(f"- LOGS: `{json.dumps(result['logs'], ensure_ascii=True)}`")
    lines.append(f"- SCRIPTS: `{json.dumps(result['scripts'], ensure_ascii=True)}`")
    lines.append(f"- API: `{json.dumps(result['api'], ensure_ascii=True)}`")
    lines.append("")
    if repairs:
        lines.append("## Repair Suggestions")
        for item in repairs:
            lines.append(f"- {item}")
    else:
        lines.append("## Repair Suggestions")
        lines.append("- No repair action required.")
    lines.append("")
    return "\n".join(lines)


def run() -> int:
    checks = read_json(ensure_in_root(CHECKS_FILE), {})
    if not isinstance(checks, dict):
        raise ValueError("invalid doctor_checks.json")

    paths_cfg = checks.get("paths", {})
    if not isinstance(paths_cfg, dict):
        raise ValueError("doctor_checks.json missing paths")

    def p(key: str) -> Path:
        return ensure_in_root(ROOT / str(paths_cfg[key]))

    doctor_log = p("doctor_log")
    report_json = p("report_json")
    report_md = p("report_md")

    append_log(doctor_log, "doctor_start", {"root": str(ROOT)})

    sys = system_metrics()
    port = read_port(p("port_file"))
    http_timeout = int((checks.get("timeouts", {}) or {}).get("http_seconds", 5))

    dash = {"ok": False, "port": port, "url": "", "status_code": 0, "error": ""}
    if port is not None:
        dash_url = f"http://127.0.0.1:{port}/api/status"
        ok, code, err = http_check(dash_url, http_timeout)
        dash = {"ok": ok, "port": port, "url": dash_url, "status_code": code, "error": err}

    runners = check_runners(p("runners_file"))
    queue = check_queue(p("queue_file"))
    logs = check_logs([p("log_server"), p("log_runner"), p("log_self_heal")])
    scripts = check_scripts([p("script_start_dashboard"), p("script_stop_dashboard"), p("script_healthcheck")])

    api_checks: list[dict[str, Any]] = []
    api_ok = True
    api_paths = checks.get("api_paths", [])
    if not isinstance(api_paths, list):
        api_paths = []
    if port is None:
        api_ok = False
    else:
        for path in api_paths:
            route = str(path)
            url = f"http://127.0.0.1:{port}{route}"
            ok, code, err = http_check(url, http_timeout)
            api_checks.append({"path": route, "url": url, "ok": ok, "status_code": code, "error": err})
            if not ok:
                api_ok = False
    api = {"ok": api_ok, "checks": api_checks}

    status_lines = [
        "SYSTEM OK" if sys["cpu"]["cores"] > 0 and sys["disk"]["total_gb"] > 0 else "SYSTEM ERROR",
        "DASHBOARD OK" if dash["ok"] else "DASHBOARD ERROR",
        "RUNNERS OK" if runners["ok"] else "RUNNERS ERROR",
        "QUEUE OK" if queue["ok"] else "QUEUE ERROR",
        "LOGS OK" if logs["ok"] else "LOGS ERROR",
        "SCRIPTS OK" if scripts["ok"] else "SCRIPTS ERROR",
        "API OK" if api["ok"] else "API ERROR",
    ]

    result = {
        "generated_at": now_iso(),
        "root": str(ROOT),
        "system": sys,
        "dashboard": dash,
        "runners": runners,
        "queue": queue,
        "logs": logs,
        "scripts": scripts,
        "api": api,
        "status_lines": status_lines,
    }
    result["repair_suggestions"] = build_repairs(result)

    write_json(report_json, result)
    report_md.write_text(build_md(result), encoding="utf-8")
    append_log(doctor_log, "doctor_complete", {"ok": True, "report_json": str(report_json), "report_md": str(report_md)})

    print(json.dumps({"ok": True, "report_json": str(report_json), "report_md": str(report_md)}, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
