#!/usr/bin/env python3
"""Run Schemathesis against the local control API in CI."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def wait_for_health(url: str, timeout_seconds: int) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if 200 <= response.status < 300:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.5)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Schemathesis against local control API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--max-examples", type=int, default=20)
    parser.add_argument("--output-dir", default="security_reports")
    parser.add_argument("--startup-timeout", type=int, default=30)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    report_dir = root / args.output_dir
    report_dir.mkdir(parents=True, exist_ok=True)

    base_url = f"http://{args.host}:{args.port}"
    health_url = f"{base_url}/health"
    schema_url = f"{base_url}/openapi.json"

    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.ui.api:app",
            "--host",
            args.host,
            "--port",
            str(args.port),
            "--log-level",
            "warning",
        ],
        cwd=root,
    )

    try:
        if not wait_for_health(health_url, timeout_seconds=args.startup_timeout):
            print(f"ERROR: control API did not become healthy at {health_url}")
            return 1

        schemathesis_bin = shutil.which("schemathesis") or shutil.which("schemathesis.exe")
        if schemathesis_bin:
            command = [schemathesis_bin, "run"]
        else:
            command = [sys.executable, "-m", "schemathesis.cli", "run"]

        command.extend(
            [
                schema_url,
                "--checks",
                "all",
                "--max-examples",
                str(args.max_examples),
                "--report",
                "junit,har",
                "--report-dir",
                str(report_dir),
                "--report-junit-path",
                str(report_dir / "schemathesis.junit.xml"),
                "--report-har-path",
                str(report_dir / "schemathesis.har.json"),
                "--request-timeout",
                "10",
            ]
        )
        env = dict(os.environ)
        env.setdefault("PYTHONIOENCODING", "utf-8")
        env.setdefault("PYTHONUTF8", "1")
        result = subprocess.run(command, cwd=root, env=env, check=False)
        return int(result.returncode)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
