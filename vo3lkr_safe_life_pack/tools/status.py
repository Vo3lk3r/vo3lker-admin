#!/usr/bin/env python3
"""SAFE status tool (no dependencies).
Shows last-hours activity from SAFE/reports and highlights risks.

Usage:
  python SAFE/tools/status.py --last-hours 2
  python SAFE/tools/status.py --summary
"""

from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # SAFE/
REPORTS = ROOT / "reports"
ISO_RE = re.compile(r"(\d{4}-\d{2}-\d{2}[T _]\d{2}:\d{2}:\d{2})", re.I)


def parse_dt(s: str):
    s = s.replace("_", " ").replace("T", " ")
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def iter_reports():
    if not REPORTS.exists():
        return []
    files = [p for p in REPORTS.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".txt", ".json"}]
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def extract_lines(text: str):
    out = []
    for ln in text.splitlines():
        low = ln.lower()
        if any(
            k in low
            for k in ["risiko", "risk", "gate", "added:", "changed:", "fixed:", "next:", "error", "failed", "warn"]
        ):
            out.append(ln.strip())
    return out[:120]


def cmd_last(hours: int):
    cutoff = datetime.now() - timedelta(hours=hours)
    count = 0
    for p in iter_reports():
        txt = p.read_text(encoding="utf-8", errors="ignore")
        m = ISO_RE.search(txt)
        dt = parse_dt(m.group(1)) if m else datetime.fromtimestamp(p.stat().st_mtime)
        if dt >= cutoff:
            count += 1
            print(f"\n--- {p.relative_to(ROOT)} | {dt} ---")
            for ln in extract_lines(txt)[:60]:
                print(ln)
    if count == 0:
        print("(keine Reports im Zeitraum)")


def cmd_summary():
    latest = next(iter(iter_reports()), None)
    print("== SAFE SUMMARY ==")
    if not latest:
        print("(keine Reports gefunden in SAFE/reports)")
        return
    txt = latest.read_text(encoding="utf-8", errors="ignore")
    print(f"Latest: {latest.relative_to(ROOT)}")
    for ln in extract_lines(txt)[:60]:
        print(ln)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--last-hours", type=int, default=None)
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    if args.summary:
        cmd_summary()
        return
    if args.last_hours is not None:
        cmd_last(args.last_hours)
        return
    ap.print_help()


if __name__ == "__main__":
    main()
