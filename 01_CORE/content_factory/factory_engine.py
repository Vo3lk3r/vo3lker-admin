from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "content_factory" / "factory_config.json"
MODULES_FILE = ROOT / "01_CORE" / "content_factory" / "modules_map.json"
LOG_FILE = ROOT / "01_CORE" / "content_factory" / "logs" / "content_factory.log"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"

DEFAULT_CONFIG = {
    "language": "de",
    "episodes_per_run": 3,
    "output_root": "04_OUTPUT\\content_factory_runs",
    "include_shorts": True,
    "include_ab": True,
    "title_scoring": True,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now().isoformat()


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


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _slugify(text: str) -> str:
    value = str(text or "topic").strip().lower()
    value = value.replace("ae", "ae").replace("oe", "oe").replace("ue", "ue")
    import re

    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:48] if value else "topic"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _guardian_status() -> dict[str, Any]:
    policy = _read_json(GUARDIAN_POLICY, {})
    enabled = bool(policy.get("quarantine_enabled", False)) if isinstance(policy, dict) else False
    reason = str(policy.get("quarantine_reason", "")) if isinstance(policy, dict) else ""
    return {"quarantine_enabled": enabled, "quarantine_reason": reason}


def _guardian_validate_path(path: Path) -> dict[str, Any]:
    try:
        if str(ROOT / "01_CORE") not in sys.path:
            sys.path.insert(0, str(ROOT / "01_CORE"))
        from guardian.guardian_engine import validate_path

        result = validate_path(str(path))
        if not bool(result.get("allowed", False)):
            return {"ok": False, "reason": str(result.get("reason", "guardian_path_blocked"))}
        return {"ok": True, "reason": "guardian_path_ok"}
    except Exception:
        return {"ok": True, "reason": "guardian_unavailable"}


def _run_pwsh_script(script_rel: str, args: list[str]) -> dict[str, Any]:
    script = (ROOT / script_rel).resolve(strict=False)
    if not script.exists():
        return {"ok": False, "error": f"script_missing:{script_rel}"}
    cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)] + args
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    payload: dict[str, Any] = {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "stdout": stdout[-4000:],
        "stderr": stderr[-2000:],
        "script": str(script),
    }
    if stdout:
        try:
            parsed = json.loads(stdout)
            if isinstance(parsed, dict):
                payload["json"] = parsed
        except json.JSONDecodeError:
            pass
    return payload


def _latest_dir(root: Path, prefix: str) -> Path | None:
    if not root.exists() or not root.is_dir():
        return None
    rows = [p for p in root.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not rows:
        return None
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return rows[0]


def _latest_file(root: Path, name: str) -> Path | None:
    if not root.exists() or not root.is_dir():
        return None
    rows = sorted(root.rglob(name), key=lambda p: p.stat().st_mtime, reverse=True)
    return rows[0] if rows else None


def _collect_artifact(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path), "exists": False}
    if path.is_file():
        return {
            "path": str(path),
            "exists": True,
            "type": "file",
            "size": path.stat().st_size,
            "sha256": _sha256_file(path),
        }
    files = [p for p in path.rglob("*") if p.is_file()]
    return {
        "path": str(path),
        "exists": True,
        "type": "dir",
        "files": len(files),
        "sha256": hashlib.sha256("\n".join(sorted(str(p) for p in files)).encode("utf-8")).hexdigest(),
    }


