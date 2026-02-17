from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import moviepy

from youtube_factory.captions.engine import build_caption_segments, write_srt
from youtube_factory.editing.engine import render_vertical_from_horizontal, render_video_from_timeline
from youtube_factory.packaging.engine import (
    build_governor_sections,
    build_metadata,
    normalize_video_brief,
    render_governor_output,
    write_metadata,
    write_upload_kit,
)
from youtube_factory.qa.engine import analyze_thumbnail, run_qa, write_qa_report
from youtube_factory.script.engine import generate_script, write_script_and_chapters
from youtube_factory.styles import STYLE_PROFILES
from youtube_factory.transcription.engine import transcribe_audio, write_transcript
from youtube_factory.tts.engine import SUPPORTED_TTS_PROVIDERS, synthesize_voice
from youtube_factory.utils.assets import ensure_asset_tree
from youtube_factory.utils.manifest import write_run_manifest
from youtube_factory.visuals.engine import build_thumbnail_variants
from youtube_factory.visuals.timeline import build_timeline

FINAL_CUT_CHECKLIST = """# Final Cut Checklist

- [ ] Hook in first 3 seconds is clear and strong
- [ ] Voice sounds natural and intelligible
- [ ] Captions are readable on mobile
- [ ] Thumbnail headline and contrast are clear
- [ ] CTA in description + pinned comment is consistent
- [ ] No risky claims / policy violations
- [ ] Overall pacing feels professional
"""


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _read_topic(path: Path) -> str:
    if path.exists():
        raw = path.read_text(encoding="utf-8")
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        content = []
        for line in lines:
            normalized = line.lstrip("#").strip()
            if normalized.lower() in {"thema", "topic"}:
                continue
            if normalized.lower().startswith("thema:") or normalized.lower().startswith("topic:"):
                normalized = normalized.split(":", 1)[1].strip()
            if normalized:
                content.append(normalized)
        topic = " ".join(content).strip()
        return topic if topic else "Einfacher Produktivitaetsprozess fuer Selbststaendige"
    return "Einfacher Produktivitaetsprozess fuer Selbststaendige"


def _style_alias(style: str) -> str:
    alias_map = {
        "zinny_educational_clean": "tech_authority",
    }
    key = str(style or "").strip().lower()
    return alias_map.get(key, str(style or "").strip())


def _transcript_provider_strategy(requested: str) -> dict[str, str]:
    req = str(requested or "auto").strip().lower()
    if req == "auto":
        return {"mode": "policy_auto", "primary": "whisper", "fallback": "vosk", "requested": "auto"}
    if req == "whisper":
        return {"mode": "forced", "primary": "whisper", "fallback": "vosk", "requested": "whisper"}
    if req == "vosk":
        return {"mode": "forced", "primary": "vosk", "fallback": "none", "requested": "vosk"}
    return {"mode": "forced", "primary": "none", "fallback": "none", "requested": "none"}


