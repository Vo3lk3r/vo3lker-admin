from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[3]
CONFIG_FILE = ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "pipeline_config.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "pipeline.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _load_step(step_file: Path) -> Callable[[dict[str, Any]], dict[str, Any]]:
    spec = importlib.util.spec_from_file_location(f"revenue_v1_{step_file.stem}", str(step_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load step module: {step_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[attr-defined]
    if not hasattr(module, "run"):
        raise RuntimeError(f"Step has no run(context): {step_file}")
    return getattr(module, "run")


def _guardian_precheck(output_root: Path) -> dict[str, Any]:
    try:
        core_dir = ROOT / "01_CORE"
        if str(core_dir) not in sys.path:
            sys.path.insert(0, str(core_dir))
        from guardian.guardian_engine import validate_action, validate_path
    except Exception:
        return {"ok": True, "reason": "guardian_unavailable"}

    path_check = validate_path(str(output_root))
    if not path_check.get("allowed", False):
        return {"ok": False, "reason": str(path_check.get("reason", "path_blocked"))}

    action_check = validate_action(
        action="system_scan",
        params={"path": str(output_root), "network": False, "destructive": False, "write_mb": 1},
        approval_token="",
    )
    if not action_check.get("allowed", False):
        return {"ok": False, "reason": str(action_check.get("reason", "action_blocked"))}
    return {"ok": True, "reason": "guardian_ok"}


def _quality_checks(run_dir: Path) -> dict[str, Any]:
    required = {
        "research.json": 80,
        "script_de.md": 300,
        "titles.json": 40,
        "descriptions.json": 40,
        "hashtags.txt": 20,
    }
    checks: dict[str, Any] = {}
    all_ok = True
    for name, min_len in required.items():
        file = run_dir / name
        if not file.exists():
            checks[name] = {"ok": False, "reason": "missing"}
            all_ok = False
            continue
        content = file.read_text(encoding="utf-8", errors="replace")
        size = len(content.strip())
        ok = size >= min_len
        checks[name] = {"ok": ok, "length": size, "min_length": min_len}
        if not ok:
            all_ok = False
    checks["all_ok"] = all_ok
    return checks


def _generate_asset_plans_optional(run_id: str, run_dir: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    if not bool(cfg.get("generate_asset_plans", False)):
        return {"ok": True, "enabled": False}
    try:
        from assets.hooks.hooks_runner import generate_asset_plans
    except Exception as exc:
        return {"ok": False, "enabled": True, "error": f"hooks_unavailable: {exc}"}
    try:
        return generate_asset_plans(run_id=run_id, input_run=str(run_dir))
    except Exception as exc:
        return {"ok": False, "enabled": True, "error": str(exc)}


def run_pipeline(config_path: Path) -> dict[str, Any]:
    cfg = _read_json(config_path, {})
    if not isinstance(cfg, dict):
        raise ValueError("pipeline_config.json must be a JSON object")

    output_root_rel = str(cfg.get("output_root", "04_OUTPUT\\pipeline_runs"))
    output_root = (ROOT / output_root_rel).resolve(strict=False)
    sandbox_output = (ROOT / "04_OUTPUT" / "pipeline_runs").resolve(strict=False)
    if output_root != sandbox_output:
        raise ValueError("output_root must be exactly 04_OUTPUT\\pipeline_runs")
    if not _within(output_root, sandbox_output):
        raise ValueError("output_root escapes allowed pipeline scope")

    guard = _guardian_precheck(output_root)
    if not guard.get("ok", False):
        _append_log("pipeline_blocked", {"reason": guard.get("reason", "guardian_blocked")})
        return {"ok": False, "error": "guardian_blocked", "reason": guard.get("reason", "guardian_blocked")}

    output_root.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("RUN-%Y%m%d-%H%M")
    run_dir = output_root / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    def safe_write_text(rel_name: str, text: str) -> None:
        target = (run_dir / rel_name).resolve(strict=False)
        if not _within(target, output_root):
            raise PermissionError(f"write blocked outside pipeline root: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def safe_write_json(rel_name: str, payload: Any) -> None:
        safe_write_text(rel_name, json.dumps(payload, ensure_ascii=True, indent=2) + "\n")

    context: dict[str, Any] = {
        "config": cfg,
        "run_id": run_id,
        "run_dir": run_dir,
        "safe_write_text": safe_write_text,
        "safe_write_json": safe_write_json,
        "quality_checks": {},
    }

    steps = [
        ("research", ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "steps" / "research_step.py"),
        ("content", ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "steps" / "content_step.py"),
    ]

    for name, file in steps:
        started = time.perf_counter()
        try:
            result = _load_step(file)(context)
            elapsed = round(time.perf_counter() - started, 4)
            _append_log("pipeline_step", {"run_id": run_id, "step": name, "ok": True, "duration_sec": elapsed, "result": result})
            if name == "research":
                context["research"] = result["research"]
        except Exception as exc:
            elapsed = round(time.perf_counter() - started, 4)
            _append_log("pipeline_step", {"run_id": run_id, "step": name, "ok": False, "duration_sec": elapsed, "error": str(exc)})
            return {"ok": False, "run_id": run_id, "error": "step_failed", "step": name, "message": str(exc)}

    qc = _quality_checks(run_dir)
    context["quality_checks"] = qc
    _append_log("pipeline_quality", {"run_id": run_id, "checks": qc})
    if not qc.get("all_ok", False):
        return {"ok": False, "run_id": run_id, "error": "quality_check_failed", "checks": qc}

    asset_plan_result = _generate_asset_plans_optional(run_id, run_dir, cfg)
    _append_log("pipeline_assets_plan", {"run_id": run_id, "result": asset_plan_result})

    package_step = ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "steps" / "package_step.py"
    started = time.perf_counter()
    try:
        package_result = _load_step(package_step)(context)
        elapsed = round(time.perf_counter() - started, 4)
        _append_log("pipeline_step", {"run_id": run_id, "step": "package", "ok": True, "duration_sec": elapsed, "result": package_result})
    except Exception as exc:
        elapsed = round(time.perf_counter() - started, 4)
        _append_log("pipeline_step", {"run_id": run_id, "step": "package", "ok": False, "duration_sec": elapsed, "error": str(exc)})
        return {"ok": False, "run_id": run_id, "error": "step_failed", "step": "package", "message": str(exc)}

    result = {
        "ok": True,
        "run_id": run_id,
        "run_dir": str(run_dir),
        "quality_checks": qc,
        "asset_plans": asset_plan_result,
        "package": package_result,
    }
    _append_log("pipeline_completed", {"run_id": run_id, "ok": True})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Revenue Pipeline v1")
    parser.add_argument("--config", default=str(CONFIG_FILE))
    args = parser.parse_args()
    result = run_pipeline(Path(args.config))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