def run_factory(
    topic: str,
    config_path: Path,
    modules_path: Path,
    mode: str = "full",
    episodes_override: int | None = None,
) -> dict[str, Any]:
    cfg = _read_json(config_path, DEFAULT_CONFIG)
    if not isinstance(cfg, dict):
        cfg = DEFAULT_CONFIG
    modules = _read_json(modules_path, {})
    if not isinstance(modules, dict):
        modules = {}

    clean_topic = str(topic or "").strip()
    if not clean_topic:
        raise ValueError("topic is required")
    mode_norm = str(mode or "full").strip().lower()
    allowed_modes = {"full", "publish_only", "shorts_only", "ab_only"}
    if mode_norm not in allowed_modes:
        raise ValueError(f"invalid mode: {mode_norm}")
    if episodes_override is not None and episodes_override < 1:
        raise ValueError("episodes_override must be >= 1")
    if episodes_override is not None:
        cfg["episodes_per_run"] = int(episodes_override)

    output_root = (ROOT / str(cfg.get("output_root", DEFAULT_CONFIG["output_root"]))).resolve(strict=False)
    enforced_root = (ROOT / "04_OUTPUT" / "content_factory_runs").resolve(strict=False)
    if output_root != enforced_root:
        raise ValueError("output_root must be exactly 04_OUTPUT\\content_factory_runs")
    if not _within(output_root, enforced_root):
        raise ValueError("output_root escapes allowed scope")

    now_dt = _now()
    stamp = f"{now_dt.strftime('%Y%m%d-%H%M%S')}-{int(now_dt.microsecond / 1000):03d}"
    run_id = f"CF-{stamp}_{_slugify(clean_topic)}"
    run_dir = (output_root / run_id).resolve(strict=False)
    if not _within(run_dir, output_root):
        raise PermissionError("run_dir outside content_factory_runs")

    g_path = _guardian_validate_path(run_dir)
    if not g_path.get("ok", False):
        raise PermissionError(f"guardian path blocked: {g_path.get('reason')}")

    run_dir.mkdir(parents=True, exist_ok=False)
    guardian = _guardian_status()

    artifacts: list[dict[str, Any]] = []
    module_results: dict[str, Any] = {}

    run_full = mode_norm == "full"
    run_publish = mode_norm in {"full", "publish_only"}
    run_shorts = mode_norm in {"full", "shorts_only"}
    run_ab = mode_norm in {"full", "ab_only"}
    run_scoring = mode_norm in {"full", "publish_only"}
    run_hooks = mode_norm == "full"
    run_captions = mode_norm == "full"

    series_dir: Path | None = None
    if run_full:
        series_script = str(modules.get("series_builder", {}).get("script", "05_SCRIPTS\\vo3lkr_series_plan.ps1"))
        series_result = _run_pwsh_script(series_script, ["-Topic", clean_topic])
        module_results["series_builder"] = series_result
        series_dir = _latest_dir(ROOT / "04_OUTPUT" / "series_plans", "SERIES-")
        if series_dir:
            artifacts.append(_collect_artifact(series_dir))

    pipeline_result: dict[str, Any] = {"ok": True, "skipped": True}
    if run_full:
        pipeline_script = str(modules.get("pipeline", {}).get("script", "05_SCRIPTS\\vo3lkr_pipeline_run.ps1"))
        pipeline_result = _run_pwsh_script(pipeline_script, [])
        module_results["pipeline"] = pipeline_result

    # Determine input run folder for downstream modules
    pipeline_run_dir: Path | None = None
    pjson = pipeline_result.get("json", {}) if isinstance(pipeline_result, dict) else {}
    if isinstance(pjson, dict) and str(pjson.get("run_dir", "")).strip():
        candidate = Path(str(pjson.get("run_dir"))).resolve(strict=False)
        if candidate.exists() and candidate.is_dir() and _within(candidate, ROOT / "04_OUTPUT" / "pipeline_runs"):
            pipeline_run_dir = candidate
    if pipeline_run_dir is None:
        pipeline_run_dir = _latest_dir(ROOT / "04_OUTPUT" / "pipeline_runs", "RUN-")
    if pipeline_run_dir:
        artifacts.append(_collect_artifact(pipeline_run_dir))

    publish_dir: Path | None = None
    if run_publish:
        publish_script = str(modules.get("publish_pack", {}).get("script", "05_SCRIPTS\\vo3lkr_publish_pack.ps1"))
        publish_args = ["-InputRun", str(pipeline_run_dir)] if pipeline_run_dir else []
        publish_result = _run_pwsh_script(publish_script, publish_args)
        module_results["publish_pack"] = publish_result
        publish_dir = _latest_dir(ROOT / "04_OUTPUT" / "publish_packs", "PACK-")
        if publish_dir:
            artifacts.append(_collect_artifact(publish_dir))
    else:
        publish_dir = _latest_dir(ROOT / "04_OUTPUT" / "publish_packs", "PACK-")

    # 4) Optional shorts
    include_shorts = bool(cfg.get("include_shorts", True))
    if include_shorts and run_shorts:
        shorts_script = str(modules.get("shorts_pack", {}).get("script", "05_SCRIPTS\\vo3lkr_shorts_pack.ps1"))
        shorts_args = ["-InputRun", str(pipeline_run_dir)] if pipeline_run_dir else []
        shorts_result = _run_pwsh_script(shorts_script, shorts_args)
        module_results["shorts_pack"] = shorts_result
        shorts_root = ROOT / "04_OUTPUT" / "publish_packs" / "shorts"
        shorts_dir = _latest_dir(shorts_root, "SHORTS-")
        if shorts_dir:
            artifacts.append(_collect_artifact(shorts_dir))

    # 5) Optional AB pack
    include_ab = bool(cfg.get("include_ab", True))
    if include_ab and run_ab and publish_dir is not None:
        ab_script = str(modules.get("ab_pack", {}).get("script", "05_SCRIPTS\\vo3lkr_ab_pack.ps1"))
        ab_result = _run_pwsh_script(ab_script, ["-InputPath", str(publish_dir)])
        module_results["ab_pack"] = ab_result
        ab_root = ROOT / "04_OUTPUT" / "publish_packs" / "ab_tests"
        ab_dir = _latest_dir(ab_root, "AB-")
        if ab_dir:
            artifacts.append(_collect_artifact(ab_dir))

    # 6) Title scorer
    if run_scoring and bool(cfg.get("title_scoring", True)) and pipeline_run_dir is not None:
        titles_file = pipeline_run_dir / "titles.json"
        if titles_file.exists():
            score_script = str(modules.get("title_scorer", {}).get("script", "05_SCRIPTS\\vo3lkr_score_titles.ps1"))
            score_result = _run_pwsh_script(score_script, ["-InputPath", str(titles_file)])
            module_results["title_scorer"] = score_result
            ranked = pipeline_run_dir / "ranked_titles.json"
            if ranked.exists():
                artifacts.append(_collect_artifact(ranked))

    # 7) Hooks
    if run_hooks:
        hooks_script = str(modules.get("hook_generator", {}).get("script", "05_SCRIPTS\\vo3lkr_generate_hooks.ps1"))
        hooks_result = _run_pwsh_script(hooks_script, ["-Topic", clean_topic])
        module_results["hook_generator"] = hooks_result
        hooks_dir = _latest_dir(ROOT / "04_OUTPUT" / "hooks", "HOOKS-")
        if hooks_dir:
            artifacts.append(_collect_artifact(hooks_dir))

    # 8) Captions from first episode hook/text
    if run_captions:
        script_text = f"{clean_topic}: Fokus setzen. Prozess starten. Ergebnis pruefen."
        series_latest = series_dir
        if series_latest and (series_latest / "episodes.json").exists():
            episodes = _read_json(series_latest / "episodes.json", [])
            if isinstance(episodes, list) and episodes:
                first = episodes[0] if isinstance(episodes[0], dict) else {}
                script_text = f"{first.get('title', clean_topic)}. {first.get('hook', '')}".strip()

        captions_script = str(modules.get("caption_styler", {}).get("script", "05_SCRIPTS\\vo3lkr_style_captions.ps1"))
        captions_result = _run_pwsh_script(captions_script, ["-ScriptText", script_text])
        module_results["caption_styler"] = captions_result
        captions_dir = _latest_dir(ROOT / "04_OUTPUT" / "captions", "CAPTIONS-")
        if captions_dir:
            artifacts.append(_collect_artifact(captions_dir))

    # Build run-local manifest only under content_factory_runs
    manifest = {
        "run_id": run_id,
        "created_at": _iso_now(),
        "topic": clean_topic,
        "mode": mode_norm,
        "config": cfg,
        "guardian": guardian,
        "modules": module_results,
        "artifacts": artifacts,
    }
    manifest_file = run_dir / "manifest.json"
    _write_json(manifest_file, manifest)

    final = {
        "ok": True,
        "run_id": run_id,
        "run_dir": str(run_dir),
        "manifest": str(manifest_file),
        "artifacts": len(artifacts),
        "quarantine_enabled": guardian["quarantine_enabled"],
    }
    _append_log("content_factory_run", final)
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Content Factory Core")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--config", default=str(CONFIG_FILE))
    parser.add_argument("--modules", default=str(MODULES_FILE))
    parser.add_argument("--mode", default="full")
    parser.add_argument("--episodes", type=int, default=0)
    args = parser.parse_args()

    try:
        result = run_factory(
            args.topic,
            Path(args.config),
            Path(args.modules),
            mode=args.mode,
            episodes_override=(args.episodes if args.episodes > 0 else None),
        )
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("content_factory_run_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
