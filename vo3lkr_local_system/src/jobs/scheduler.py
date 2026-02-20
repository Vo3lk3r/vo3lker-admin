"""Simple scheduler skeleton reading config/jobs.yml."""

from __future__ import annotations

import json
import time
from pathlib import Path

import yaml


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
            print(f"[cycle={cycle}] job={job} status=queued")
        if max_cycles > 0 and cycle >= max_cycles:
            print("Scheduler beendet (geplante Zyklen erreicht).")
            return 0
        time.sleep(max(1, args.sleep_seconds))


if __name__ == "__main__":
    raise SystemExit(main())
