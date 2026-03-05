from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

from flywheel_controller import FlywheelController

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "flywheel.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def run_feedback_loops(cycles: int = 1, sleep_seconds: int = 0) -> list[dict]:
  controller = FlywheelController(WORKSPACE_ROOT, BASE_DIR)
  outputs: list[dict] = []
  for idx in range(cycles):
    _log(f"cycle_start number={idx + 1}")
    result = controller.run_cycle()
    outputs.append(result)
    _log(
      "cycle_end "
      f"number={idx + 1} "
      f"pattern={result['insights']['pattern']} "
      f"actions={','.join(result['automations']['actions'])}"
    )
    if idx < cycles - 1 and sleep_seconds > 0:
      time.sleep(sleep_seconds)
  return outputs


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Data Flywheel Engine")
  parser.add_argument("--cycles", type=int, default=1, help="Number of feedback loop cycles")
  parser.add_argument("--sleep", type=int, default=0, help="Sleep seconds between cycles")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  cycles = max(1, args.cycles)
  outputs = run_feedback_loops(cycles=cycles, sleep_seconds=max(0, args.sleep))
  if args.json:
    print(json.dumps(outputs, indent=2))
    return
  latest = outputs[-1]
  print("status: ok")
  print(f"cycles: {len(outputs)}")
  print(f"pattern: {latest['insights']['pattern']}")
  print(f"actions: {', '.join(latest['automations']['actions'])}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
