from __future__ import annotations

import json
import os
import wave
from pathlib import Path


def _normalize_segments(segments: list[dict[str, object]], total_duration_sec: float) -> list[dict[str, float | str]]:
    out: list[dict[str, float | str]] = []
    cursor = 0.0
    total = max(0.1, float(total_duration_sec))
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        start = float(seg.get("start", cursor) or cursor)
        end = float(seg.get("end", start + 0.2) or (start + 0.2))
        start = max(0.0, min(start, total))
        end = max(start + 0.05, min(end, total))
        out.append({"start": start, "end": end, "text": text})
        cursor = end
    if not out:
        return out
    out[0]["start"] = 0.0
    out[-1]["end"] = total
    for idx in range(1, len(out)):
        prev_end = float(out[idx - 1]["end"])
        cur_start = float(out[idx]["start"])
        if cur_start < prev_end:
            out[idx]["start"] = prev_end
        if float(out[idx]["end"]) <= float(out[idx]["start"]):
            out[idx]["end"] = min(total, float(out[idx]["start"]) + 0.2)
    merged: list[dict[str, float | str]] = []
    min_seg_sec = 0.85
    for seg in out:
        if not merged:
            merged.append(seg)
            continue
        dur = float(seg["end"]) - float(seg["start"])
        prev = merged[-1]
        prev_dur = float(prev["end"]) - float(prev["start"])
        if dur < min_seg_sec or prev_dur < min_seg_sec:
            prev["end"] = float(seg["end"])
            prev["text"] = (str(prev["text"]).strip() + " " + str(seg["text"]).strip()).strip()
        else:
            merged.append(seg)
    if merged:
        merged[0]["start"] = 0.0
        merged[-1]["end"] = total
    return _split_long_segments(merged, total_duration_sec=total, max_seg_sec=8.0)


