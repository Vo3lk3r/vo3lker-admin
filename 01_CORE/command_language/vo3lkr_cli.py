from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from command_parser import CommandParser
from command_registry import CommandRegistry
from command_router import CommandRouter


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class Vo3lkrCli:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_file = self.root / "01_CORE" / "command_language" / "logs" / "command.log"
    self.parser = CommandParser()
    self.registry = CommandRegistry()
    self.router = CommandRouter(self.root, self.registry)

  def run(self, argv: list[str]) -> int:
    if self._is_help(argv):
      payload = self._help_payload()
      self._emit(payload)
      self._log("help", True, payload)
      return 0
    try:
      parsed = self.parser.parse(argv)
      result = self.router.route(parsed)
      ok = bool(result.get("ok", False))
      self._emit(result)
      self._log(parsed.route_key, ok, {"parameter": parsed.parameter, "result": result})
      return 0 if ok else 1
    except Exception as exc:
      payload = {
        "ok": False,
        "error": "command_failed",
        "message": str(exc),
        "usage": "vo3lkr <command> <target> <parameter>",
        "available_commands": self.registry.list_commands(),
      }
      self._emit(payload)
      self._log("error", False, payload)
      return 1

  def _help_payload(self) -> dict[str, Any]:
    return {
      "ok": True,
      "usage": "vo3lkr <command> <target> <parameter>",
      "examples": [
        "vo3lkr system status",
        "vo3lkr system map",
        "vo3lkr agent start agent-alpha",
        "vo3lkr tool run tools/healthcheck/run_healthcheck.ps1",
        "vo3lkr memory store project=vo3lkr",
      ],
      "commands": self.registry.list_commands(),
    }

  def _is_help(self, argv: list[str]) -> bool:
    tokens = [str(x).strip().lower() for x in argv if str(x).strip()]
    if not tokens:
      return True
    if tokens[0] == "vo3lkr":
      tokens = tokens[1:]
    return not tokens or tokens[0] in {"help", "-h", "--help"}

  def _emit(self, payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=True))

  def _log(self, command: str, ok: bool, payload: dict[str, Any]) -> None:
    self.log_file.parent.mkdir(parents=True, exist_ok=True)
    line = {
      "time": _utc_now_iso(),
      "command": command,
      "ok": ok,
      "payload": payload,
    }
    with self.log_file.open("a", encoding="utf-8") as handle:
      handle.write(json.dumps(line, ensure_ascii=True) + "\n")


def main(argv: list[str]) -> int:
  root = Path(__file__).resolve().parents[2]
  return Vo3lkrCli(root).run(argv)


if __name__ == "__main__":
  raise SystemExit(main(sys.argv[1:]))
