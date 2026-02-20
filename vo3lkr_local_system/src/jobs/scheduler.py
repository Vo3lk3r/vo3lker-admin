"""Simple scheduler skeleton reading config/jobs.yml."""

from __future__ import annotations

import json
import time
from pathlib import Path

import yaml

from vo3lkr_local_system.src.jobs.content_factory import run_job_once as run_content_factory_once
from vo3lkr_local_system.src.jobs.inbox_triage import run_job_once as run_inbox_triage_once
from vo3lkr_local_system.src.jobs.observability import run_job_once as run_observability_once
from vo3lkr_local_system.src.jobs.repo_health import run_job_once as run_repo_health_once


def load_yaml(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def _heartbeat(enabled_names: list[str], cycle: int) -> None:
    metrics_dir = Path("vo3lkr_local_system/logs/metrics")
    metrics_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "ts": int(time.time()),
        "cycle": cycle,
        "enabled_jobs": enabled_names,
    }
    (metrics_dir / "scheduler_heartbeat.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _run_job(job_name: str) -> dict:
    if job_name == "inbox_triage":
        return run_inbox_triage_once()
    if job_name == "content_factory":
        return run_content_factory_once()
    if job_name == "repo_health":
        return run_repo_health_once()
    if job_name == "observability":
        return run_observability_once()
    return {"job": job_name, "status": "skipped", "reason": "noch nicht implementiert"}


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="Run one cycle and exit.")
    ap.add_argument("--cycles", type=int, default=0, help="Run N cycles, 0 = infinite.")
    ap.add_argument("--sleep-seconds", type=int, default=10)
    args = ap.parse_args()

    cfg = Path("vo3lkr_local_system/config/jobs.yml")
    jobs = load_yaml(cfg).get("jobs", [])
    enabled = [j for j in jobs if j.get("enabled") is True]
    enabled_names = [j.get("name") for j in enabled]
    print("Scheduler gestartet. Jobs aktiv:", enabled_names)

    max_cycles = 1 if args.once else args.cycles
    cycle = 0
    while True:
        cycle += 1
        _heartbeat(enabled_names, cycle)
        for job in enabled_names:
            result = _run_job(job)
            print(f"[cycle={cycle}] job={job} result={json.dumps(result, ensure_ascii=False)}")
        if max_cycles > 0 and cycle >= max_cycles:
            print("Scheduler beendet (geplante Zyklen erreicht).")
            return 0
        time.sleep(max(1, args.sleep_seconds))


if __name__ == "__main__":
    raise SystemExit(main())
