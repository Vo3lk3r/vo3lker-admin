from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ParsedCommand:
    verb: str
    subject: str
    args: list[str]


def parse(argv: list[str]) -> ParsedCommand:
    if not argv:
        raise ValueError("No command provided")

    verb = argv[0].lower()
    subject = argv[1].lower() if len(argv) > 1 else ""
    args = argv[2:] if len(argv) > 2 else []
    return ParsedCommand(verb=verb, subject=subject, args=args)
