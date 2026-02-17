#!/usr/bin/env python3
"""Checks if AUTOPILOT_OFF exists in repo root (one level above SAFE/)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
flag = ROOT / "AUTOPILOT_OFF"
if flag.exists():
    print("AUTOPILOT_OFF is ON -> STOP")
else:
    print("AUTOPILOT_OFF is OFF -> OK")
