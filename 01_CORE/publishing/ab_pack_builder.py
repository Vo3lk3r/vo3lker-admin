from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RULES_FILE = ROOT / "01_CORE" / "publishing" / "ab_rules.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "ab_pack.log"
AB_ROOT = ROOT / "04_OUTPUT" / "publish_packs" / "ab_tests"
PUBLISH_ROOT = ROOT / "04_OUTPUT" / "publish_packs"
PIPELINE_ROOT = ROOT / "04_OUTPUT" / "pipeline_runs"


def _iso_now() -> str:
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


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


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
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:48] if value else "topic"


def _extract_topic(name: str) -> str:
    if "_" in name:
        return name.split("_", 1)[1]
    return name


def _first_sentence(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text.replace("\r", " ").replace("\n", " ")).strip()
    if not cleaned:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return parts[0].strip() if parts else cleaned


def _latest_input() -> Path:
    candidates: list[Path] = []
    if PUBLISH_ROOT.exists():
        for p in PUBLISH_ROOT.iterdir():
            if p.is_dir() and p.name.startswith("PACK-"):
                candidates.append(p)
    if PIPELINE_ROOT.exists():
        for p in PIPELINE_ROOT.iterdir():
            if p.is_dir() and p.name.startswith("RUN-"):
                candidates.append(p)
    if not candidates:
        raise FileNotFoundError("No PACK-* or RUN-* input found")
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def _load_source(input_dir: Path) -> dict[str, Any]:
    source_type = "publish_pack"
    script = ""
    title = ""
    hook = ""
    hashtags = "#Automatisierung\n#Workflow\n"
    topic = _slugify(_extract_topic(input_dir.name))

    if (input_dir / "01_script" / "script_de.md").exists() or (input_dir / "02_metadata" / "titles.json").exists():
        script_path = input_dir / "01_script" / "script_de.md"
        if script_path.exists():
            script = script_path.read_text(encoding="utf-8", errors="replace").strip()

        title_json = _read_json(input_dir / "02_metadata" / "title.json", {})
        titles_json = _read_json(input_dir / "02_metadata" / "titles.json", {})
        if isinstance(title_json, dict) and str(title_json.get("title", "")).strip():
            title = str(title_json.get("title", "")).strip()
        elif isinstance(titles_json, dict) and isinstance(titles_json.get("titles"), list):
            first = [str(x).strip() for x in titles_json["titles"] if str(x).strip()]
            if first:
                title = first[0]

        hook_path = input_dir / "02_hook" / "hookline.txt"
        if hook_path.exists():
            hook = hook_path.read_text(encoding="utf-8", errors="replace").splitlines()[0].strip()

        tags_path = input_dir / "02_metadata" / "hashtags.txt"
        if tags_path.exists():
            val = tags_path.read_text(encoding="utf-8", errors="replace").strip()
            if val:
                hashtags = val + "\n"

    elif (input_dir / "script_de.md").exists() or (input_dir / "titles.json").exists():
        source_type = "pipeline_run"
        script = (input_dir / "script_de.md").read_text(encoding="utf-8", errors="replace").strip() if (input_dir / "script_de.md").exists() else ""
        titles_json = _read_json(input_dir / "titles.json", {})
        if isinstance(titles_json, dict) and isinstance(titles_json.get("titles"), list):
            first = [str(x).strip() for x in titles_json["titles"] if str(x).strip()]
            if first:
                title = first[0]
        tags_path = input_dir / "hashtags.txt"
        if tags_path.exists():
            val = tags_path.read_text(encoding="utf-8", errors="replace").strip()
            if val:
                hashtags = val + "\n"

        research = _read_json(input_dir / "research.json", {})
        if isinstance(research, dict):
            topic = _slugify(str(research.get("niche", topic)))
    else:
        raise ValueError("Input is neither publish pack nor pipeline run")

    if not hook:
        hook = _first_sentence(script)
    if not title:
        title = f"{topic}: Klarer Workflow fuer bessere Ergebnisse"
    if not script:
        script = "Keine Scriptquelle gefunden. Bitte Input pruefen."

    return {
        "source_type": source_type,
        "topic": topic,
        "script": script,
        "title": title,
        "hook": hook,
        "hashtags": hashtags,
    }


