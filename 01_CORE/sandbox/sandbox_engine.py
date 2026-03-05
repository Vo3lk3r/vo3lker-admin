from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from command_filter import filter_dangerous_commands
from execution_sandbox import isolate_code_execution
from filesystem_guard import control_filesystem_access
from network_guard import restrict_network_access
from permission_engine import manage_permissions
from rollback_engine import create_state_snapshot, restore_system_state
from secret_vault import SecretVault

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "sandbox.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def run_sandbox_engine() -> dict:
  _log("sandbox run started")
  role = "executor"
  command = "python -m pytest"
  target = WORKSPACE_ROOT / "01_CORE" / "orchestrator" / "master_orchestrator.py"
  url = "https://example.com/resource"

  sandbox_eval = isolate_code_execution(WORKSPACE_ROOT, role, command, target, url)
  fs_eval = control_filesystem_access(WORKSPACE_ROOT, target, mode="read")
  cmd_eval = filter_dangerous_commands(command)
  net_eval = restrict_network_access(url)
  perm_eval = manage_permissions(role, "execute")

  vault = SecretVault(BASE_DIR / "data" / "secret_vault.json")
  stored = vault.protect_secret("sandbox_token", "token_demo_value")
  revealed = vault.reveal_secret("sandbox_token")

  snapshot_payload = {
    "sandbox_eval": sandbox_eval,
    "filesystem": fs_eval,
    "command": cmd_eval,
    "network": net_eval,
    "permission": perm_eval,
    "secret_stored": stored,
  }
  snapshot_path = create_state_snapshot(BASE_DIR / "data" / "sandbox_snapshot.json", snapshot_payload)
  restored = restore_system_state(snapshot_path)

  result = {
    "sandbox": sandbox_eval,
    "filesystem": fs_eval,
    "command": cmd_eval,
    "network": net_eval,
    "permission": perm_eval,
    "secret_store": stored,
    "secret_reveal_check": revealed == "token_demo_value",
    "rollback": restored,
  }

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "sandbox_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(result, indent=2), encoding="utf-8")

  _log(
    "sandbox run completed "
    f"allowed={sandbox_eval['allowed']} "
    f"secret_ok={result['secret_reveal_check']} "
    f"restored={restored['restored']}"
  )
  return {**result, "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Sandbox Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_sandbox_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"sandbox_allowed: {result['sandbox']['allowed']}")
  print(f"secret_reveal_check: {result['secret_reveal_check']}")
  print(f"rollback_restored: {result['rollback']['restored']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
