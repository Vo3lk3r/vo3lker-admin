from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
STANDARD_FILE = ROOT / "01_CORE" / "publishing" / "publish_pack_standard.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "publish_packs"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "publish_pack.log"
COMPLIANCE_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "compliance.log"
COMPLIANCE_DIR = ROOT / "01_CORE" / "publishing" / "compliance_checklists"
YOUTUBE_CHECKLIST = COMPLIANCE_DIR / "checklist_youtube_de.md"
GENERAL_CHECKLIST = COMPLIANCE_DIR / "checklist_general_de.md"
ASSET_PLANS_ROOT = ROOT / "04_OUTPUT" / "assets_plans"
ALLOWED_INPUT_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"

REQUIRED_INPUT = [
    "research.json",
    "script_de.md",
    "titles.json",
    "descriptions.json",
    "hashtags.txt",
]


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _append_compliance_log(event: str, payload: dict[str, Any]) -> None:
    COMPLIANCE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with COMPLIANCE_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _slugify(text: str) -> str:
    if not text:
        return "general"
    normalized = text.strip().lower().replace("ae", "ae")
    normalized = normalized.replace("oe", "oe").replace("ue", "ue").replace("ss", "ss")
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized)
    normalized = re.sub(r"-+", "-", normalized).strip("-")
    return normalized[:48] if normalized else "general"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_standard_required() -> list[str]:
    data = _read_json(STANDARD_FILE, {})
    required = data.get("input_required", REQUIRED_INPUT) if isinstance(data, dict) else REQUIRED_INPUT
    if not isinstance(required, list):
        return REQUIRED_INPUT
    parsed = [str(v).strip() for v in required if str(v).strip()]
    return parsed or REQUIRED_INPUT