def _load_video_brief(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _log_step(
    log_dir: Path, run_id: str, step: str, status: str, started_at: float, extra: dict[str, object] | None = None
) -> None:
    payload = {
        "run_id": run_id,
        "step": step,
        "status": status,
        "duration_sec": round(time.time() - started_at, 3),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    if extra:
        payload["extra"] = extra
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"{run_id}_{step}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _evaluate_override_consistency(
    script: str,
    hook_prefix_override: str,
    thumbnail_variant_prefer: int,
    thumbnail_selection: dict[str, object],
) -> dict[str, object]:
    requested_hook = (hook_prefix_override or "").strip()
    first_line = (script.splitlines()[0].strip() if script.splitlines() else "").strip()
    hook_ok = True
    if requested_hook:
        hook_ok = first_line.lower().startswith(requested_hook.lower())

    requested_thumb = int(thumbnail_variant_prefer or 0)
    selected_thumb = int(thumbnail_selection.get("selected_variant", 0) or 0)
    thumb_ok = True
    if requested_thumb in {1, 2, 3}:
        thumb_ok = selected_thumb == requested_thumb

    reasons: list[str] = []
    if not hook_ok:
        reasons.append("hook_prefix_override_not_applied")
    if not thumb_ok:
        reasons.append("thumbnail_variant_override_not_applied")

    return {
        "override_consistency_ok": bool(hook_ok and thumb_ok),
        "requested_hook_prefix": requested_hook,
        "script_first_line": first_line,
        "requested_thumbnail_variant": requested_thumb,
        "selected_thumbnail_variant": selected_thumb,
        "hook_override_ok": bool(hook_ok),
        "thumbnail_override_ok": bool(thumb_ok),
        "reasons": reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run faceless-first YouTube factory pipeline")
    parser.add_argument("--topic", type=str, default="input/topic.md", help="Path to topic markdown")
    parser.add_argument("--preset", type=str, default="storyteller", help="TTS preset")
    parser.add_argument(
        "--tts-provider",
        type=str,
        default="auto",
        choices=sorted(SUPPORTED_TTS_PROVIDERS),
        help="TTS provider: auto|offline_synth|pyttsx3",
    )
    parser.add_argument(
        "--style",
        type=str,
        default="mystery_shock",
        choices=sorted(STYLE_PROFILES.keys()),
        help="Content style profile",
    )
    parser.add_argument(
        "--hook-prefix-override",
        type=str,
        default="",
        help="Optional hook prefix override (used by bandit allocator)",
    )
    parser.add_argument(
        "--thumbnail-variant-prefer",
        type=int,
        default=0,
        help="Optional preferred thumbnail variant (1-3, 0=auto score)",
    )
    parser.add_argument(
        "--cta-copy-variant",
        type=str,
        default="A",
        choices=["A", "B", "a", "b"],
        help="A/B copy variant for description and pinned comment",
    )
    parser.add_argument("--no-music", action="store_true", help="Disable generated background music layer")
    parser.add_argument(
        "--transcript-provider",
        type=str,
        default="auto",
        choices=["auto", "whisper", "vosk", "none"],
        help="Transcription provider for voice.wav (auto with fallback).",
    )
    parser.add_argument(
        "--video-brief",
        type=str,
        default="",
        help="Optional JSON file for deterministic governor brief.",
    )
    parser.add_argument(
        "--emit-qa-manifest",
        action="store_true",
        help="Write qa_manifest.json from governor payload.",
    )
    args = parser.parse_args()

    started = time.time()
    root = _repo_root()
    ensure_asset_tree(root)

    topic_path = root / args.topic
    topic = _read_topic(topic_path)
    video_brief_path = root / args.video_brief if args.video_brief else None
    video_brief_raw: dict[str, object] = {}
    if video_brief_path:
        video_brief_raw = _load_video_brief(video_brief_path)
    normalized_brief = normalize_video_brief(
        video_brief_raw,
        topic_fallback=topic,
        style_fallback=args.style,
        tts_provider_fallback=args.tts_provider,
    )
    if bool(normalized_brief.get("hard_block", False)):
        print("hard_block=topic_missing")
        print("question=Welches Thema?")
        return 2
    topic = str(normalized_brief.get("topic_or_niche", topic)).strip() or topic
    effective_style = _style_alias(str(normalized_brief.get("style", args.style)))
    if effective_style not in STYLE_PROFILES:
        effective_style = args.style
    if effective_style not in STYLE_PROFILES:
        effective_style = "tech_authority"

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dist_dir = root / "dist" / run_id
    run_dir = root / "youtube_factory" / "runs" / run_id
    log_dir = root / "youtube_factory" / "logs"
    for p in (dist_dir, run_dir, log_dir):
        p.mkdir(parents=True, exist_ok=True)

    step_t = time.time()
    script, chapters = generate_script(
        topic,
        style=effective_style,
        hook_prefix_override=(args.hook_prefix_override or "").strip() or None,
    )
    script_path = dist_dir / "script.txt"
    chapters_path = run_dir / "chapters.json"
    write_script_and_chapters(script_path, chapters_path, script, chapters)
    _log_step(log_dir, run_id, "01_script", "ok", step_t, {"path": str(script_path)})

    step_t = time.time()
    voice_path = dist_dir / "voice.wav"
    tts_result = synthesize_voice(script, voice_path, preset=args.preset, provider=args.tts_provider)
    _log_step(
        log_dir,
        run_id,
        "02_tts",
        "ok",
        step_t,
        {"duration_sec": round(tts_result.duration_sec, 3), "provider": tts_result.provider},
    )

    step_t = time.time()
    style_caption_target_max_cps = {
        "tech_authority": 19.0,
        "mystery_shock": 20.0,
        "urban_impact": 20.5,
        "spiritual_deep": 18.5,
    }
    caption_target_max_cps = float(style_caption_target_max_cps.get(effective_style, 20.0))
    if args.transcript_provider == "none":
        transcribed = {
            "provider": "none",
            "mode": "fallback_script_timing",
            "segments": build_caption_segments(
                script, tts_result.duration_sec, min_segment_sec=0.85, target_max_cps=caption_target_max_cps
            ),
            "transcript_text": script,
            "used_fallback": True,
            "errors": [],
        }
    else:
        transcribed = transcribe_audio(
            voice_path,
            script_hint=script,
            total_duration_sec=tts_result.duration_sec,
            provider=args.transcript_provider,
        )
    caption_segments = list(transcribed.get("segments", []))
    if not caption_segments:
        caption_segments = build_caption_segments(
            script,
            tts_result.duration_sec,
            min_segment_sec=0.85,
            target_max_cps=caption_target_max_cps,
        )
    captions_path = dist_dir / "captions.srt"
    transcript_path = dist_dir / "transcript.txt"
    write_transcript(transcript_path, str(transcribed.get("transcript_text", script)))
    write_srt(captions_path, caption_segments)
    _log_step(
        log_dir,
        run_id,
        "03_captions",
        "ok",
        step_t,
        {
            "segments": len(caption_segments),
            "target_max_cps": caption_target_max_cps,
            "transcript_provider": str(transcribed.get("provider", "none")),
            "transcription_mode": str(transcribed.get("mode", "fallback_script_timing")),
            "used_fallback": bool(transcribed.get("used_fallback", True)),
            "transcription_errors": list(transcribed.get("errors", [])),
        },
    )

    step_t = time.time()
    lines = [line.strip() for line in script.splitlines() if line.strip()]
    timeline = build_timeline(lines, tts_result.duration_sec)
    video_16 = dist_dir / "video_16x9.mp4"
    video_9 = dist_dir / "video_9x16.mp4"
    duration_16 = render_video_from_timeline(
        timeline,
        voice_path,
        video_16,
        1920,
        1080,
        fps=30,
        style=effective_style,
        with_music=not args.no_music,
    )
    duration_9 = render_vertical_from_horizontal(video_16, video_9, 1080, 1920, fps=30)
    _log_step(
        log_dir,
        run_id,
        "04_render",
        "ok",
        step_t,
        {"duration_16": round(duration_16, 3), "duration_9": round(duration_9, 3)},
    )

    step_t = time.time()
    thumbnail_path = dist_dir / "thumbnail.png"
    thumb_result = build_thumbnail_variants(dist_dir, title=topic, style=effective_style, keep_candidates=True)
    preferred_variant = int(args.thumbnail_variant_prefer or 0)
    preferred_variant_for_consistency = preferred_variant
    if preferred_variant in {1, 2, 3}:
        for candidate in thumb_result.get("candidates", []):
            if int(candidate.get("variant", 0)) == preferred_variant:
                thumb_result["selected_variant"] = preferred_variant
                thumb_result["selected_path"] = str(candidate.get("path", thumb_result["selected_path"]))
                break

    candidate_qa: list[dict[str, object]] = []
    for candidate in thumb_result.get("candidates", []):
        candidate_path = Path(str(candidate.get("path", "")))
        metrics = analyze_thumbnail(candidate_path)
        entry = dict(candidate)
        entry["qa_score"] = float(metrics.get("score", 0.0))
        entry["qa_thumbnail_ok"] = bool(metrics.get("thumbnail_ok", False))
        candidate_qa.append(entry)

    # If a forced variant is too weak, auto-fallback to the best QA-safe candidate.
    if preferred_variant in {1, 2, 3} and candidate_qa:
        selected_variant = int(thumb_result.get("selected_variant", 0) or 0)
        selected_entry = next((c for c in candidate_qa if int(c.get("variant", 0)) == selected_variant), None)
        selected_ok = bool((selected_entry or {}).get("qa_thumbnail_ok", False))
        if not selected_ok:
            best_entry = sorted(candidate_qa, key=lambda c: float(c.get("qa_score", 0.0)), reverse=True)[0]
            thumb_result["selected_variant"] = int(best_entry.get("variant", selected_variant))
            thumb_result["selected_path"] = str(best_entry.get("path", thumb_result["selected_path"]))
            preferred_variant_for_consistency = int(thumb_result["selected_variant"])
            thumb_result["override_relaxed_due_quality"] = True
        else:
            thumb_result["override_relaxed_due_quality"] = False
    thumb_result["candidate_qa"] = candidate_qa

    Path(str(thumb_result["selected_path"])).replace(thumbnail_path)
    thumb_result["selected_path"] = str(thumbnail_path)
    _log_step(
        log_dir,
        run_id,
        "05_thumbnail",
        "ok",
        step_t,
        {"path": str(thumbnail_path), "selected_variant": thumb_result["selected_variant"]},
    )

    step_t = time.time()
    metadata = build_metadata(
        topic,
        caption_segments,
        style=effective_style,
        run_id=run_id,
        cta_copy_variant=args.cta_copy_variant,
    )
    metadata["thumbnail_selection"] = thumb_result
    upload_kit = write_upload_kit(dist_dir, metadata)
    metadata["upload_kit"] = upload_kit
    metadata_path = dist_dir / "metadata.json"
    write_metadata(metadata_path, metadata)
    _log_step(log_dir, run_id, "06_packaging", "ok", step_t, {"titles": len(metadata["title_suggestions"])})

    expected_files = [
        "video_16x9.mp4",
        "video_9x16.mp4",
        "voice.wav",
        "script.txt",
        "transcript.txt",
        "captions.srt",
        "thumbnail.png",
        "metadata.json",
    ]
    step_t = time.time()
    qa_passed, qa_metrics = run_qa(
        dist_dir,
        expected_files,
        script_path=script_path,
        chapters_path=chapters_path,
        style=effective_style,
    )
    override_consistency = _evaluate_override_consistency(
        script=script,
        hook_prefix_override=(args.hook_prefix_override or "").strip(),
        thumbnail_variant_prefer=preferred_variant_for_consistency,
        thumbnail_selection=thumb_result,
    )
    checks_block = qa_metrics.setdefault("checks", {})
    checks_block["override_consistency_ok"] = bool(override_consistency["override_consistency_ok"])
    qa_metrics["override_consistency"] = override_consistency
    if not override_consistency["override_consistency_ok"]:
        qa_passed = False

    qa_path = dist_dir / "QA_REPORT.md"
    write_qa_report(qa_path, qa_passed, qa_metrics)
    _log_step(log_dir, run_id, "07_qa", "ok" if qa_passed else "fail", step_t, {"qa_passed": qa_passed})

    governor_payload = build_governor_sections(
        {
            **video_brief_raw,
            "topic_or_niche": topic,
            "video_length": str(normalized_brief.get("video_length", "mid_3_8m")),
            "language": str(normalized_brief.get("language", "de")),
            "target_viewer": str(normalized_brief.get("target_viewer", "beginner-intermediate")),
            "goal": str(normalized_brief.get("goal", "educate")),
            "style": str(normalized_brief.get("style", effective_style)),
            "toolchain": normalized_brief.get("toolchain", {}),
            "constraints": normalized_brief.get("constraints", {}),
            "brand_preset": normalized_brief.get("brand_preset", {}),
        },
        qa_metrics=qa_metrics,
        include_qa_manifest=bool(args.emit_qa_manifest),
    )
    governor_md_path = dist_dir / "governor_output.md"
    governor_md_path.write_text(render_governor_output(governor_payload), encoding="utf-8")
    if args.emit_qa_manifest and governor_payload.get("qa_manifest"):
        qa_manifest_path = dist_dir / "qa_manifest.json"
        qa_manifest_path.write_text(
            json.dumps(governor_payload["qa_manifest"], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    checklist_path = dist_dir / "FINAL_CUT_CHECKLIST.md"
    approval_path = dist_dir / "FINAL_CUT_APPROVAL.json"
    if not checklist_path.exists():
        checklist_path.write_text(FINAL_CUT_CHECKLIST, encoding="utf-8")
    if not approval_path.exists():
        approval_path.write_text(
            json.dumps(
                {
                    "approved": False,
                    "reviewer": "",
                    "reviewed_at": "",
                    "notes": "Pending human final cut review",
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    quarantine_info: dict[str, object] | None = None
    if not qa_passed:
        quarantine_root = root / "dist" / "_quarantine"
        quarantine_root.mkdir(parents=True, exist_ok=True)
        quarantined_dir = quarantine_root / run_id
        if quarantined_dir.exists():
            shutil.rmtree(quarantined_dir)
        shutil.move(str(dist_dir), str(quarantined_dir))
        dist_dir = quarantined_dir
        quarantine_info = {
            "enabled": True,
            "reason": "qa_failed",
            "failed_checks": list(qa_metrics.get("quality_gate_v3", {}).get("failed_checks", [])),
            "fail_reason_codes": list(qa_metrics.get("quality_gate_v3", {}).get("fail_reason_codes", [])),
            "path": str(dist_dir.relative_to(root)),
        }

    manifest = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "topic_path": str(topic_path.relative_to(root)) if topic_path.exists() else args.topic,
            "topic_text": topic,
            "preset": args.preset,
            "tts_provider_requested": args.tts_provider,
            "style": args.style,
            "style_effective": effective_style,
            "hook_prefix_override": (args.hook_prefix_override or "").strip(),
            "thumbnail_variant_prefer": int(args.thumbnail_variant_prefer or 0),
            "cta_copy_variant": str(args.cta_copy_variant).upper(),
            "music_enabled": not args.no_music,
            "transcript_provider": args.transcript_provider,
            "transcript_provider_strategy": _transcript_provider_strategy(args.transcript_provider),
            "video_brief_path": str(video_brief_path.relative_to(root))
            if video_brief_path and video_brief_path.exists()
            else "",
            "video_brief_normalized": normalized_brief,
        },
        "versions": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "moviepy": getattr(moviepy, "__version__", "unknown"),
        },
        "outputs": {
            "dist_dir": str(dist_dir.relative_to(root)),
            "video_16x9": "video_16x9.mp4",
            "video_9x16": "video_9x16.mp4",
            "voice": "voice.wav",
            "script": "script.txt",
            "transcript": "transcript.txt",
            "captions": "captions.srt",
            "thumbnail": "thumbnail.png",
            "thumbnail_variants": ["thumbnail_v1.png", "thumbnail_v2.png", "thumbnail_v3.png"],
            "metadata": "metadata.json",
            "governor_output": "governor_output.md",
            "upload_kit": {
                "dir": "upload_kit",
                "title_candidates": "upload_kit/title_candidates.txt",
                "description": "upload_kit/description.txt",
                "hashtags": "upload_kit/hashtags.txt",
                "chapters": "upload_kit/chapters.txt",
                "links": "upload_kit/links.txt",
            },
            "qa_report": "QA_REPORT.md",
            "final_cut_checklist": "FINAL_CUT_CHECKLIST.md",
            "final_cut_approval": "FINAL_CUT_APPROVAL.json",
        },
        "timings_sec": {
            "total": round(time.time() - started, 3),
            "audio_duration": round(tts_result.duration_sec, 3),
            "video_16_duration": round(duration_16, 3),
            "video_9_duration": round(duration_9, 3),
        },
        "checks": {
            "qa_passed": qa_passed,
            "qa_metrics": qa_metrics,
            "qa_fail_reason_codes": list(qa_metrics.get("quality_gate_v3", {}).get("fail_reason_codes", [])),
            "thumbnail_selection": thumb_result,
            "risk_level": str(normalized_brief.get("risk_level", "low")),
        },
        "fallbacks_used": {
            "tts_provider": tts_result.provider,
            "captions_mode": str(transcribed.get("mode", "fallback_script_timing")),
            "transcript_provider_used": str(transcribed.get("provider", "none")),
            "transcript_used_fallback": bool(transcribed.get("used_fallback", True)),
            "transcript_segments": len(caption_segments),
            "transcription_errors": list(transcribed.get("errors", [])),
            "visual_mode": "motion_text_templates",
        },
        "conversion_tracking": {
            "campaign_id": run_id,
            "links_count": len(metadata.get("conversion_links", [])),
            "link_mode": str(metadata.get("conversion_link_mode", "unknown")),
            "events_log": "output/autopilot/conversion_events.jsonl",
        },
        "quarantine": quarantine_info or {"enabled": False},
    }
    if args.emit_qa_manifest and governor_payload.get("qa_manifest"):
        manifest["outputs"]["qa_manifest"] = "qa_manifest.json"
    write_run_manifest(dist_dir / "run_manifest.json", manifest)

    print(f"run_id={run_id}")
    print(f"dist={dist_dir}")
    print(f"qa={'PASS' if qa_passed else 'FAIL'}")
    return 0 if qa_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
