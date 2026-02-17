from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
STATE = PACK_ROOT / "state" / "supervisor_state.json"


def clear():
    print("\033[2J\033[H", end="")


def render(st: dict):
    agents = st.get("agents", {})
    rows = []
    for _id, a in agents.items():
        rows.append((_id, a.get("status", "?"), a.get("risk", "?"), a.get("restarts", 0), a.get("name", "")))
    rows.sort(key=lambda r: (r[1] != "running", r[0]))
    print("== VO3LK3R DASHBOARD ==")
    print("Updated:", st.get("updated_at"))
    print("ID | Status   | Risk | Restarts | Name")
    print("---|----------|------|----------|------------------------------")
    for r in rows:
        print(f"{r[0]:>2} | {r[1]:<8} | {r[2]:>4} | {str(r[3]):>8} | {r[4]}")
    print("\nNot-Aus: AUTOPILOT_OFF im Repo-Root")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--interval", type=int, default=3)
    args = ap.parse_args()
    if not args.watch:
        if not STATE.exists():
            print("(no state yet) -> run_supervisor_firewall.bat")
            return 1
        render(json.loads(STATE.read_text(encoding="utf-8", errors="ignore")))
        return 0
    while True:
        clear()
        if STATE.exists():
            render(json.loads(STATE.read_text(encoding="utf-8", errors="ignore")))
        else:
            print("(no state yet) -> run_supervisor_firewall.bat")
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