def _split_long_segments(
    segments: list[dict[str, float | str]], total_duration_sec: float, max_seg_sec: float = 8.0
) -> list[dict[str, float | str]]:
    out: list[dict[str, float | str]] = []
    total = max(0.1, float(total_duration_sec))
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        start = float(seg.get("start", 0.0) or 0.0)
        end = float(seg.get("end", start + 0.2) or (start + 0.2))
        dur = max(0.05, end - start)
        if dur <= max_seg_sec:
            out.append({"start": start, "end": end, "text": text})
            continue
        pieces = max(2, int(dur // max_seg_sec) + (1 if (dur % max_seg_sec) > 0.1 else 0))
        words = text.split()
        if pieces < 2:
            pieces = 2
        text_parts: list[str] = []
        if len(words) >= pieces:
            for idx in range(pieces):
                w0 = int(round((len(words) * idx) / pieces))
                w1 = int(round((len(words) * (idx + 1)) / pieces))
                part_text = " ".join(words[w0:w1]).strip()
                if part_text:
                    text_parts.append(part_text)
        else:
            chunk = max(1, int(len(text) / pieces))
            for idx in range(pieces):
                c0 = idx * chunk
                c1 = len(text) if idx == pieces - 1 else min(len(text), (idx + 1) * chunk)
                part_text = text[c0:c1].strip()
                if part_text:
                    text_parts.append(part_text)
        if len(text_parts) < 2:
            out.append({"start": start, "end": end, "text": text})
            continue
        for idx, part_text in enumerate(text_parts):
            s = start + (dur * idx / len(text_parts))
            e = start + (dur * (idx + 1) / len(text_parts))
            out.append({"start": s, "end": e, "text": part_text})
    if out:
        out[0]["start"] = 0.0
        out[-1]["end"] = total
    return out


def _stt_is_low_quality(segments: list[dict[str, float | str]], transcript_text: str, total_duration_sec: float) -> bool:
    text = (transcript_text or "").strip()
    if not text:
        return True
    if len(segments) < 4 and float(total_duration_sec) >= 30.0:
        return True
    letters = sum(1 for ch in text if ch.isalpha())
    if letters < 12:
        return True
    avg_chars = len(text) / max(1, len(segments))
    if avg_chars < 5.0:
        return True
    return False


def _fallback_script_segments(script: str, total_duration_sec: float) -> list[dict[str, float | str]]:
    from youtube_factory.captions.engine import split_caption_phrases

    lines = split_caption_phrases(script, max_words=6, max_chars=34)
    if not lines:
        lines = ["Kein Inhalt."]
    total = max(0.1, float(total_duration_sec))
    weights = [max(1, len(line)) for line in lines]
    total_weight = sum(weights)
    cursor = 0.0
    out: list[dict[str, float | str]] = []
    for idx, line in enumerate(lines):
        dur = total * (weights[idx] / total_weight)
        end = total if idx == len(lines) - 1 else min(total, cursor + dur)
        out.append({"start": cursor, "end": end, "text": line})
        cursor = end
    if out:
        out[0]["start"] = 0.0
        out[-1]["end"] = total
    return _split_long_segments(out, total_duration_sec=total, max_seg_sec=6.5)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _detect_vosk_model_path() -> str:
    configured = (os.environ.get("VOSK_MODEL_PATH") or "").strip()
    if configured and Path(configured).exists():
        return configured
    models_dir = _repo_root() / "models"
    if not models_dir.exists():
        return ""
    candidates = [p for p in models_dir.iterdir() if p.is_dir() and p.name.lower().startswith("vosk-model")]
    if not candidates:
        return ""
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return str(candidates[0])


def _try_whisper(audio_path: Path) -> tuple[list[dict[str, float | str]], str | None]:
    model_path = (os.environ.get("VO3LK3R_WHISPER_MODEL_PATH") or "").strip()
    model_name = (os.environ.get("VO3LK3R_WHISPER_MODEL") or "").strip()
    model_ref: str | None = None
    if model_path and Path(model_path).exists():
        model_ref = model_path
    elif model_name:
        model_ref = model_name
    if not model_ref:
        return [], "whisper_model_missing"
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except Exception:
        return [], "faster_whisper_not_installed"
    try:
        model = WhisperModel(model_ref, device="cpu", compute_type="int8")
        raw_segments, _ = model.transcribe(str(audio_path), language="de", vad_filter=True)
        segments: list[dict[str, float | str]] = []
        for seg in raw_segments:
            text = str(getattr(seg, "text", "")).strip()
            if not text:
                continue
            segments.append(
                {
                    "start": float(getattr(seg, "start", 0.0) or 0.0),
                    "end": float(getattr(seg, "end", 0.0) or 0.0),
                    "text": text,
                }
            )
        return segments, None
    except Exception as exc:
        return [], f"whisper_error:{exc.__class__.__name__}"


def _try_vosk(audio_path: Path) -> tuple[list[dict[str, float | str]], str | None]:
    model_path = _detect_vosk_model_path()
    if not model_path or not Path(model_path).exists():
        return [], "vosk_model_missing"
    try:
        import vosk  # type: ignore
    except Exception:
        return [], "vosk_not_installed"
    try:
        with wave.open(str(audio_path), "rb") as wf:
            rec = vosk.KaldiRecognizer(vosk.Model(model_path), wf.getframerate())
            rec.SetWords(True)
            chunks: list[dict[str, object]] = []
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                if rec.AcceptWaveform(data):
                    chunks.append(json.loads(rec.Result()))
            chunks.append(json.loads(rec.FinalResult()))
        segments: list[dict[str, float | str]] = []
        for chunk in chunks:
            words = chunk.get("result", []) if isinstance(chunk, dict) else []
            if not words:
                continue
            start = float(words[0].get("start", 0.0))
            end = float(words[-1].get("end", start + 0.2))
            text = str(chunk.get("text", "")).strip()
            if text:
                segments.append({"start": start, "end": end, "text": text})
        return segments, None
    except Exception as exc:
        return [], f"vosk_error:{exc.__class__.__name__}"


def transcribe_audio(
    audio_path: Path,
    script_hint: str,
    total_duration_sec: float,
    provider: str = "auto",
) -> dict[str, object]:
    provider = (provider or "auto").strip().lower()
    if provider == "auto":
        provider_order = ["whisper", "vosk"]
    elif provider == "whisper":
        provider_order = ["whisper", "vosk"]
    elif provider == "vosk":
        provider_order = ["vosk", "whisper"]
    else:
        provider_order = []
    errors: list[str] = []
    for p in provider_order:
        if p == "whisper":
            segments, err = _try_whisper(audio_path)
        else:
            segments, err = _try_vosk(audio_path)
        if segments:
            normalized = _normalize_segments(segments, total_duration_sec)
            text = " ".join(str(s["text"]).strip() for s in normalized).strip()
            if normalized and text:
                if _stt_is_low_quality(normalized, text, total_duration_sec):
                    errors.append(f"{p}:stt_low_quality")
                    continue
                return {
                    "provider": p,
                    "mode": "stt",
                    "segments": normalized,
                    "transcript_text": text,
                    "used_fallback": False,
                    "errors": errors,
                }
        if err:
            errors.append(f"{p}:{err}")
        elif not segments:
            errors.append(f"{p}:no_segments")
    fallback_segments = _fallback_script_segments(script_hint, total_duration_sec)
    fallback_text = " ".join(str(s.get("text", "")).strip() for s in fallback_segments).strip() or script_hint.strip()
    return {
        "provider": "none",
        "mode": "fallback_script_timing",
        "segments": fallback_segments,
        "transcript_text": fallback_text,
        "used_fallback": True,
        "errors": errors,
    }


def write_transcript(path: Path, transcript_text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((transcript_text or "").strip() + "\n", encoding="utf-8")
