from __future__ import annotations

import argparse
import atexit
import os
from pathlib import Path
import sys
from datetime import datetime, timezone

import uvicorn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log(message: str) -> None:
    logs_dir = Path(__file__).resolve().parents[1] / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    with (logs_dir / "control_center_runtime.log").open("a", encoding="utf-8") as handle:
        handle.write(f"{_now()} {message}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run VO3LK3R control center")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()

    app_dir = Path(__file__).resolve().parent
    monitoring_root = app_dir.parent
    repo_root = monitoring_root.parent.parent
    core_root = repo_root / "01_CORE"

    sys.path.insert(0, str(app_dir))
    sys.path.insert(0, str(monitoring_root))
    sys.path.insert(0, str(core_root))
    sys.path.insert(0, str(repo_root))

    atexit.register(_log, f"atexit pid={os.getpid()}")
    _log(f"startup pid={os.getpid()} host={args.host} port={args.port}")

    from vo3lkr_control_center import app

    try:
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
        _log("uvicorn_run_returned")
    except BaseException as exc:
        _log(f"uvicorn_run_exception type={type(exc).__name__} message={exc}")
        raise


if __name__ == "__main__":
    main()
