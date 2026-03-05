from __future__ import annotations

import ctypes
import datetime as dt
import os
import platform
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MemorySnapshot:
  total_bytes: int
  available_bytes: int
  used_bytes: int
  used_percent: float


class _MemoryStatusEx(ctypes.Structure):
  _fields_ = [
    ("dwLength", ctypes.c_ulong),
    ("dwMemoryLoad", ctypes.c_ulong),
    ("ullTotalPhys", ctypes.c_ulonglong),
    ("ullAvailPhys", ctypes.c_ulonglong),
    ("ullTotalPageFile", ctypes.c_ulonglong),
    ("ullAvailPageFile", ctypes.c_ulonglong),
    ("ullTotalVirtual", ctypes.c_ulonglong),
    ("ullAvailVirtual", ctypes.c_ulonglong),
    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
  ]


def _memory_snapshot() -> MemorySnapshot:
  status = _MemoryStatusEx()
  status.dwLength = ctypes.sizeof(_MemoryStatusEx)
  ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
  if not ok:
    return MemorySnapshot(0, 0, 0, 0.0)
  used = int(status.ullTotalPhys - status.ullAvailPhys)
  pct = round((used / status.ullTotalPhys) * 100, 2) if status.ullTotalPhys else 0.0
  return MemorySnapshot(
    total_bytes=int(status.ullTotalPhys),
    available_bytes=int(status.ullAvailPhys),
    used_bytes=used,
    used_percent=pct,
  )


def _task_queue_size(root: Path) -> int:
  total = 0
  for candidate in ("00_INBOX", "_INBOX", "01_CORE/vo3lkr_runner_pack_BC_telemetry_trust_v1/tasks/inbox"):
    p = root / candidate
    if p.exists() and p.is_dir():
      total += len([x for x in p.glob("*.yaml")])
  return total


def _count_lines(path: Path) -> int:
  if not path.exists():
    return 0
  try:
    with path.open("r", encoding="utf-8", errors="ignore") as handle:
      return sum(1 for _ in handle)
  except OSError:
    return 0


def collect_metrics(workspace_root: Path, dashboard_log: Path) -> dict:
  now = dt.datetime.now(dt.UTC).isoformat()
  mem = _memory_snapshot()
  disk = shutil.disk_usage(workspace_root.drive if workspace_root.drive else workspace_root)
  queue_size = _task_queue_size(workspace_root)
  log_lines = _count_lines(dashboard_log)

  return {
    "timestamp": now,
    "system": {
      "platform": platform.platform(),
      "python_version": platform.python_version(),
      "cpu_count": os.cpu_count() or 0,
      "memory": {
        "total_bytes": mem.total_bytes,
        "available_bytes": mem.available_bytes,
        "used_bytes": mem.used_bytes,
        "used_percent": mem.used_percent,
      },
      "disk": {
        "total_bytes": disk.total,
        "used_bytes": disk.used,
        "free_bytes": disk.free,
        "used_percent": round((disk.used / disk.total) * 100, 2) if disk.total else 0.0,
      },
      "cwd": str(workspace_root),
      "queue_size": queue_size,
    },
    "usage": {
      "tool_calls_total": log_lines,
      "llm_calls_total": max(log_lines // 3, 0),
      "dashboard_events_total": log_lines,
    },
  }
