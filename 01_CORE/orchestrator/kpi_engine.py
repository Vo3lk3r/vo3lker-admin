from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOPIC_OUTPUT_ROOT = ROOT / "04_OUTPUT" / "topic_runs"
KPI_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_kpi.log"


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


def _append_log(event: str, payload: dict[str, Any]) -> None:
    KPI_LOG.parent.mkdir(parents=True, exist_ok=True)
    with KPI_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _safe_path(raw: Any) -> Path | None:
    text = str(raw or "").strip()
    if not text:
        return None
    p = Path(text).resolve(strict=False)
    if not _within(p, ROOT):
        return None
    return p


def _file_count(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return 1
    return sum(1 for item in path.rglob("*") if item.is_file())


def _read_title_count(path: Path) -> int:
    payload = _read_json(path, [])
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        ranked = payload.get("ranked_titles")
        if isinstance(ranked, list):
            return len(ranked)
        titles = payload.get("titles")
        if isinstance(titles, list):
            return len(titles)
    return 0


def _read_hooks_count(path: Path) -> int:
    if not path.exists() or not path.is_file():
        return 0
    count = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.strip()
        if not text:
            continue
        count += 1
    return count


def _first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None


def compute_topic_kpi(topic_run_dir: Path, run_id: str = "") -> dict[str, Any]:
    topic_run_dir = topic_run_dir.resolve(strict=False)
    if not _within(topic_run_dir, TOPIC_OUTPUT_ROOT):
        raise PermissionError("topic_run_dir outside allowed root")

    paths_json = _read_json(topic_run_dir / "paths.json", {})
    topic = str(paths_json.get("topic", topic_run_dir.name)) if isinstance(paths_json, dict) else topic_run_dir.name
    run_id_value = str(paths_json.get("run_id", run_id)).strip() if isinstance(paths_json, dict) else run_id

    sources: list[Path] = [topic_run_dir]
    artifact_paths: list[Path] = []
    has_publish_pack = False
    has_shorts_pack = False
    has_ab_pack = False
    errors_in_logs = 0
    missing_manifest_or_hash = 0
    reasons: list[str] = []

    content_run = _safe_path(paths_json.get("content_factory_run")) if isinstance(paths_json, dict) else None
    pipeline_run = _safe_path(paths_json.get("pipeline_run")) if isinstance(paths_json, dict) else None
    if content_run is not None:
        sources.append(content_run)
    if pipeline_run is not None:
        sources.append(pipeline_run)

    cmd_payload = paths_json.get("command", {}) if isinstance(paths_json, dict) else {}
    if isinstance(cmd_payload, dict):
        if int(cmd_payload.get("exit_code", 0)) != 0:
            errors_in_logs += 1
        if str(cmd_payload.get("stderr", "")).strip():
            errors_in_logs += 1

    content_manifest = content_run / "manifest.json" if content_run is not None else None
    manifest_payload = _read_json(content_manifest, {}) if content_manifest and content_manifest.exists() else {}
    if not isinstance(manifest_payload, dict) or not manifest_payload:
        missing_manifest_or_hash += 1
    else:
        modules = manifest_payload.get("modules", {})
        if isinstance(modules, dict):
            for module in modules.values():
                if isinstance(module, dict) and not bool(module.get("ok", False)):
                    errors_in_logs += 1

        artifacts = manifest_payload.get("artifacts", [])
        if isinstance(artifacts, list) and artifacts:
            hash_missing = False
            for artifact in artifacts:
                if not isinstance(artifact, dict):
                    continue
                artifact_path = _safe_path(artifact.get("path", ""))
                if artifact_path is not None:
                    artifact_paths.append(artifact_path)
                if str(artifact.get("path", "")).find("\\publish_packs\\PACK-") >= 0:
                    has_publish_pack = True
                if str(artifact.get("path", "")).find("\\publish_packs\\shorts\\") >= 0:
                    has_shorts_pack = True
                if str(artifact.get("path", "")).find("\\publish_packs\\ab_tests\\") >= 0:
                    has_ab_pack = True
                if not str(artifact.get("sha256", "")).strip():
                    hash_missing = True
            if hash_missing:
                missing_manifest_or_hash += 1
        else:
            missing_manifest_or_hash += 1

    all_paths: list[Path] = []
    seen: set[str] = set()
    for p in sources + artifact_paths:
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        all_paths.append(p)

    files_count = sum(_file_count(p) for p in all_paths)

    title_candidates: list[Path] = []
    hook_candidates: list[Path] = []
    captions_present = False
    checklists_present = False

    if pipeline_run is not None:
        title_candidates.extend([pipeline_run / "ranked_titles.json", pipeline_run / "titles.json"])
        hook_candidates.append(pipeline_run / "hashtags.txt")
        if (pipeline_run / "captions.srt").exists():
            captions_present = True

    for path in artifact_paths:
        name_low = str(path).lower()
        if path.is_file() and path.name.lower() in {"titles.json", "ranked_titles.json"}:
            title_candidates.append(path)
        if path.is_file() and path.name.lower() == "hooks.txt":
            hook_candidates.append(path)
        if path.is_dir():
            if not captions_present and (path / "captions.srt").exists():
                captions_present = True
            if not checklists_present:
                checklist_hits = list(path.rglob("checklist*.md"))
                if checklist_hits:
                    checklists_present = True
            if "hooks" in name_low and not hook_candidates:
                hook_file = path / "hooks.txt"
                if hook_file.exists():
                    hook_candidates.append(hook_file)
            if "publish_packs\\pack-" in name_low:
                has_publish_pack = True
            if "publish_packs\\shorts\\" in name_low:
                has_shorts_pack = True
            if "publish_packs\\ab_tests\\" in name_low:
                has_ab_pack = True

    titles_path = _first_existing(title_candidates)
    hooks_path = _first_existing(hook_candidates)
    titles_count = _read_title_count(titles_path) if titles_path else 0
    hooks_count = _read_hooks_count(hooks_path) if hooks_path else 0

    score = 0

    packs_score = 0
    if has_publish_pack:
        packs_score += 20
        reasons.append("publish_pack_present")
    else:
        reasons.append("publish_pack_missing")
    if has_shorts_pack:
        packs_score += 12
        reasons.append("shorts_pack_present")
    else:
        reasons.append("shorts_pack_missing")
    if has_ab_pack:
        packs_score += 12
        reasons.append("ab_pack_present")
    else:
        reasons.append("ab_pack_missing")
    score += packs_score

    title_score = 10 if titles_count >= 10 else int((titles_count / 10.0) * 10)
    hook_score = 10 if hooks_count >= 10 else int((hooks_count / 10.0) * 10)
    score += title_score + hook_score
    reasons.append(f"titles_count={titles_count}")
    reasons.append(f"hooks_count={hooks_count}")

    if captions_present:
        score += 8
        reasons.append("captions_present")
    else:
        reasons.append("captions_missing")
    if checklists_present:
        score += 8
        reasons.append("checklists_present")
    else:
        reasons.append("checklists_missing")

    if missing_manifest_or_hash == 0:
        score += 20
        reasons.append("manifests_and_hashes_present")
    else:
        penalty = min(20, missing_manifest_or_hash * 10)
        score -= penalty
        reasons.append(f"manifest_hash_missing={missing_manifest_or_hash}")

    if files_count > 0:
        score += 5
        reasons.append("files_detected")
    else:
        reasons.append("no_files_detected")

    if errors_in_logs > 0:
        penalty = min(35, errors_in_logs * 7)
        score -= penalty
        reasons.append(f"errors_in_logs={errors_in_logs}")
    else:
        reasons.append("no_errors_in_logs")

    score = max(0, min(100, int(score)))
    kpi = {
        "run_id": run_id_value,
        "topic": topic,
        "files_count": int(files_count),
        "has_publish_pack": bool(has_publish_pack),
        "has_shorts_pack": bool(has_shorts_pack),
        "has_ab_pack": bool(has_ab_pack),
        "titles_count": int(titles_count),
        "hooks_count": int(hooks_count),
        "captions_present": bool(captions_present),
        "checklists_present": bool(checklists_present),
        "errors_in_logs": int(errors_in_logs),
        "score_0_100": score,
        "score_reasons": reasons,
    }
    _write_json(topic_run_dir / "kpi_score.json", kpi)
    _append_log("topic_kpi", {"topic_dir": str(topic_run_dir), "run_id": run_id_value, "score": score})
    return kpi