def _require_non_empty(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        raise ValueError(f"Required file missing or empty: {path.name}")


def _check_input(run_dir: Path, required_files: list[str]) -> None:
    for name in required_files:
        p = run_dir / name
        _require_non_empty(p)


def _read_niche(run_dir: Path) -> str:
    research = _read_json(run_dir / "research.json", {})
    if isinstance(research, dict):
        niche = str(research.get("niche", "")).strip()
        if niche:
            return niche
    return "general"


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _copy_compliance_checklist(dest: Path) -> None:
    source = YOUTUBE_CHECKLIST if YOUTUBE_CHECKLIST.exists() else GENERAL_CHECKLIST
    if source.exists():
        _copy_file(source, dest)
        _append_compliance_log(
            "checklist_copied",
            {"source": str(source), "destination": str(dest)},
        )
        return
    fallback = (
        "# Publish-Checklist (DE)\n\n"
        "1. Urheberrecht und Quellen pruefen\n"
        "2. Werbung/Affiliate korrekt kennzeichnen\n"
        "3. Datenschutz und Plattformregeln pruefen\n"
    )
    _write_text(dest, fallback)
    _append_compliance_log(
        "checklist_fallback_used",
        {"destination": str(dest), "reason": "no_checklist_file"},
    )


def _ensure_asset_plans_for_run(run_dir: Path) -> dict[str, Any]:
    run_id = run_dir.name
    plans_dir = ASSET_PLANS_ROOT / run_id
    if plans_dir.exists() and plans_dir.is_dir():
        return {"ok": True, "generated": False, "run_id": run_id, "output_dir": str(plans_dir)}
    try:
        from assets.hooks.hooks_runner import generate_asset_plans
    except Exception as exc:
        return {"ok": False, "generated": False, "error": f"hooks_unavailable: {exc}"}
    try:
        result = generate_asset_plans(run_id=run_id, input_run=str(run_dir))
        return {"ok": bool(result.get("ok", False)), "generated": True, **result}
    except Exception as exc:
        return {"ok": False, "generated": False, "error": str(exc)}


def _copy_asset_plans_into_pack(run_dir: Path, pack_dir: Path) -> dict[str, Any]:
    ensure = _ensure_asset_plans_for_run(run_dir)
    if not ensure.get("ok", False):
        return ensure
    plans_dir = ASSET_PLANS_ROOT / run_dir.name
    if not plans_dir.exists() or not plans_dir.is_dir():
        return {"ok": False, "error": "plans_dir_missing"}
    copied: list[str] = []
    for file in sorted(plans_dir.glob("*.json")):
        dst = pack_dir / "03_assets" / "plans" / file.name
        _copy_file(file, dst)
        copied.append(file.name)
    return {"ok": True, "copied": copied, "source": str(plans_dir)}


def _try_score_titles(titles_path: Path, ranked_out: Path) -> dict[str, Any]:
    try:
        from scoring.title_scorer import score_titles
    except Exception as exc:
        return {"ok": False, "error": f"title_scorer_unavailable: {exc}"}
    try:
        return score_titles(titles_path, ranked_out)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _build_manifest(pack_dir: Path, source_run_dir: Path, niche_slug: str) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for f in sorted(pack_dir.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(pack_dir).as_posix()
        rows.append(
            {
                "path": rel,
                "size": f.stat().st_size,
                "sha256": _sha256(f),
            }
        )
    return {
        "created_at": _iso_now(),
        "source_run_dir": str(source_run_dir),
        "pack_dir": str(pack_dir),
        "niche_slug": niche_slug,
        "files": rows,
    }


def build_pack(input_run_dir: Path) -> dict[str, Any]:
    run_dir = input_run_dir.resolve(strict=False)
    if not run_dir.exists() or not run_dir.is_dir():
        raise FileNotFoundError(f"Input run folder not found: {run_dir}")
    if not _within(run_dir, ALLOWED_INPUT_ROOT):
        raise PermissionError("Input run folder must be inside 04_OUTPUT\\pipeline_runs")

    required_files = _load_standard_required()
    _check_input(run_dir, required_files)

    niche_slug = _slugify(_read_niche(run_dir))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    pack_name = f"PACK-{stamp}_{niche_slug}"

    pack_dir = OUTPUT_ROOT / pack_name
    if pack_dir.exists():
        raise FileExistsError(f"Pack folder already exists: {pack_dir}")
    if not _within(pack_dir, OUTPUT_ROOT):
        raise PermissionError("Pack folder escapes output root")

    _copy_file(run_dir / "script_de.md", pack_dir / "01_script" / "script_de.md")
    _copy_file(run_dir / "titles.json", pack_dir / "02_metadata" / "titles.json")
    _copy_file(run_dir / "descriptions.json", pack_dir / "02_metadata" / "descriptions.json")
    _copy_file(run_dir / "hashtags.txt", pack_dir / "02_metadata" / "hashtags.txt")
    title_score_result = _try_score_titles(
        pack_dir / "02_metadata" / "titles.json",
        pack_dir / "02_metadata" / "ranked_titles.json",
    )

    placeholders = (
        "Asset placeholders\n"
        "- thumbnail_de.txt\n"
        "- broll_notes.txt\n"
        "- shotlist.txt\n"
    )
    _write_text(pack_dir / "03_assets" / "placeholders.txt", placeholders)
    assets_plan_result = _copy_asset_plans_into_pack(run_dir, pack_dir)
    _copy_compliance_checklist(pack_dir / "04_checklist" / "checklist_de.md")

    manifest = _build_manifest(pack_dir, run_dir, niche_slug)
    manifest_path = pack_dir / "00_manifest" / "manifest.json"
    _write_text(manifest_path, json.dumps(manifest, ensure_ascii=True, indent=2) + "\n")

    zip_path = pack_dir / "publish_pack.zip"
    with ZipFile(zip_path, mode="w", compression=ZIP_DEFLATED) as archive:
        for f in sorted(pack_dir.rglob("*")):
            if not f.is_file():
                continue
            if f.resolve(strict=False) == zip_path.resolve(strict=False):
                continue
            archive.write(f, arcname=f.relative_to(pack_dir).as_posix())

    final_manifest = _build_manifest(pack_dir, run_dir, niche_slug)
    _write_text(manifest_path, json.dumps(final_manifest, ensure_ascii=True, indent=2) + "\n")

    result = {
        "ok": True,
        "input_run_dir": str(run_dir),
        "pack_dir": str(pack_dir),
        "zip_path": str(zip_path),
        "niche_slug": niche_slug,
        "title_scoring": title_score_result,
        "asset_plans": assets_plan_result,
    }
    _append_log("publish_pack_created", result)
    return result


def _latest_run_dir() -> Path:
    ALLOWED_INPUT_ROOT.mkdir(parents=True, exist_ok=True)
    candidates = [p for p in ALLOWED_INPUT_ROOT.iterdir() if p.is_dir() and p.name.startswith("RUN-")]
    if not candidates:
        raise FileNotFoundError("No RUN-* folder found in 04_OUTPUT\\pipeline_runs")
    candidates.sort(key=lambda p: p.name, reverse=True)
    return candidates[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build publish-ready social media pack")
    parser.add_argument("--input-run", default="", help="Path to pipeline run folder")
    args = parser.parse_args()

    try:
        run_dir = Path(args.input_run) if args.input_run else _latest_run_dir()
        result = build_pack(run_dir)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("publish_pack_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
