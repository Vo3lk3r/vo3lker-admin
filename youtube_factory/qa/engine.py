from __future__ import annotations

import json
import re
from pathlib import Path

from moviepy.editor import VideoFileClip
from PIL import Image, ImageFilter

from youtube_factory.qa.loudness import analyze_wav

SCORE_WEIGHTS = {
    "lufs_ok": 20,
    "peak_ok": 10,
    "silence_ok": 5,
    "clipping_ok": 5,
    "captions_ok": 10,
    "caption_pacing_ok": 15,
    "duration_ok": 10,
    "hook_ok": 15,
    "thumbnail_ok": 10,
    "chapter_quality_ok": 10,
    "cta_ok": 10,
    "compliance_ok": 10,
    "speech_ok": 10,
    "video_tech_ok": 15,
    "editing_ok": 10,
}
MAX_QUALITY_SCORE = int(sum(SCORE_WEIGHTS.values()))
FAIL_REASON_CODE_MAP = {
    "lufs_ok": "AUDIO_LUFS_OUT_OF_RANGE",
    "peak_ok": "AUDIO_TRUE_PEAK_TOO_HIGH",
    "silence_ok": "AUDIO_SILENCE_RATIO_TOO_HIGH",
    "clipping_ok": "AUDIO_CLIPPING_DETECTED",
    "captions_ok": "CAPTION_FILE_MISSING_OR_EMPTY",
    "caption_pacing_ok": "CAPTION_PACING_TOO_FAST",
    "duration_ok": "VIDEO_AUDIO_DURATION_MISMATCH",
    "hook_ok": "SCRIPT_HOOK_WEAK",
    "thumbnail_ok": "IMG_THUMBNAIL_LOW_QUALITY",
    "chapter_quality_ok": "EDIT_CHAPTER_STRUCTURE_WEAK",
    "cta_ok": "CTA_COVERAGE_INCOMPLETE",
    "compliance_ok": "COMPLIANCE_RISKY_CLAIMS",
    "speech_ok": "SPEECH_READABILITY_LOW",
    "video_tech_ok": "VIDEO_TECHNICAL_INVALID",
    "editing_ok": "EDITING_RHYTHM_WEAK",
    "override_consistency_ok": "OVERRIDE_CONSISTENCY_FAILED",
}


def _to_seconds(ts: str) -> float:
    hms, ms = ts.split(",")
    h, m, s = [int(x) for x in hms.split(":")]
    return (h * 3600) + (m * 60) + s + (int(ms) / 1000.0)


def analyze_caption_pacing(srt_path: Path) -> dict[str, float | bool]:
    if not srt_path.exists():
        return {"segments": 0, "avg_cps": 0.0, "max_cps": 0.0, "max_segment_sec": 0.0, "pacing_ok": False}
    raw = srt_path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    cps_values: list[float] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        t1, t2 = [x.strip() for x in lines[1].split("-->")]
        start = _to_seconds(t1)
        end = _to_seconds(t2)
        duration = max(0.05, end - start)
        text = " ".join(lines[2:])
        cps_values.append(len(text) / duration)
    if not cps_values:
        return {"segments": 0, "avg_cps": 0.0, "max_cps": 0.0, "max_segment_sec": 0.0, "pacing_ok": False}
    avg_cps = sum(cps_values) / len(cps_values)
    max_cps = max(cps_values)
    max_segment_sec = 0.0
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        t1, t2 = [x.strip() for x in lines[1].split("-->")]
        start = _to_seconds(t1)
        end = _to_seconds(t2)
        max_segment_sec = max(max_segment_sec, max(0.05, end - start))
    pacing_ok = avg_cps <= 17.0 and max_cps <= 24.0
    return {
        "segments": len(cps_values),
        "avg_cps": avg_cps,
        "max_cps": max_cps,
        "max_segment_sec": max_segment_sec,
        "pacing_ok": pacing_ok,
    }


