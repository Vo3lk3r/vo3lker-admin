from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from tools._cfg import load_json
from tools._cfg import repo_root as repo_root_from_paths

PACK_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PACK_ROOT / "logs"
AGENT_LOG_DIR = LOG_DIR / "agents"
STATE_DIR = PACK_ROOT / "state"
STATE_PATH = STATE_DIR / "supervisor_state.json"


def ensure_dirs():
    AGENT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)


def autopilot_off(repo_root: Path) -> bool:
    return (repo_root / "AUTOPILOT_OFF").exists()


def approve_gate_c(repo_root: Path) -> bool:
    return (repo_root / "APPROVE_GATE_C").exists()


def risk_level(risk: str) -> int:
    try:
        return int(str(risk).upper().replace("R", "").strip())
    except Exception:
        return 99


@dataclass
class ProcInfo:
    agent_id: str
    name: str
    risk: str
    cmd: list[str]
    popen: subprocess.Popen | None = None
    restarts: int = 0
    status: str = "stopped"
    last_rc: int | None = None
    log_path: str | None = None


def write_state(procs: dict[str, ProcInfo]):
    data = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "agents": {k: {**asdict(v), "popen": None} for k, v in procs.items()},
    }
    STATE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def open_log(path: Path):
    return open(path, "a", encoding="utf-8")


def start_agent(repo_root: Path, info: ProcInfo):
    log_path = AGENT_LOG_DIR / f"agent_{info.agent_id}.log"
    lf = open_log(log_path)
    p = subprocess.Popen(info.cmd, cwd=str(repo_root), stdout=lf, stderr=subprocess.STDOUT, text=True)
    lf.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] START {info.agent_id} {info.name} {info.risk} :: {info.cmd}\n")
    lf.flush()
    info.popen = p
    info.status = "running"
    info.log_path = str(log_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["standard"], default="standard")
    ap.add_argument("--restart-limit", type=int, default=5)
    ap.add_argument("--poll-seconds", type=int, default=5)
    args = ap.parse_args()

    paths = load_json("paths.json")
    repo_root = repo_root_from_paths(paths)
    if not repo_root.exists():
        print("[ERROR] repo_root does not exist:", repo_root)
        return 1
    ensure_dirs()
    if autopilot_off(repo_root):
        print("[SAFE STOP] AUTOPILOT_OFF found.")
        return 2

    agents_data = load_json("agents.json")
    agents = agents_data.get("agents", [])
    procs = {}
    gatec_ok = approve_gate_c(repo_root)

    for a in agents:
        info = ProcInfo(agent_id=a["id"], name=a["name"], risk=a.get("risk", "R2"), cmd=a["command"])
        if risk_level(info.risk) >= 3 and not gatec_ok:
            info.status = "blocked"
            procs[info.agent_id] = info
            continue
        procs[info.agent_id] = info
        start_agent(repo_root, info)

    write_state(procs)
    print("Supervisor läuft. Not-Aus: AUTOPILOT_OFF. Gate-C: APPROVE_GATE_C.")
    try:
        while True:
            if autopilot_off(repo_root):
                for info in procs.values():
                    if info.popen and info.popen.poll() is None:
                        info.popen.terminate()
                        info.status = "stopped"
                write_state(procs)
                print("[SAFE STOP] Triggered.")
                return 0

            for info in procs.values():
                if info.status in ("blocked", "stopped") or info.popen is None:
                    continue
                rc = info.popen.poll()
                if rc is None:
                    continue
                info.last_rc = rc
                info.status = "crashed" if rc != 0 else "stopped"
                write_state(procs)
                if info.restarts >= args.restart_limit:
                    continue
                info.restarts += 1
                log_path = Path(info.log_path) if info.log_path else (AGENT_LOG_DIR / f"agent_{info.agent_id}.log")
                lf = open_log(log_path)
                p = subprocess.Popen(info.cmd, cwd=str(repo_root), stdout=lf, stderr=subprocess.STDOUT, text=True)
                lf.write(
                    f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] RESTART {info.agent_id} ({info.restarts}/{args.restart_limit})\n"
                )
                lf.flush()
                info.popen = p
                info.status = "running"
                write_state(procs)

            time.sleep(args.poll_seconds)
    except KeyboardInterrupt:
        for info in procs.values():
            if info.popen and info.popen.poll() is None:
                info.popen.terminate()
                info.status = "stopped"
        write_state(procs)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
