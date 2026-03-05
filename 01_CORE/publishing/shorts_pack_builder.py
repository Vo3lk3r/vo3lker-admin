from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
STANDARD_FILE = ROOT / "01_CORE" / "publishing" / "shorts_standard.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "publish_packs" / "shorts"
PIPELINE_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "shorts_pack.log"
COMPLIANCE_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "compliance.log"
COMPLIANCE_DIR = ROOT / "01_CORE" / "publishing" / "compliance_checklists"
SHORTS_CHECKLIST = COMPLIANCE_DIR / "checklist_shorts_de.md"
GENERAL_CHECKLIST = COMPLIANCE_DIR / "checklist_general_de.md"


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _append_compliance_log(event: str, payload: dict[str, Any]) -> None:
    COMPLIANCE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with COMPLIANCE_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": _iso_now(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _slugify(text: str) -> str:
    normalized = str(text or "general").strip().lower()
    normalized = normalized.replace("ae", "ae").replace("oe", "oe").replace("ue", "ue")
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized)
    normalized = re.sub(r"-+", "-", normalized).strip("-")
    return normalized[:48] if normalized else "general"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _latest_run_dir() -> Path:
    PIPELINE_ROOT.mkdir(parents=True, exist_ok=True)
    runs = [p for p in PIPELINE_ROOT.iterdir() if p.is_dir() and p.name.startswith("RUN-")]
    if not runs:
        raise FileNotFoundError("No RUN-* directory in 04_OUTPUT\\pipeline_runs")
    runs.sort(key=lambda p: p.name, reverse=True)
    return runs[0]


def _safe_run_dir(raw: str | None) -> Path:
    if not raw:
        return _latest_run_dir()
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = (ROOT / candidate).resolve(strict=False)
    else:
        candidate = candidate.resolve(strict=False)
    if not _within(candidate, PIPELINE_ROOT):
        raise PermissionError("input_run must be under 04_OUTPUT\\pipeline_runs")
    if not candidate.exists() or not candidate.is_dir():
        raise FileNotFoundError(f"input_run not found: {candidate}")
    return candidate


def _niche_from_run(run_dir: Path) -> str:
    research = _read_json(run_dir / "research.json", {})
    if isinstance(research, dict):
        value = str(research.get("niche", "")).strip()
        if value:
            return value
    return "general"


def _load_source_script(run_dir: Path | None, direct_script: str | None) -> str:
    if direct_script and direct_script.strip():
        return direct_script.strip()
    if run_dir is not None:
        p = run_dir / "script_de.md"
        if p.exists():
            return p.read_text(encoding="utf-8", errors="replace").strip()
    raise ValueError("No script source available. Provide --script-text or a run folder with script_de.md")


def _split_sentences(text: str) -> list[str]:
    raw = text.replace("\r", "\n")
    no_md = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", raw)
    no_md = re.sub(r"(?m)^\s*[-*+]\s+", "", no_md)
    cleaned = re.sub(r"\s+", " ", no_md.replace("\n", " ")).strip()
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [p.strip() for p in parts if p.strip()]


def _build_shorts_script(source: str, max_words: int) -> str:
    sentences = _split_sentences(source)
    if not sentences:
        raise ValueError("Source script is empty")

    lines: list[str] = []
    total_words = 0
    for sentence in sentences:
        words = sentence.split()
        if not words:
            continue
        if total_words + len(words) > max_words and lines:
            break
        lines.append(sentence)
        total_words += len(words)
        if len(lines) >= 8:
            break

    if not lines:
        lines = ["Schneller Hook. Klarer Nutzen. Sofort umsetzen."]

    # Ensure max word ceiling even if first sentence is long.
    merged_words = " ".join(lines).split()[:max_words]
    compact = " ".join(merged_words)
    compact_sentences = _split_sentences(compact)
    if compact_sentences:
        lines = compact_sentences
    else:
        lines = [compact]

    title = "# 60s Script (DE)"
    body = "\n".join(f"- {line}" for line in lines if line)
    return f"{title}\n\n{body}\n"


def _hookline_from_script(shorts_script: str) -> str:
    lines = [ln.strip("- ").strip() for ln in shorts_script.splitlines() if ln.strip().startswith("-")]
    if not lines:
        lines = ["Stop scrolling: Hier ist dein 60s Blueprint."]
    chosen = lines[:2]
    return "\n".join(chosen) + "\n"


def _captions_from_script(shorts_script: str) -> str:
    lines = [ln.strip("- ").strip() for ln in shorts_script.splitlines() if ln.strip().startswith("-")]
    if not lines:
        lines = ["Kurz, klar, umsetzbar."]
    blocks: list[str] = []
    start = datetime(2000, 1, 1, 0, 0, 0)
    step = timedelta(seconds=3)

    def ts(dt: datetime) -> str:
        return dt.strftime("%H:%M:%S,000")

    for idx, line in enumerate(lines, start=1):
        a = start + (idx - 1) * step
        b = start + idx * step
        blocks.append(f"{idx}\n{ts(a)} --> {ts(b)}\n{line}\n")
    return "\n".join(blocks).strip() + "\n"


