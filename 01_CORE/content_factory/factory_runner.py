from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "content_factory" / "factory_config.json"
MODULES_FILE = ROOT / "01_CORE" / "content_factory" / "modules_map.json"
KPI_FILE = ROOT / "01_CORE" / "content_factory" / "kpi.json"
KPI_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "content_factory_kpi.log"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _pack_counts(qa: dict[str, Any]) -> dict[str, int]:
    packs = 0
    shorts = 0
    ab = 0
    checks = qa.get("checks", []) if isinstance(qa, dict) else []
    if not isinstance(checks, list):
        checks = []
    for row in checks:
        if not isinstance(row, dict):
            continue
        packs += 1
        ptype = str(row.get("pack_type", ""))
        if ptype == "shorts":
            shorts += 1
        elif ptype == "ab":
            ab += 1
    return {"packs": packs, "shorts": shorts, "ab": ab}


def _update_kpi(duration_sec: float, qa: dict[str, Any]) -> dict[str, Any]:
    state = _read_json(
        KPI_FILE,
        {
            "runs_total": 0,
            "packs_created_total": 0,
            "shorts_packs_total": 0,
            "ab_packs_total": 0,
            "avg_duration_seconds": 0.0,
            "last_run_time": "",
        },
    )
    if not isinstance(state, dict):
        state = {}

    prev_runs = int(state.get("runs_total", 0))
    prev_avg = float(state.get("avg_duration_seconds", 0.0))
    counts = _pack_counts(qa)

    new_runs = prev_runs + 1
    new_avg = ((prev_avg * prev_runs) + duration_sec) / new_runs

    state["runs_total"] = new_runs
    state["packs_created_total"] = int(state.get("packs_created_total", 0)) + counts["packs"]
    state["shorts_packs_total"] = int(state.get("shorts_packs_total", 0)) + counts["shorts"]
    state["ab_packs_total"] = int(state.get("ab_packs_total", 0)) + counts["ab"]
    state["avg_duration_seconds"] = round(new_avg, 3)
    state["last_run_time"] = _now_iso()

    _write_json(KPI_FILE, state)
    return state


def run(topic: str, episodes: int, mode: str) -> dict[str, Any]:
    if str(mode).strip().lower() not in {"full", "publish_only", "shorts_only", "ab_only"}:
        raise ValueError("mode must be full|publish_only|shorts_only|ab_only")

    start = time.perf_counter()

    core_dir = ROOT / "01_CORE"
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))

    from content_factory.factory_engine import run_factory
    from content_factory.qa_checks import run_qa

    factory_result = run_factory(
        topic=topic,
        config_path=CONFIG_FILE,
        modules_path=MODULES_FILE,
        mode=mode,
        episodes_override=episodes,
    )

    manifest_path = Path(str(factory_result.get("manifest", ""))).resolve(strict=False)
    qa = run_qa(manifest_path)

    duration_sec = round(time.perf_counter() - start, 3)
    kpi = _update_kpi(duration_sec, qa)

    payload = {
        "time": _now_iso(),
        "run_id": factory_result.get("run_id", ""),
        "topic": topic,
        "mode": mode,
        "duration_seconds": duration_sec,
        "factory_ok": bool(factory_result.get("ok", False)),
        "qa_ok": bool(qa.get("ok", False)),
        "packs_checked": qa.get("packs_checked", 0),
        "kpi": {
            "runs_total": kpi.get("runs_total", 0),
            "packs_created_total": kpi.get("packs_created_total", 0),
            "shorts_packs_total": kpi.get("shorts_packs_total", 0),
            "ab_packs_total": kpi.get("ab_packs_total", 0),
            "avg_duration_seconds": kpi.get("avg_duration_seconds", 0.0),
            "last_run_time": kpi.get("last_run_time", ""),
        },
    }
    _append_jsonl(KPI_LOG, payload)

    return {
        "ok": bool(factory_result.get("ok", False)) and bool(qa.get("ok", False)),
        "run": factory_result,
        "qa": qa,
        "kpi": kpi,
        "duration_seconds": duration_sec,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Content Factory Runner")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--mode", default="full")
    args = parser.parse_args()

    try:
        result = run(args.topic, args.episodes, args.mode)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0 if result.get("ok", False) else 1
    except Exception as exc:
        payload = {"ok": False, "error": str(exc)}
        _append_jsonl(KPI_LOG, {"time": _now_iso(), "run_id": "", "event": "runner_failed", "error": str(exc)})
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
