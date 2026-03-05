from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
STYLES_FILE = ROOT / "01_CORE" / "writing" / "caption_styles.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "captions"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "caption_styler.log"


def _now_iso() -> str:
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
        handle.write(json.dumps({"time": _now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _sanitize_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text.replace("\r", " ").replace("\n", " ")).strip()
    # keep german letters and common punctuation
    cleaned = re.sub(r"[^A-Za-z0-9 .,!?\-:;()äöüÄÖÜß]+", "", cleaned)
    return cleaned


def _split_sentences(text: str) -> list[str]:
    cleaned = _sanitize_text(text)
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [p.strip() for p in parts if p.strip()]


def _chunk_words(words: list[str], chunk_size: int) -> list[str]:
    chunks: list[str] = []
    i = 0
    while i < len(words):
        chunk = words[i:i + chunk_size]
        chunks.append(" ".join(chunk).strip())
        i += chunk_size
    return chunks


def _apply_style(line: str, emphasis_words: list[str], emoji_enabled: bool, emoji_pool: list[str], idx: int) -> str:
    words = line.split()
    out: list[str] = []
    emphasis_set = {w.lower() for w in emphasis_words}
    for w in words:
        plain = re.sub(r"[^A-Za-z0-9äöüÄÖÜß]+", "", w).lower()
        if plain in emphasis_set:
            out.append(w.upper())
        else:
            out.append(w)
    styled = " ".join(out)
    if emoji_enabled and emoji_pool:
        styled = f"{styled} {emoji_pool[idx % len(emoji_pool)]}".strip()
    return styled


def _format_ts(dt: datetime) -> str:
    return dt.strftime("%H:%M:%S,000")


def generate_captions(script_text: str) -> dict[str, Any]:
    text = str(script_text or "").strip()
    if not text:
        raise ValueError("script text is required")

    styles = _read_json(STYLES_FILE, {})
    if not isinstance(styles, dict):
        styles = {}
    max_words = int(styles.get("max_words_per_caption", 8))
    sec_step = int(styles.get("seconds_per_caption", 2))
    emphasis_words = [str(x).strip() for x in styles.get("emphasis_words", []) if str(x).strip()]
    emoji_enabled = bool(styles.get("emoji_enabled", False))
    emoji_pool = [str(x).strip() for x in styles.get("emoji_pool", []) if str(x).strip()]

    if max_words < 1:
        max_words = 8
    if sec_step < 1:
        sec_step = 2

    segments: list[str] = []
    for sentence in _split_sentences(text):
        words = sentence.split()
        segments.extend(_chunk_words(words, max_words))

    # fallback if punctuation split yields empty
    if not segments:
        segments = _chunk_words(_sanitize_text(text).split(), max_words)

    # enforce max words and non-empty lines
    clean_segments: list[str] = []
    for seg in segments:
        words = [w for w in seg.split() if w]
        if not words:
            continue
        if len(words) > max_words:
            words = words[:max_words]
        styled = _apply_style(" ".join(words), emphasis_words, emoji_enabled, emoji_pool, len(clean_segments))
        safe_line = _sanitize_text(styled)
        if safe_line:
            clean_segments.append(safe_line)

    if not clean_segments:
        raise ValueError("unable to produce caption segments")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    out_dir = (OUTPUT_ROOT / f"CAPTIONS-{stamp}").resolve(strict=False)
    if not _within(out_dir, OUTPUT_ROOT):
        raise PermissionError("output path outside 04_OUTPUT\\captions")
    if out_dir.exists():
        raise FileExistsError(f"output already exists: {out_dir}")

    blocks: list[str] = []
    start = datetime(2000, 1, 1, 0, 0, 0)
    step = timedelta(seconds=sec_step)
    for idx, line in enumerate(clean_segments, start=1):
        a = start + (idx - 1) * step
        b = start + idx * step
        blocks.append(f"{idx}\n{_format_ts(a)} --> {_format_ts(b)}\n{line}\n")
    srt = "\n".join(blocks).strip() + "\n"

    out_file = out_dir / "captions.srt"
    _write_text(out_file, srt)

    result = {
        "ok": True,
        "output_dir": str(out_dir),
        "output_file": str(out_file),
        "captions": len(clean_segments),
        "max_words_per_caption": max_words,
    }
    _append_log("captions_generated", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate styled SRT captions from script text")
    parser.add_argument("--script-text", required=True, help="Input script text")
    args = parser.parse_args()

    try:
        result = generate_captions(args.script_text)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _append_log("captions_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