def _title_from_run(run_dir: Path | None, niche: str) -> dict[str, str]:
    if run_dir is not None:
        titles = _read_json(run_dir / "titles.json", {})
        if isinstance(titles, dict) and isinstance(titles.get("titles"), list):
            row = [str(x).strip() for x in titles["titles"] if str(x).strip()]
            if row:
                return {"title": row[0][:100]}
    return {"title": f"{niche}: 60s Praxis-Shortcut"[:100]}


def _hashtags_from_run(run_dir: Path | None) -> str:
    if run_dir is not None:
        p = run_dir / "hashtags.txt"
        if p.exists():
            value = p.read_text(encoding="utf-8", errors="replace").strip()
            if value:
                return value + "\n"
    return "#Shorts\n#TikTok\n#Automatisierung\n#Produktivitaet\n"


def _copy_compliance_checklist(dest: Path) -> None:
    source = SHORTS_CHECKLIST if SHORTS_CHECKLIST.exists() else GENERAL_CHECKLIST
    if source.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        _append_compliance_log(
            "shorts_checklist_copied",
            {"source": str(source), "destination": str(dest)},
        )
        return
    fallback = (
        "# Shorts/TikTok Checklist (DE)\n\n"
        "1. Urheberrecht pruefen\n"
        "2. Werbung/Disclosure kennzeichnen\n"
        "3. Plattformregeln vor Upload pruefen\n"
    )
    _write_text(dest, fallback)
    _append_compliance_log(
        "shorts_checklist_fallback_used",
        {"destination": str(dest), "reason": "no_checklist_file"},
    )


def _manifest(pack_dir: Path, source: str, niche_slug: str, source_run: str) -> dict[str, Any]:
    files = []
    for file in sorted(pack_dir.rglob("*")):
        if not file.is_file():
            continue
        rel = file.relative_to(pack_dir).as_posix()
        files.append({"path": rel, "size": file.stat().st_size, "sha256": _sha256(file)})
    return {
        "created_at": _iso_now(),
        "niche_slug": niche_slug,
        "source": source,
        "source_run": source_run,
        "files": files,
    }


def _quality_check(pack_dir: Path) -> None:
    required = [
        "00_manifest/manifest.json",
        "01_script/script_60s_de.md",
        "02_hook/hookline.txt",
        "03_captions/captions.srt",
        "04_metadata/title.json",
        "04_metadata/hashtags.txt",
        "05_checklist/checklist_shorts_de.md",
    ]
    for rel in required:
        p = pack_dir / rel
        if (not p.exists()) or p.stat().st_size == 0:
            raise ValueError(f"Quality check failed: missing or empty {rel}")


def build_shorts_pack(input_run: str | None, script_text: str | None) -> dict[str, Any]:
    run_dir: Path | None = None
    source_mode = "script_text"
    if input_run or not (script_text and script_text.strip()):
        run_dir = _safe_run_dir(input_run)
        source_mode = "pipeline_run"

    source_script = _load_source_script(run_dir, script_text)
    standard = _read_json(STANDARD_FILE, {})
    max_words = int(standard.get("script_target_max_words", 160)) if isinstance(standard, dict) else 160

    niche = _niche_from_run(run_dir) if run_dir is not None else "general"
    niche_slug = _slugify(niche)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    pack_dir = (OUTPUT_ROOT / f"SHORTS-{stamp}_{niche_slug}").resolve(strict=False)

    if not _within(pack_dir, ROOT / "04_OUTPUT"):
        raise PermissionError("Output path escapes 04_OUTPUT")
    if pack_dir.exists():
        raise FileExistsError(f"Pack already exists: {pack_dir}")

    shorts_script = _build_shorts_script(source_script, max_words=max_words)
    hookline = _hookline_from_script(shorts_script)
    captions = _captions_from_script(shorts_script)
    title_payload = _title_from_run(run_dir, niche)
    hashtags = _hashtags_from_run(run_dir)

    _write_text(pack_dir / "01_script" / "script_60s_de.md", shorts_script)
    _write_text(pack_dir / "02_hook" / "hookline.txt", hookline)
    _write_text(pack_dir / "03_captions" / "captions.srt", captions)
    _write_text(pack_dir / "04_metadata" / "title.json", json.dumps(title_payload, ensure_ascii=True, indent=2) + "\n")
    _write_text(pack_dir / "04_metadata" / "hashtags.txt", hashtags)
    _copy_compliance_checklist(pack_dir / "05_checklist" / "checklist_shorts_de.md")

    manifest_payload = _manifest(
        pack_dir=pack_dir,
        source=source_mode,
        niche_slug=niche_slug,
        source_run=str(run_dir) if run_dir is not None else "",
    )
    _write_text(pack_dir / "00_manifest" / "manifest.json", json.dumps(manifest_payload, ensure_ascii=True, indent=2) + "\n")

    _quality_check(pack_dir)

    result = {
        "ok": True,
        "pack_dir": str(pack_dir),
        "source": source_mode,
        "input_run": str(run_dir) if run_dir is not None else "",
        "niche_slug": niche_slug,
    }
    _append_log("shorts_pack_created", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build VO3LK3R Shorts/TikTok publish pack")
    parser.add_argument("--input-run", default="", help="Path to RUN-* folder in pipeline_runs")
    parser.add_argument("--script-text", default="", help="Direct script text source")
    args = parser.parse_args()

    try:
        result = build_shorts_pack(
            input_run=args.input_run.strip() or None,
            script_text=args.script_text.strip() or None,
        )
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("shorts_pack_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
