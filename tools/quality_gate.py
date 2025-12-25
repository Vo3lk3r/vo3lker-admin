#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple


@dataclass(frozen=True)
class Finding:
    severity: str  # "A" | "B"
    path: str
    line: int
    rule: str
    text: str


A_RULES: List[Tuple[str, re.Pattern]] = [
    # Silent fails / broad except
    ("A001_bare_except", re.compile(r"^\\s*except\\s*:\\s*$")),
    ("A002_swallow_exception", re.compile(r"^\\s*except\\s+Exception\\s+as\\s+\\w+\\s*:\\s*$")),
    # NOTE: A002 alone isn't blocker; we treat it as B unless combined with "pass" / empty handler
]
# Handler patterns that indicate swallowed errors
A_HANDLER_BAD = re.compile(r"^\\s*(pass|return\\s+None|return\\s+\\{\\}|return\\s+\"\"|return\\s+''|return)\\s*(#.*)?$")

B_RULES: List[Tuple[str, re.Pattern]] = [
    ("B001_todo_fixme", re.compile(r"\\b(TODO|FIXME)\\b")),
    ("B002_print_debug", re.compile(r"^\\s*print\\(")),
    ("B003_typing_ignore", re.compile(r"#\\s*type:\\s*ignore")),
]

PATH_EXT = {".py"}


def iter_files(root: Path) -> Iterable[Path]:
    for p in root.rglob("*"):
        if p.is_file() and p.suffix in PATH_EXT:
            # ignore venv/node_modules/output-like directories
            parts = {x.lower() for x in p.parts}
            if any(x in parts for x in [".venv", "venv", "node_modules", "output", "out", "exports", "__pycache__"]):
                continue
            yield p


def scan_file(path: Path) -> List[Finding]:
    findings: List[Finding] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as e:
        findings.append(Finding("A", str(path), 0, "A900_read_error", f"Cannot read file: {e}"))
        return findings

    # Pass 1: rule hits
    for i, line in enumerate(lines, start=1):
        for rule, rx in A_RULES:
            if rx.search(line):
                findings.append(Finding("A", str(path), i, rule, line.strip()))
        for rule, rx in B_RULES:
            if rx.search(line):
                findings.append(Finding("B", str(path), i, rule, line.strip()))

    # Pass 2: detect swallowed exceptions: bare except + handler body is empty/pass/return None/etc.
    # Heuristic: after "except:" or "except Exception as e:", look at next non-empty non-comment line within next 6 lines.
    for i, line in enumerate(lines, start=1):
        if re.match(r"^\\s*except\\s*:\\s*$", line) or re.match(r"^\\s*except\\s+Exception\\s+as\\s+\\w+\\s*:\\s*$", line):
            # Look ahead
            for j in range(i + 1, min(i + 7, len(lines) + 1)):
                nxt = lines[j - 1].strip()
                if not nxt or nxt.startswith("#"):
                    continue
                if A_HANDLER_BAD.match(nxt):
                    findings.append(Finding("A", str(path), j, "A003_swallowed_exception_handler", nxt))
                break

    return findings


def summarize(findings: List[Finding]) -> str:
    out: List[str] = []
    a = [f for f in findings if f.severity == "A"]
    b = [f for f in findings if f.severity == "B"]
    out.append(f"quality_gate: A={len(a)} B={len(b)}")
    for f in a + b:
        out.append(f"[{f.severity}] {f.path}:{f.line} {f.rule} :: {f.text}")
    return "\\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Vo3lk3r Quality Gate (A-only blocker)")
    ap.add_argument("--root", default=".", help="Repo root (default: .)")
    ap.add_argument("--strict", action="store_true", help="Treat B as blocking too (default: A-only)")
    ap.add_argument("--scope", default="src,tests,tools", help="Comma-separated scopes (default: src,tests,tools)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    scopes = [s.strip() for s in args.scope.split(",") if s.strip()]

    findings: List[Finding] = []
    for s in scopes:
        base = root / s
        if base.exists():
            for f in iter_files(base):
                findings.extend(scan_file(f))

    print(summarize(findings))

    has_a = any(f.severity == "A" for f in findings)
    has_b = any(f.severity == "B" for f in findings)

    if args.strict:
        return 2 if (has_a or has_b) else 0
    return 2 if has_a else 0


if __name__ == "__main__":
    sys.exit(main())