def _build_variant_b(title_a: str, hook_a: str, rules: dict[str, Any]) -> tuple[str, str]:
    section = rules.get("variant_b", {}) if isinstance(rules, dict) else {}
    prefixes = section.get("title_prefixes", []) if isinstance(section, dict) else []
    suffixes = section.get("title_suffixes", []) if isinstance(section, dict) else []
    hook_prefixes = section.get("hook_prefixes", []) if isinstance(section, dict) else []
    hook_cta = str(section.get("hook_cta", "")) if isinstance(section, dict) else ""

    pre = str(prefixes[0]).strip() if prefixes else "Statt Chaos:"
    suf = str(suffixes[0]).strip() if suffixes else "in 3 Schritten"
    hpre = str(hook_prefixes[0]).strip() if hook_prefixes else "Kurz und direkt:"

    title_core = title_a.strip().rstrip(".!?")
    title_b = f"{pre} {title_core} {suf}".strip()
    hook_core = hook_a.strip().rstrip(".!?")
    hook_b = f"{hpre} {hook_core}. {hook_cta}".strip()

    return title_b[:120], hook_b[:220]


def _quality_check(base: Path) -> None:
    required = [
        base / "variant_A" / "script.md",
        base / "variant_A" / "title.json",
        base / "variant_A" / "hook.txt",
        base / "variant_A" / "hashtags.txt",
        base / "variant_B" / "script.md",
        base / "variant_B" / "title.json",
        base / "variant_B" / "hook.txt",
        base / "variant_B" / "hashtags.txt",
        base / "manifest.json",
    ]
    for file in required:
        if not file.exists() or file.stat().st_size == 0:
            raise ValueError(f"quality_check_failed: missing or empty {file}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_ab_pack(input_path: str | None = None) -> dict[str, Any]:
    source = Path(input_path).resolve(strict=False) if input_path else _latest_input()
    if not source.exists() or not source.is_dir():
        raise FileNotFoundError(f"input folder not found: {source}")
    if not _within(source, ROOT):
        raise PermissionError("input folder outside sandbox")

    src = _load_source(source)
    rules = _read_json(RULES_FILE, {})

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    ab_test_id = f"AB-{stamp}_{src['topic']}"
    ab_dir = (AB_ROOT / ab_test_id).resolve(strict=False)

    if not _within(ab_dir, AB_ROOT):
        raise PermissionError("output folder outside ab root")
    if ab_dir.exists():
        raise FileExistsError(f"ab output already exists: {ab_dir}")

    title_a = src["title"].strip()
    hook_a = src["hook"].strip() or _first_sentence(src["script"])
    title_b, hook_b = _build_variant_b(title_a, hook_a, rules)

    script_body = src["script"].strip() + "\n"
    hashtags = src["hashtags"].strip() + "\n"

    _write_text(ab_dir / "variant_A" / "script.md", script_body)
    _write_json(ab_dir / "variant_A" / "title.json", {"title": title_a, "variant": "A"})
    _write_text(ab_dir / "variant_A" / "hook.txt", hook_a + "\n")
    _write_text(ab_dir / "variant_A" / "hashtags.txt", hashtags)
    _write_text(
        ab_dir / "variant_A" / "checklist_de.md",
        "# A/B Checklist (DE)\n\n1. Hook klar\n2. Titel konsistent\n3. Hashtags relevant\n",
    )

    _write_text(ab_dir / "variant_B" / "script.md", script_body)
    _write_json(ab_dir / "variant_B" / "title.json", {"title": title_b, "variant": "B", "change": "title_style_contrast"})
    _write_text(ab_dir / "variant_B" / "hook.txt", hook_b + "\n")
    _write_text(ab_dir / "variant_B" / "hashtags.txt", hashtags)
    _write_text(
        ab_dir / "variant_B" / "checklist_de.md",
        "# A/B Checklist (DE)\n\n1. Hook klar\n2. Titel konsistent\n3. Hashtags relevant\n",
    )

    files_rows: list[dict[str, Any]] = []
    for file in sorted(ab_dir.rglob("*")):
        if not file.is_file():
            continue
        rel = file.relative_to(ab_dir).as_posix()
        files_rows.append({"path": rel, "size": file.stat().st_size, "sha256": _sha256_file(file)})

    manifest = {
        "ab_test_id": ab_test_id,
        "created_at": _iso_now(),
        "variants": ["A", "B"],
        "source": str(source),
        "source_type": src["source_type"],
        "topic": src["topic"],
        "files": files_rows,
    }
    _write_json(ab_dir / "manifest.json", manifest)

    _quality_check(ab_dir)

    result = {
        "ok": True,
        "ab_test_id": ab_test_id,
        "output_dir": str(ab_dir),
        "source": str(source),
    }
    _append_log("ab_pack_created", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build A/B publish pack variants")
    parser.add_argument("--input", default="", help="Path to publish pack or pipeline run folder")
    args = parser.parse_args()

    try:
        result = build_ab_pack(args.input.strip() or None)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("ab_pack_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
