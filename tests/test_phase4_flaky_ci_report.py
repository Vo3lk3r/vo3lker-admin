from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType


def _load_module() -> ModuleType:
    module_path = Path("tools/phase4_flaky_ci_report.py")
    spec = importlib.util.spec_from_file_location("phase4_flaky_ci_report", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("failed to load phase4_flaky_ci_report module spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_week_start_utc_iso_is_monday_midnight() -> None:
    mod = _load_module()
    value = mod._week_start_utc_iso(datetime(2026, 3, 5, 12, 0, tzinfo=timezone.utc))
    assert value == "2026-03-02T00:00:00+00:00"


def test_append_or_replace_trend_record_deduplicates_week(tmp_path: Path) -> None:
    mod = _load_module()
    trend_file = tmp_path / "reports" / "flaky_trend.jsonl"

    record_a = {
        "week_start_utc": "2026-02-23T00:00:00+00:00",
        "flaky_pct": 1.0,
    }
    record_b = {
        "week_start_utc": "2026-03-02T00:00:00+00:00",
        "flaky_pct": 0.5,
    }
    record_b_replacement = {
        "week_start_utc": "2026-03-02T00:00:00+00:00",
        "flaky_pct": 0.0,
    }

    mod._append_or_replace_trend_record(trend_file, record_a)
    mod._append_or_replace_trend_record(trend_file, record_b)
    mod._append_or_replace_trend_record(trend_file, record_b_replacement)

    lines = [line for line in trend_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    payload = [json.loads(line) for line in lines]

    assert len(payload) == 2
    assert payload[0]["week_start_utc"] == "2026-02-23T00:00:00+00:00"
    assert payload[1]["week_start_utc"] == "2026-03-02T00:00:00+00:00"
    assert payload[1]["flaky_pct"] == 0.0
