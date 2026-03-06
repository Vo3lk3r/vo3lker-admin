from __future__ import annotations

import argparse
import atexit
import os
from pathlib import Path
import subprocess
import sys
import threading
import traceback
from datetime import datetime, timezone

import uvicorn

LOGS_DIR = Path(__file__).resolve().parents[1] / "logs"
SERVER_STDOUT_LOG = LOGS_DIR / "server.log"
SERVER_STDERR_LOG = LOGS_DIR / "server.err.log"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log(message: str) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with (LOGS_DIR / "control_center_runtime.log").open("a", encoding="utf-8") as handle:
        handle.write(f"{_now()} {message}\n")


def _install_excepthooks() -> None:
    def _excepthook(exc_type, exc, tb) -> None:
        summary = "".join(traceback.format_exception(exc_type, exc, tb)).strip()
        _log(f"sys_excepthook type={exc_type.__name__} detail={summary}")
        sys.__excepthook__(exc_type, exc, tb)

    def _thread_excepthook(args: threading.ExceptHookArgs) -> None:
        summary = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)).strip()
        _log(
            "thread_excepthook "
            f"thread={getattr(args.thread, 'name', 'unknown')} "
            f"type={args.exc_type.__name__} detail={summary}"
        )

    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook


def _spawn_detached(host: str, port: int) -> int:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    creationflags = 0
    for flag_name in ("DETACHED_PROCESS", "CREATE_NEW_PROCESS_GROUP", "CREATE_NO_WINDOW"):
        creationflags |= int(getattr(subprocess, flag_name, 0))

    command = [sys.executable, str(Path(__file__).resolve()), "--serve", "--host", host, "--port", str(port)]
    with SERVER_STDOUT_LOG.open("a", encoding="utf-8") as stdout_handle, SERVER_STDERR_LOG.open(
        "a", encoding="utf-8"
    ) as stderr_handle:
        child = subprocess.Popen(
            command,
            cwd=str(Path(__file__).resolve().parent),
            stdout=stdout_handle,
            stderr=stderr_handle,
            stdin=subprocess.DEVNULL,
            close_fds=True,
            creationflags=creationflags,
        )
    _log(f"detached_child_spawned parent_pid={os.getpid()} child_pid={child.pid} host={host} port={port}")
    return int(child.pid)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run VO3LK3R control center")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--detach", action="store_true")
    parser.add_argument("--serve", action="store_true")
    args = parser.parse_args()

    app_dir = Path(__file__).resolve().parent
    monitoring_root = app_dir.parent
    repo_root = monitoring_root.parent.parent
    core_root = repo_root / "01_CORE"

    sys.path.insert(0, str(app_dir))
    sys.path.insert(0, str(monitoring_root))
    sys.path.insert(0, str(core_root))
    sys.path.insert(0, str(repo_root))

    _install_excepthooks()
    atexit.register(_log, f"atexit pid={os.getpid()}")
    _log(f"startup pid={os.getpid()} host={args.host} port={args.port}")

    if args.detach and not args.serve:
        child_pid = _spawn_detached(args.host, args.port)
        print(child_pid)
        return

    from vo3lkr_control_center import app

    try:
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
        _log("uvicorn_run_returned")
    except BaseException as exc:
        _log(f"uvicorn_run_exception type={type(exc).__name__} message={exc}")
        raise


if __name__ == "__main__":
    main()
