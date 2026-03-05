from __future__ import annotations

import argparse
from pathlib import Path
import sys


def main() -> None:
  parser = argparse.ArgumentParser(description="Run VO3LK3R telemetry server")
  parser.add_argument("--host", default="127.0.0.1")
  parser.add_argument("--port", type=int, default=8787)
  args = parser.parse_args()

  monitoring_root = Path(__file__).resolve().parent
  repo_root = monitoring_root.parent.parent
  core_root = repo_root / "01_CORE"
  sys.path.insert(0, str(repo_root))
  sys.path.insert(0, str(core_root))
  sys.path.insert(0, str(monitoring_root))

  import telemetry_server

  telemetry_server.run(host=args.host, port=args.port)


if __name__ == "__main__":
  main()