def analyze_hook(script_path: Path, style: str = "mystery_shock") -> dict[str, object]:
    if not script_path.exists():
        return {"hook_ok": False, "reason": "missing_script"}
    lines = [line.strip() for line in script_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return {"hook_ok": False, "reason": "empty_script"}
    first = lines[0]
    strong_terms = ["warum", "fakt", "schock", "unglaublich", "klar", "jetzt", "wahrheit", "frage", "?"]
    lower = first.lower()
    has_strong_term = any(term in lower for term in strong_terms)
    length_ok = 20 <= len(first) <= 120
    hook_score = 0
    if has_strong_term:
        hook_score += 70
    if length_ok:
        hook_score += 30
    min_score_by_style = {
        "tech_authority": 75,
        "mystery_shock": 70,
        "urban_impact": 70,
        "spiritual_deep": 68,
    }
    min_score = int(min_score_by_style.get(style, 70))
    hook_ok = hook_score >= min_score
    return {"hook_ok": hook_ok, "hook_score": hook_score, "first_line": first, "min_score": min_score}


def analyze_thumbnail(thumbnail_path: Path) -> dict[str, object]:
    if not thumbnail_path.exists():
        return {
            "thumbnail_ok": False,
            "score": 0.0,
            "contrast": 0.0,
            "focus_words_ok": False,
            "size_ok": False,
            "edge_density": 0.0,
        }
    img = Image.open(thumbnail_path).convert("L")
    width, height = img.size
    hist = img.histogram()
    total = max(1, sum(hist))
    mean = sum(i * c for i, c in enumerate(hist)) / total
    var = sum(((i - mean) ** 2) * c for i, c in enumerate(hist)) / total
    contrast = (var**0.5) / 255.0
    edges = img.filter(ImageFilter.FIND_EDGES)
    edge_hist = edges.histogram()
    edge_energy = sum(i * c for i, c in enumerate(edge_hist)) / max(1, sum(edge_hist))
    edge_density = min(1.0, edge_energy / 70.0)
    score = min(1.0, (0.7 * (contrast / 0.22)) + (0.3 * edge_density))
    size_ok = width >= 1280 and height >= 720
    thumbnail_ok = score >= 0.4 and size_ok
    return {
        "thumbnail_ok": thumbnail_ok,
        "score": score,
        "contrast": contrast,
        "focus_words_ok": True,
        "size_ok": size_ok,
        "edge_density": edge_density,
        "width": width,
        "height": height,
    }


def analyze_speech_text_quality(script_path: Path) -> dict[str, object]:
    if not script_path.exists():
        return {
            "speech_ok": False,
            "reason": "missing_script",
            "sentence_count": 0,
            "avg_words_per_sentence": 0.0,
            "long_sentence_ratio": 1.0,
            "filler_ratio": 1.0,
        }
    raw = script_path.read_text(encoding="utf-8", errors="ignore").strip()
    sentences = [s.strip() for s in re.split(r"[.!?]\s+", raw) if s.strip()]
    if not sentences:
        return {
            "speech_ok": False,
            "reason": "empty_script",
            "sentence_count": 0,
            "avg_words_per_sentence": 0.0,
            "long_sentence_ratio": 1.0,
            "filler_ratio": 1.0,
        }
    word_counts = [len(list(re.findall(r"\b[\wÄÖÜäöüß-]+\b", s))) for s in sentences]
    total_words = max(1, sum(word_counts))
    avg_words = float(total_words) / float(len(word_counts))
    long_sentence_ratio = float(sum(1 for c in word_counts if c > 18)) / float(len(word_counts))
    filler_terms = {"äh", "aeh", "ähm", "hm", "quasi", "irgendwie", "halt", "eigentlich", "sozusagen"}
    words = [w.lower() for w in re.findall(r"\b[\wÄÖÜäöüß-]+\b", raw)]
    filler_count = sum(1 for w in words if w in filler_terms)
    filler_ratio = float(filler_count) / float(max(1, len(words)))
    speech_ok = avg_words <= 16.0 and long_sentence_ratio <= 0.30 and filler_ratio <= 0.05
    return {
        "speech_ok": speech_ok,
        "sentence_count": len(sentences),
        "avg_words_per_sentence": avg_words,
        "long_sentence_ratio": long_sentence_ratio,
        "filler_ratio": filler_ratio,
    }


def analyze_video_technical(video16_path: Path, video9_path: Path, audio_duration: float) -> dict[str, object]:
    if not video16_path.exists() or not video9_path.exists():
        return {"video_tech_ok": False, "reason": "missing_video"}
    video16 = VideoFileClip(str(video16_path))
    video9 = VideoFileClip(str(video9_path))
    try:
        w16, h16 = int(video16.w), int(video16.h)
        w9, h9 = int(video9.w), int(video9.h)
        fps16 = float(video16.fps or 0.0)
        fps9 = float(video9.fps or 0.0)
        duration16 = float(video16.duration or 0.0)
        duration9 = float(video9.duration or 0.0)
    finally:
        video16.close()
        video9.close()
    resolution_ok = (w16, h16) == (1920, 1080) and (w9, h9) == (1080, 1920)
    fps_ok = 24.0 <= fps16 <= 60.0 and abs(fps16 - fps9) < 0.2
    duration_ok = abs(duration16 - audio_duration) < 1.0 and abs(duration9 - duration16) < 0.6
    video_tech_ok = resolution_ok and fps_ok and duration_ok
    return {
        "video_tech_ok": video_tech_ok,
        "resolution_ok": resolution_ok,
        "fps_ok": fps_ok,
        "duration_sync_ok": duration_ok,
        "video_16_size": [w16, h16],
        "video_9_size": [w9, h9],
        "video_16_fps": fps16,
        "video_9_fps": fps9,
        "video_16_duration": duration16,
        "video_9_duration": duration9,
        "audio_duration": float(audio_duration),
    }


def analyze_editing_rhythm(
    chapters: dict[str, object], pacing: dict[str, float | bool], audio_duration: float
) -> dict[str, object]:
    duration = max(0.1, float(audio_duration))
    chapter_count = int(chapters.get("count", 0) or 0)
    chapter_density = chapter_count / (duration / 60.0)
    segments = int(pacing.get("segments", 0) or 0)
    avg_caption_duration = duration / max(1, segments)
    max_caption_segment = float(pacing.get("max_segment_sec", 0.0) or 0.0)
    if duration < 30.0:
        min_density, max_density = 2.0, 60.0
        min_seg, max_seg = 0.6, 12.0
    elif duration < 60.0:
        min_density, max_density = 3.0, 35.0
        min_seg, max_seg = 0.6, 9.0
    else:
        min_density, max_density = 4.0, 24.0
        min_seg, max_seg = 0.6, 8.0
    dead_zone_ok = max_caption_segment <= 8.0 if max_caption_segment > 0.0 else True
    rhythm_ok = (
        min_density <= chapter_density <= max_density and min_seg <= avg_caption_duration <= max_seg and dead_zone_ok
    )
    return {
        "editing_ok": rhythm_ok,
        "chapter_density_per_min": chapter_density,
        "avg_caption_segment_sec": avg_caption_duration,
        "max_caption_segment_sec": max_caption_segment,
        "dead_zone_ok": dead_zone_ok,
        "chapter_density_limits": [min_density, max_density],
        "caption_segment_limits": [min_seg, max_seg],
    }


def analyze_chapters(chapters_path: Path) -> dict[str, object]:
    if not chapters_path.exists():
        return {"chapter_quality_ok": False, "unique_ratio": 0.0, "count": 0}
    data = json.loads(chapters_path.read_text(encoding="utf-8"))
    texts = [str(item.get("text", "")).strip().lower() for item in data if str(item.get("text", "")).strip()]
    if not texts:
        return {"chapter_quality_ok": False, "unique_ratio": 0.0, "count": 0}
    unique_ratio = len(set(texts)) / len(texts)
    chapter_quality_ok = len(texts) >= 4 and unique_ratio >= 0.75
    return {"chapter_quality_ok": chapter_quality_ok, "unique_ratio": unique_ratio, "count": len(texts)}


def analyze_cta_link_coverage(dist_dir: Path) -> dict[str, object]:
    metadata_path = dist_dir / "metadata.json"
    upload_links = dist_dir / "upload_kit" / "links.txt"
    conversion_links_count = 0
    has_description_cta = False
    if metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            conversion_links = metadata.get("conversion_links", []) if isinstance(metadata, dict) else []
            conversion_links_count = len([x for x in conversion_links if str(x).strip()])
            description = str(metadata.get("description", "")).lower()
            has_description_cta = ("cta:" in description) or ("komment" in description) or ("link" in description)
        except Exception:
            pass
    upload_links_count = 0
    if upload_links.exists():
        lines = [ln.strip() for ln in upload_links.read_text(encoding="utf-8").splitlines() if ln.strip()]
        upload_links_count = len(lines)
    cta_ok = conversion_links_count >= 1 and upload_links_count >= 1 and has_description_cta
    return {
        "cta_ok": cta_ok,
        "conversion_links_count": conversion_links_count,
        "upload_links_count": upload_links_count,
        "description_has_cta": has_description_cta,
    }


def analyze_compliance_text(script_path: Path, metadata_path: Path) -> dict[str, object]:
    risky_patterns = [
        r"\bgarantiert\b",
        r"\b100%\b",
        r"\bohne risiko\b",
        r"\bsicher reich\b",
        r"\bheilung\b",
        r"\bverdoppeln\b",
        r"\bsofort garantiert\b",
    ]
    text_parts: list[str] = []
    if script_path.exists():
        text_parts.append(script_path.read_text(encoding="utf-8", errors="ignore"))
    if metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if isinstance(metadata, dict):
                text_parts.append(str(metadata.get("description", "")))
                text_parts.extend([str(x) for x in metadata.get("title_suggestions", [])[:10]])
        except Exception:
            pass
    text = "\n".join(text_parts).lower()
    hits = []
    for pat in risky_patterns:
        if re.search(pat, text):
            hits.append(pat)
    compliance_ok = len(hits) == 0
    return {"compliance_ok": compliance_ok, "risk_hits": hits}


def _score_checks(checks: dict[str, bool]) -> int:
    return int(sum(SCORE_WEIGHTS[k] for k, v in checks.items() if v and k in SCORE_WEIGHTS))


def derive_fail_reason_codes(checks: dict[str, bool], missing_files: list[str]) -> list[str]:
    codes: list[str] = []
    if missing_files:
        codes.append("ARTIFACTS_MISSING")
    for check_name, ok in checks.items():
        if ok:
            continue
        code = FAIL_REASON_CODE_MAP.get(check_name)
        if code:
            codes.append(code)
    return sorted(set(codes))


def run_qa(
    dist_dir: Path,
    expected_files: list[str],
    *,
    script_path: Path | None = None,
    chapters_path: Path | None = None,
    style: str = "mystery_shock",
) -> tuple[bool, dict[str, object]]:
    missing = [name for name in expected_files if not (dist_dir / name).exists()]
    audio_stats = analyze_wav(dist_dir / "voice.wav")
    # Allow a small measurement epsilon to avoid false negatives near the exact boundary.
    lufs_ok = -15.1 <= float(audio_stats["estimated_lufs"]) <= -12.9
    peak_ok = float(audio_stats["true_peak_db"]) <= -1.0
    silence_ok = float(audio_stats.get("silence_ratio", 1.0)) <= 0.22
    clipping_ok = int(audio_stats.get("clipping_samples", 0)) == 0
    captions_ok = (dist_dir / "captions.srt").exists() and (dist_dir / "captions.srt").stat().st_size > 20
    pacing = analyze_caption_pacing(dist_dir / "captions.srt")
    style_max_cps = {
        "tech_authority": 22.0,
        "mystery_shock": 23.0,
        "urban_impact": 24.0,
        "spiritual_deep": 20.0,
    }
    style_avg_cps = {
        "tech_authority": 16.0,
        "mystery_shock": 17.0,
        "urban_impact": 17.5,
        "spiritual_deep": 15.0,
    }
    cps_max_limit = float(style_max_cps.get(style, 24.0))
    cps_avg_limit = float(style_avg_cps.get(style, 17.0))
    caption_pacing_ok = bool(pacing["avg_cps"] <= cps_avg_limit and pacing["max_cps"] <= cps_max_limit)
    hook = analyze_hook(script_path or (dist_dir / "script.txt"), style=style)
    thumb = analyze_thumbnail(dist_dir / "thumbnail.png")
    chapters = analyze_chapters(chapters_path or (dist_dir / "chapters.json"))
    speech = analyze_speech_text_quality(script_path or (dist_dir / "script.txt"))
    cta = analyze_cta_link_coverage(dist_dir)
    compliance = analyze_compliance_text(script_path or (dist_dir / "script.txt"), dist_dir / "metadata.json")
    video_tech = analyze_video_technical(
        dist_dir / "video_16x9.mp4",
        dist_dir / "video_9x16.mp4",
        float(audio_stats["duration_sec"]),
    )
    duration_delta = abs(float(video_tech.get("video_16_duration", 0.0)) - float(audio_stats["duration_sec"]))
    duration_ok = bool(video_tech.get("duration_sync_ok", False))
    editing = analyze_editing_rhythm(chapters, pacing, float(audio_stats["duration_sec"]))
    checks = {
        "lufs_ok": lufs_ok,
        "peak_ok": peak_ok,
        "silence_ok": silence_ok,
        "clipping_ok": clipping_ok,
        "captions_ok": captions_ok,
        "caption_pacing_ok": caption_pacing_ok,
        "duration_ok": duration_ok,
        "hook_ok": bool(hook["hook_ok"]),
        "thumbnail_ok": bool(thumb["thumbnail_ok"]),
        "chapter_quality_ok": bool(chapters["chapter_quality_ok"]),
        "cta_ok": bool(cta["cta_ok"]),
        "compliance_ok": bool(compliance["compliance_ok"]),
        "speech_ok": bool(speech["speech_ok"]),
        "video_tech_ok": bool(video_tech["video_tech_ok"]),
        "editing_ok": bool(editing["editing_ok"]),
    }
    quality_score = _score_checks(checks)
    hard_checks = {
        "lufs_ok",
        "peak_ok",
        "captions_ok",
        "caption_pacing_ok",
        "duration_ok",
        "hook_ok",
        "thumbnail_ok",
        "chapter_quality_ok",
        "cta_ok",
        "compliance_ok",
        "silence_ok",
        "clipping_ok",
        "speech_ok",
        "video_tech_ok",
        "editing_ok",
    }
    passed = not missing and quality_score >= 115 and all(checks[k] for k in hard_checks)
    failed_checks = sorted([k for k, v in checks.items() if not v])
    fail_reason_codes = derive_fail_reason_codes(checks, missing)
    gate_v2_blockers = [
        k
        for k in ("hook_ok", "thumbnail_ok", "lufs_ok", "cta_ok", "compliance_ok", "speech_ok", "video_tech_ok")
        if not checks[k]
    ]
    metrics = {
        "missing_files": missing,
        "audio": audio_stats,
        "captions": pacing,
        "hook": hook,
        "thumbnail": thumb,
        "chapters": chapters,
        "speech": speech,
        "video_technical": video_tech,
        "editing": editing,
        "cta": cta,
        "compliance": compliance,
        "checks": checks,
        "quality_score": quality_score,
        "duration_delta_sec": duration_delta,
        "style": style,
        "caption_limits": {"avg_cps_max": cps_avg_limit, "max_cps_max": cps_max_limit},
        "quality_gate_v2": {
            "hard_blockers": [
                "hook_ok",
                "thumbnail_ok",
                "lufs_ok",
                "cta_ok",
                "compliance_ok",
                "speech_ok",
                "video_tech_ok",
            ],
            "failed_blockers": gate_v2_blockers,
            "passed": len(gate_v2_blockers) == 0,
        },
        "quality_gate_v3": {
            "policy_version": 3,
            "min_quality_score": 115,
            "max_quality_score": MAX_QUALITY_SCORE,
            "gate_priority": [
                "compliance_ok",
                "clipping_ok",
                "peak_ok",
                "lufs_ok",
                "speech_ok",
                "caption_pacing_ok",
                "hook_ok",
                "editing_ok",
                "video_tech_ok",
                "cta_ok",
            ],
            "hard_blockers": sorted(hard_checks),
            "failed_checks": failed_checks,
            "fail_reason_codes": fail_reason_codes,
            "passed": bool(passed),
        },
    }
    return passed, metrics


def write_qa_report(path: Path, passed: bool, metrics: dict[str, object]) -> None:
    status = "PASS" if passed else "FAIL"
    lines = [
        "# QA Report",
        "",
        f"- Status: **{status}**",
        f"- Quality Score: {metrics['quality_score']}/{MAX_QUALITY_SCORE}",
        "- Gate: PASS requires Quality Score >= 115 and all hard checks true",
        f"- Loudness Method: {metrics['audio'].get('method', 'unknown')}",
        f"- Estimated LUFS: {metrics['audio']['estimated_lufs']:.2f}",
        f"- True Peak dB: {metrics['audio']['true_peak_db']:.2f}",
        f"- Silence Ratio: {metrics['audio'].get('silence_ratio', 0.0):.3f}",
        f"- Clipping Samples: {metrics['audio'].get('clipping_samples', 0)}",
        f"- Caption Avg CPS: {metrics['captions']['avg_cps']:.2f}",
        f"- Caption Max CPS: {metrics['captions']['max_cps']:.2f}",
        f"- Hook Score: {metrics['hook'].get('hook_score', 0)}",
        f"- Thumbnail Contrast Score: {metrics['thumbnail']['score']:.2f}",
        f"- Thumbnail Edge Density: {metrics['thumbnail'].get('edge_density', 0.0):.2f}",
        f"- Speech OK: {metrics['speech'].get('speech_ok', False)} (avg words/sentence={metrics['speech'].get('avg_words_per_sentence', 0.0):.2f})",
        f"- Video Technical OK: {metrics['video_technical'].get('video_tech_ok', False)}",
        f"- Editing Rhythm OK: {metrics['editing'].get('editing_ok', False)}",
        f"- No Dead Zone OK: {metrics['editing'].get('dead_zone_ok', True)}",
        f"- Chapter Unique Ratio: {metrics['chapters']['unique_ratio']:.2f}",
        f"- CTA Coverage OK: {metrics['cta'].get('cta_ok', False)}",
        f"- Compliance OK: {metrics['compliance'].get('compliance_ok', False)}",
        f"- Duration delta (audio vs 16:9): {metrics['duration_delta_sec']:.2f}s",
        f"- Gate v2 failed blockers: {metrics.get('quality_gate_v2', {}).get('failed_blockers', [])}",
        f"- Gate v3 failed checks: {metrics.get('quality_gate_v3', {}).get('failed_checks', [])}",
        f"- Gate v3 fail reason codes: {metrics.get('quality_gate_v3', {}).get('fail_reason_codes', [])}",
        f"- Checks: {metrics['checks']}",
        f"- Missing files: {metrics['missing_files']}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
