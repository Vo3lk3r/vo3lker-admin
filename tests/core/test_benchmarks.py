from __future__ import annotations

from pathlib import Path

from src.benchmarks import get_latency_p95_threshold_seconds, load_benchmarks


def _write_yaml(tmp_path: Path, content: str):
    target = tmp_path / "docs" / "metrics"
    target.mkdir(parents=True, exist_ok=True)
    (target / "benchmarks.yml").write_text(content, encoding="utf-8")


def test_load_benchmarks_filters_non_dict_entries(tmp_path: Path):
    _write_yaml(
        tmp_path,
        """
benchmarks:
  - metric_name: X
    value: "1.5s"
  - "bad"
  - 42
""",
    )
    rows = load_benchmarks(tmp_path)
    assert len(rows) == 1
    assert rows[0]["metric_name"] == "X"


def test_load_benchmarks_handles_non_list_benchmarks_value(tmp_path: Path):
    _write_yaml(tmp_path, "benchmarks: not-a-list")
    assert load_benchmarks(tmp_path) == []


def test_get_latency_threshold_ignores_bool_values(tmp_path: Path):
    _write_yaml(
        tmp_path,
        """
benchmarks:
  - metric_name: P95_Latency_Threshold
    value: true
  - workflow_name: Subsystem_MeshSave
    threshold: "450ms"
""",
    )
    assert get_latency_p95_threshold_seconds(tmp_path) == 0.45
