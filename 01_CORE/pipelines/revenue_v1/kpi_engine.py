from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
PIPELINE_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "pipeline.log"
PIPELINE_RUNS_DIR = ROOT / "04_OUTPUT" / "pipeline_runs"
KPI_STATE_FILE = ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "kpi_state.json"
KPI_LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "pipeline_kpi.log"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _log(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(KPI_LOG_FILE, {"time": _iso(_now()), "event": event, "payload": payload})


def _parse_time(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_pipeline_rows() -> list[dict[str, Any]]:
    if not PIPELINE_LOG.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in PIPELINE_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _collect_runs(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = {}
    for row in rows:
        event = str(row.get("event", "")).strip()
        payload = row.get("payload", {})
        if not isinstance(payload, dict):
            payload = {}
        run_id = str(payload.get("run_id", "")).strip()
        when = _parse_time(row.get("time"))
        if not run_id or when is None:
            continue

        item = runs.setdefault(
            run_id,
            {
                "run_id": run_id,
                "start": when,
                "end": when,
                "success": False,
                "failed": False,
            },
        )
        if when < item["start"]:
            item["start"] = when
        if when > item["end"]:
            item["end"] = when

        if event == "pipeline_completed" and bool(payload.get("ok", False)):
            item["success"] = True
        if event == "pipeline_step" and not bool(payload.get("ok", True)):
            item["failed"] = True
        if event in {"pipeline_failed", "pipeline_quality"}:
            if event == "pipeline_quality" and isinstance(payload.get("checks"), dict):
                if not bool(payload["checks"].get("all_ok", True)):
                    item["failed"] = True
            elif event == "pipeline_failed":
                item["failed"] = True

    return runs


def _count_errors_last_24h(rows: list[dict[str, Any]], since: datetime) -> int:
    count = 0
    for row in rows:
        when = _parse_time(row.get("time"))
        if when is None or when < since:
            continue
        event = str(row.get("event", "")).strip()
        payload = row.get("payload", {})
        if not isinstance(payload, dict):
            payload = {}

        if event == "pipeline_blocked":
            count += 1
            continue
        if event == "pipeline_step" and not bool(payload.get("ok", True)):
            count += 1
            continue
        if event == "pipeline_failed":
            count += 1
            continue
        if event == "pipeline_quality":
            checks = payload.get("checks", {})
            if isinstance(checks, dict) and not bool(checks.get("all_ok", True)):
                count += 1
    return count


def _outputs_created_last_24h(now: datetime) -> int:
    if not PIPELINE_RUNS_DIR.exists():
        return 0
    since = now - timedelta(hours=24)
    total = 0
    for run_dir in PIPELINE_RUNS_DIR.iterdir():
        if not run_dir.is_dir() or not run_dir.name.startswith("RUN-"):
            continue

        manifest = run_dir / "manifest.json"
        manifest_data = _read_json(manifest, {}) if manifest.exists() else {}
        run_in_window = False

        if isinstance(manifest_data, dict):
            created_at = _parse_time(manifest_data.get("created_at"))
            if created_at is not None and created_at >= since:
                run_in_window = True

        if not run_in_window:
            mtime = datetime.fromtimestamp(run_dir.stat().st_mtime, tz=timezone.utc)
            if mtime >= since:
                run_in_window = True

        if not run_in_window:
            continue

        if isinstance(manifest_data, dict) and isinstance(manifest_data.get("files"), list):
            total += len([x for x in manifest_data["files"] if isinstance(x, str) and x.strip()])
        else:
            total += len([p for p in run_dir.glob("*") if p.is_file()])
    return total


def generate_pipeline_kpi_state() -> dict[str, Any]:
    now = _now()
    w24 = now - timedelta(hours=24)
    w7d = now - timedelta(days=7)

    rows = _parse_pipeline_rows()
    runs = _collect_runs(rows)

    runs_24 = [r for r in runs.values() if r["start"] >= w24]
    runs_7d = [r for r in runs.values() if r["start"] >= w7d]

    successes_7d = sum(1 for r in runs_7d if r["success"])
    success_rate = round((successes_7d / len(runs_7d)) * 100.0, 2) if runs_7d else 0.0

    durations = []
    for r in runs_7d:
        duration = (r["end"] - r["start"]).total_seconds()
        if duration >= 0:
            durations.append(duration)
    avg_duration = round(sum(durations) / len(durations), 3) if durations else 0.0

    last_run = max((r["start"] for r in runs.values()), default=None)

    payload = {
        "generated_at": _iso(now),
        "runs_last_24h": len(runs_24),
        "runs_last_7d": len(runs_7d),
        "success_rate": success_rate,
        "avg_duration_seconds": avg_duration,
        "errors_last_24h": _count_errors_last_24h(rows, w24),
        "last_run_time": _iso(last_run) if last_run is not None else "",
        "outputs_created_last_24h": _outputs_created_last_24h(now),
    }

    _write_json(KPI_STATE_FILE, payload)
    _log(
        "pipeline_kpi_generated",
        {
            "runs_last_24h": payload["runs_last_24h"],
            "runs_last_7d": payload["runs_last_7d"],
            "errors_last_24h": payload["errors_last_24h"],
        },
    )
    return payload


def main() -> int:
    try:
        payload = generate_pipeline_kpi_state()
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _log("pipeline_kpi_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
