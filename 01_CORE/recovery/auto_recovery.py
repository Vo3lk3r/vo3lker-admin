from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid config object: {path}")
    return data


def is_inside_root(candidate: Path, root: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def resolve_in_root(root: Path, relative_path: str) -> Path:
    resolved = (root / relative_path).resolve()
    if not is_inside_root(resolved, root):
        raise ValueError(f"Path outside workspace root blocked: {resolved}")
    return resolved


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def append_log(path: Path, service: str, status: str, recovery_action: str) -> None:
    ensure_parent(path)
    line = f"{now_iso()} service={service} status={status} recovery_action={recovery_action}"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def read_port(port_file: Path) -> int:
    if not port_file.exists():
        raise FileNotFoundError(f"Missing port file: {port_file}")
    raw = port_file.read_text(encoding="utf-8").strip()
    if not raw.isdigit():
        raise ValueError(f"Invalid port in {port_file}: {raw!r}")
    return int(raw)


def check_endpoint(base_url: str, path: str, timeout_seconds: int) -> tuple[bool, str]:
    url = f"{base_url}{path}"
    try:
        with urlopen(url, timeout=timeout_seconds) as resp:
            status_code = getattr(resp, "status", None) or resp.getcode()
        if int(status_code) == 200:
            return True, "ok"
        return False, f"http_{status_code}"
    except URLError as exc:
        return False, f"url_error:{exc.reason}"
    except Exception as exc:  # noqa: BLE001
        return False, f"error:{exc}"


def run_ensure_dashboard(root: Path, ensure_script: Path, timeout_seconds: int) -> tuple[bool, str]:
    cmd = ["pwsh", "-NoProfile", "-File", str(ensure_script)]
    proc = subprocess.run(
        cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=max(timeout_seconds * 4, 20),
        check=False,
    )
    ok = proc.returncode == 0
    details = proc.stdout.strip() if proc.stdout.strip() else proc.stderr.strip()
    if not details:
        details = "no_output"
    return ok, f"exit_{proc.returncode}:{details}"


def run_cycle(config: dict[str, Any], root: Path, once: bool = False) -> int:
    interval_seconds = int(config.get("interval_seconds", 20))
    timeout_seconds = int(config.get("timeout_seconds", 5))
    checks = config.get("checks", [])
    if not isinstance(checks, list) or not checks:
        raise ValueError("Config checks[] must be a non-empty list.")

    port_file = resolve_in_root(root, str(config["port_file"]))
    ensure_script = resolve_in_root(root, str(config["ensure_dashboard_script"]))
    log_file = resolve_in_root(root, str(config["log_file"]))

    if not ensure_script.exists():
        raise FileNotFoundError(f"Missing recovery script: {ensure_script}")

    while True:
        had_failures = False
        recovery_needed = False
        base_url = ""
        try:
            port = read_port(port_file)
            base_url = f"http://127.0.0.1:{port}"
        except Exception as exc:  # noqa: BLE001
            had_failures = True
            recovery_needed = True
            append_log(log_file, "dashboard_api", f"fail:port_error:{exc}", "pending")

        for item in checks:
            service = str(item.get("service", "unknown"))
            path = str(item.get("path", ""))
            if not base_url or not path.startswith("/"):
                had_failures = True
                recovery_needed = True
                append_log(log_file, service, "fail:invalid_check_config", "pending")
                continue

            ok, status = check_endpoint(base_url, path, timeout_seconds)
            append_log(log_file, service, status if ok else f"fail:{status}", "none")
            if not ok:
                had_failures = True
                recovery_needed = True

        cycle_failed = had_failures
        if recovery_needed:
            ok, details = run_ensure_dashboard(root, ensure_script, timeout_seconds)
            append_log(
                log_file,
                "recovery_engine",
                "recovered" if ok else f"recovery_failed:{details}",
                "ensure_dashboard",
            )
            if ok:
                cycle_failed = False
                try:
                    port = read_port(port_file)
                    base_url = f"http://127.0.0.1:{port}"
                    for item in checks:
                        service = str(item.get("service", "unknown"))
                        path = str(item.get("path", ""))
                        if not path.startswith("/"):
                            append_log(log_file, service, "fail:invalid_check_config", "post_recovery")
                            cycle_failed = True
                            continue
                        post_ok, post_status = check_endpoint(base_url, path, timeout_seconds)
                        append_log(
                            log_file,
                            service,
                            post_status if post_ok else f"fail:{post_status}",
                            "post_recovery",
                        )
                        if not post_ok:
                            cycle_failed = True
                except Exception as exc:  # noqa: BLE001
                    append_log(log_file, "recovery_engine", f"fail:post_recovery_check:{exc}", "post_recovery")
                    cycle_failed = True

        if once:
            return 1 if cycle_failed else 0
        time.sleep(interval_seconds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="VO3LK3R auto recovery engine")
    parser.add_argument("--once", action="store_true", help="Run one cycle and exit.")
    parser.add_argument("--config", default="", help="Optional config path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    script_path = Path(__file__).resolve()
    workspace_root = script_path.parents[2]

    config_path = Path(args.config).resolve() if args.config else script_path.with_name("recovery_config.json")
    config = load_json(config_path)

    configured_root = Path(str(config.get("workspace_root", workspace_root))).resolve()
    if configured_root != workspace_root:
        raise ValueError(
            f"Config workspace_root mismatch: configured={configured_root} detected={workspace_root}"
        )

    return run_cycle(config=config, root=workspace_root, once=bool(args.once))


if __name__ == "__main__":
    raise SystemExit(main())
