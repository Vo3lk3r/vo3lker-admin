from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_date() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_summary_path(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.exists():
            return p
        raise FileNotFoundError(f"summary not found: {p}")

    # common locations (repo-root relative)
    candidates = [
        Path("evaluation_summary.json"),
        Path("output/evaluation_summary.json"),
        Path("out/evaluation_summary.json"),
        Path("eval/results/evaluation_summary.json"),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("evaluation_summary.json not found (pass --summary PATH)")


def coerce_int(x: Any, default: int = 0) -> int:
    try:
        return int(x)
    except Exception:
        return default


def compute_fail_count(summary: dict[str, Any]) -> int:
    fail = 0
    metrics = summary.get("metrics")
    if isinstance(metrics, dict):
        for v in metrics.values():
            if isinstance(v, dict):
                fail += coerce_int(v.get("fail"), 0)
    return fail


def load_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8") or "{}")

    # Preferred format: {"runs": [...]}
    if isinstance(raw, dict) and isinstance(raw.get("runs"), list):
        return [x for x in raw["runs"] if isinstance(x, dict)]

    # Backwards compat: raw is a list
    if isinstance(raw, list):
        return [x for x in raw if isinstance(x, dict)]

    # Backwards compat: {"history": [...]}
    if isinstance(raw, dict) and isinstance(raw.get("history"), list):
        return [x for x in raw["history"] if isinstance(x, dict)]

    return []


def roll_window(entries: list[dict[str, Any]], max_days: int) -> list[dict[str, Any]]:
    # keep last N by date (string yyyy-mm-dd sortable)
    entries = [e for e in entries if isinstance(e.get("date"), str)]
    entries_sorted = sorted(entries, key=lambda e: e.get("date", ""))
    if max_days <= 0:
        return entries_sorted
    return entries_sorted[-max_days:]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Append evaluation/perf summary into performance_history.json (local artifact)."
    )
    ap.add_argument("--summary", default=None, help="Path to evaluation_summary.json")
    ap.add_argument("--history", default="output/performance_history.json", help="Output history JSON path")
    ap.add_argument("--max-days", type=int, default=30, help="Rolling window size by days (default 30)")
    args = ap.parse_args()

    summary_path = find_summary_path(args.summary)
    summary = load_json(summary_path)

    ts = summary.get("timestamp") or summary.get("generated_at") or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    metrics = summary.get("metrics")
    if not isinstance(metrics, dict):
        metrics = {}

    entry: dict[str, Any] = {
        "timestamp": ts,
        "date": summary.get("date") or utc_date(),
        "semantic_mode": summary.get("semantic_mode", "unknown"),
        "dataset_type": summary.get("dataset_type", "unknown"),
        "overall_pass_rate": summary.get("overall_pass_rate", summary.get("pass_rate", 0.0)),
        "fail_count": compute_fail_count(summary),
        "dataset_count": coerce_int(summary.get("dataset_count"), 0),
        "eval_total_seconds": summary.get("eval_total_seconds"),
        "evaluator_durations": summary.get("evaluator_durations") or {},
        "metrics": metrics,
        # optional alias:
        "data_integrity": metrics.get("data_integrity", {})
        if isinstance(metrics.get("data_integrity", {}), dict)
        else {},
        "alert": False,
    }

    hist_path = Path(args.history)
    entries = load_history(hist_path)

    # idempotent per-date: replace existing entry for same date+mode+dataset_type
    key = (entry["date"], entry["semantic_mode"], entry["dataset_type"])
    kept = []
    for e in entries:
        k2 = (e.get("date"), e.get("semantic_mode"), e.get("dataset_type"))
        if k2 != key:
            kept.append(e)
    kept.append(entry)

    kept = roll_window(kept, args.max_days)
    write_json(hist_path, {"runs": kept})
    print(f"Appended metrics to history: {hist_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
