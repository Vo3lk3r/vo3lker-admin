from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ParsedCommand:
  namespace: str
  action: str
  parameter: str = ""
  extras: list[str] = field(default_factory=list)

  @property
  def route_key(self) -> str:
    return f"{self.namespace} {self.action}"


class CommandParser:
  def parse(self, argv: list[str]) -> ParsedCommand:
    tokens = [str(x).strip() for x in argv if str(x).strip()]
    if not tokens:
      raise ValueError("No command provided.")

    if tokens[0].lower() == "vo3lkr":
      tokens = tokens[1:]
    if len(tokens) < 2:
      raise ValueError("Command format: vo3lkr <command> <target> <parameter>")

    namespace = tokens[0].lower()
    action = tokens[1].lower()
    parameter = tokens[2] if len(tokens) >= 3 else ""
    extras = tokens[3:] if len(tokens) > 3 else []

    return ParsedCommand(
      namespace=namespace,
      action=action,
      parameter=parameter,
      extras=extras,
    )
