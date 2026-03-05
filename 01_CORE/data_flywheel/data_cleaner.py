from __future__ import annotations


def clean_and_filter_data(raw: dict) -> dict:
  cleaned = {
    "timestamp": raw.get("timestamp"),
    "cpu_count": max(0, int(raw.get("cpu_count", 0))),
    "queue_items": max(0, int(raw.get("queue_items", 0))),
    "log_files": max(0, int(raw.get("log_files", 0))),
    "python_modules": max(0, int(raw.get("python_modules", 0))),
    "core_dirs": max(0, int(raw.get("core_dirs", 0))),
  }
  cleaned["signal_quality"] = "high" if cleaned["python_modules"] > 0 else "low"
  return cleaned
