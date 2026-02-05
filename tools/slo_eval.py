import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml


def _parse_target(target: str) -> dict[str, Any]:
    target = target.strip()
    if target.startswith("<"):
        return {"op": "<", "value": _parse_value(target[1:].strip())}
    if target.startswith(">"):
        return {"op": ">", "value": _parse_value(target[1:].strip())}
    return {"op": ">=", "value": _parse_value(target)}


def _parse_value(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.endswith("%"):
        return {"value": float(text.strip("%")), "unit": "%"}
    if text.endswith("s"):
        return {"value": float(text.strip("s")), "unit": "s"}
    return {"value": float(text), "unit": ""}


def _to_percent(value: float) -> float:
    if value <= 1.0:
        return value * 100.0
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _benchmarks_map(benchmarks: dict[str, Any]) -> dict[str, Any]:
    values = {}
    for item in benchmarks.get("benchmarks", []):
        name = item.get("workflow_name")
        if name == "MasterTestSuite_FullRun":
            values["workflow_p95_latency"] = _parse_duration(item.get("p95", ""))
        if name == "Subsystem_MeshSave":
            values["subsystem_mesh_save_p95"] = _parse_duration(item.get("p95", ""))
    return values


def _parse_duration(text: str) -> float | None:
    if not text:
        return None
    match = re.match(r"([0-9]+(?:\.[0-9]+)?)s", str(text).strip())
    if not match:
        return None
    return float(match.group(1))


def _metric_values(root: Path) -> dict[str, Any]:
    values: dict[str, Any] = {}

    eval_summary = _load_json(root / "output" / "evaluation_summary.json")
    if eval_summary:
        values["workflow_success_rate"] = eval_summary.get("overall_pass_rate")

    benchmarks = _load_yaml(root / "docs" / "metrics" / "benchmarks.yml")
    values.update(_benchmarks_map(benchmarks))

    return values


def _evaluate_slo(metric: str, target: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    op = target["op"]
    target_value = target["value"]["value"]
    unit = target["value"]["unit"]
    value = None

    if metric == "successful_workflows / total_workflows":
        raw = values.get("workflow_success_rate")
        value = None if raw is None else _to_percent(float(raw))
    elif metric == "workflow_p95_latency":
        value = values.get("workflow_p95_latency")
    elif metric == "subsystem_mesh_save_p95":
        value = values.get("subsystem_mesh_save_p95")
    else:
        value = values.get(metric)

    if value is None:
        return {"status": "unknown", "value": None, "unit": unit}

    if unit == "%":
        value = _to_percent(float(value))
    else:
        value = float(value)

    ok = False
    if op == "<":
        ok = value < target_value
    elif op == ">":
        ok = value > target_value
    elif op == ">=":
        ok = value >= target_value

    return {"status": "pass" if ok else "fail", "value": value, "unit": unit}


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate ops SLOs against available metrics.")
    parser.add_argument("--out", default="output", help="Output directory")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any SLO fails")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    out_dir = (root / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    slos = _load_yaml(root / "ops" / "slo.yml").get("slos", [])
    values = _metric_values(root)

    results = []
    any_fail = False
    for slo in slos:
        target = _parse_target(str(slo.get("target", "")))
        metric = str(slo.get("metric", ""))
        eval_result = _evaluate_slo(metric, target, values)
        if eval_result["status"] == "fail":
            any_fail = True
        results.append(
            {
                "id": slo.get("id"),
                "name": slo.get("name"),
                "window": slo.get("window"),
                "metric": metric,
                "target": slo.get("target"),
                "status": eval_result["status"],
                "value": eval_result["value"],
                "unit": eval_result["unit"],
            }
        )

    output = {
        "status": "fail" if any_fail else "ok",
        "results": results,
        "values": values,
    }
    (out_dir / "slo_eval.json").write_text(json.dumps(output, indent=2), encoding="utf-8")

    if args.strict and any_fail:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
