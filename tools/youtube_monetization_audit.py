from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _env_bool(name: str, default: bool = False) -> bool:
    raw = str(os.environ.get(name, "")).strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    pairs: list[tuple[float, Path]] = []
    for p in dist_root.glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    for p in (dist_root / "_quarantine").glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    pairs.sort(key=lambda x: x[0], reverse=True)
    out: list[dict] = []
    for _, path in pairs[: max(1, window)]:
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _audit(manifests: list[dict]) -> dict:
    if not manifests:
        return {
            "runs": 0,
            "qa_pass_rate": 0.0,
            "avg_quality_score": 0.0,
            "avg_hook_score": 0.0,
            "avg_caption_max_cps": 0.0,
            "monetization_readiness": 0,
            "blockers": ["no_recent_runs"],
            "actions": ["run_daily_with_limit_2"],
        }

    qa_pass = []
    quality = []
    high_quality = []
    hook_scores = []
    max_cps = []
    styles: list[str] = []
    runs_with_links = 0
    runs_with_chapters = 0
    for m in manifests:
        checks = m.get("checks", {})
        qa_pass.append(1 if checks.get("qa_passed") else 0)
        qm = checks.get("qa_metrics", {})
        quality.append(float(qm.get("quality_score", 0)))
        high_quality.append(1 if float(qm.get("quality_score", 0)) >= 92.0 else 0)
        hook_scores.append(float(qm.get("hook", {}).get("hook_score", 0)))
        max_cps.append(float(qm.get("captions", {}).get("max_cps", 0)))
        styles.append(str(m.get("inputs", {}).get("style", "")))
        upload_kit = m.get("outputs", {}).get("upload_kit", {})
        if isinstance(upload_kit, dict) and upload_kit.get("links"):
            runs_with_links += 1
        if upload_kit.get("chapters"):
            runs_with_chapters += 1

    blockers: list[str] = []
    actions: list[str] = []
    if mean(qa_pass) < 0.9:
        blockers.append("qa_pass_rate_below_90pct")
        actions.append("stabilize_caption_and_audio_gates")
    if mean(quality) < 92:
        blockers.append("quality_score_below_92")
        actions.append("improve_script_structure_and_visual_density")
    if mean(hook_scores) < 85:
        blockers.append("hook_strength_below_85")
        actions.append("increase_hook_testing_variants")
    if mean(max_cps) > 22:
        blockers.append("caption_pacing_too_fast")
        actions.append("tighten_caption_segmentation")

    oauth_required = (
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN",
    )
    oauth_enforced = _env_bool("VO3LK3R_YT_OAUTH_REQUIRED", False)
    missing_oauth = [key for key in oauth_required if not os.environ.get(key)]
    if oauth_enforced and missing_oauth:
        blockers.append("youtube_oauth_not_configured")
        actions.append("configure_youtube_oauth_credentials")
    elif missing_oauth:
        actions.append("optional_configure_youtube_oauth_credentials")
    if not os.environ.get("VO3LK3R_CTA_BASE_URL"):
        blockers.append("conversion_base_url_not_configured")
        actions.append("set_vo3lkr_cta_base_url")

    if runs_with_links < max(1, int(len(manifests) * 0.8)):
        blockers.append("utm_links_coverage_below_80pct")
        actions.append("ensure_metadata_writes_upload_kit_links")
    if runs_with_chapters < max(1, int(len(manifests) * 0.9)):
        blockers.append("chapter_coverage_below_90pct")
        actions.append("ensure_upload_kit_includes_chapters")

    style_mix = sorted({s for s in styles if s})
    if len(style_mix) < 2:
        blockers.append("insufficient_style_diversity")
        actions.append("run_multistyle_batch_experiments")
    if mean(high_quality) < 0.8:
        blockers.append("high_quality_run_rate_below_80pct")
        actions.append("run_winner_pick_on_hook_and_thumbnail")

    readiness = 100
    readiness -= min(60, len(blockers) * 10)
    readiness = max(0, readiness)

    if not actions:
        actions = [
            "scale_daily_limit_to_3",
            "start_thumbnail_experiment_autopilot",
            "review_morning_digest_and_pick_winner_topic",
        ]

    return {
        "runs": len(manifests),
        "qa_pass_rate": round(mean(qa_pass), 3),
        "avg_quality_score": round(mean(quality), 2),
        "high_quality_rate": round(mean(high_quality), 3),
        "avg_hook_score": round(mean(hook_scores), 2),
        "avg_caption_max_cps": round(mean(max_cps), 2),
        "runs_with_links": runs_with_links,
        "runs_with_chapters": runs_with_chapters,
        "styles_seen": style_mix,
        "monetization_readiness": readiness,
        "blockers": blockers,
        "actions": actions[:10],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Monetization Audit",
        "",
        f"- runs: {payload['runs']}",
        f"- qa_pass_rate: {payload['qa_pass_rate']}",
        f"- avg_quality_score: {payload['avg_quality_score']}",
        f"- high_quality_rate: {payload.get('high_quality_rate', 0)}",
        f"- avg_hook_score: {payload['avg_hook_score']}",
        f"- avg_caption_max_cps: {payload['avg_caption_max_cps']}",
        f"- runs_with_links: {payload.get('runs_with_links', 0)}",
        f"- runs_with_chapters: {payload.get('runs_with_chapters', 0)}",
        f"- monetization_readiness: {payload['monetization_readiness']}/100",
        f"- styles_seen: {', '.join(payload.get('styles_seen', []))}",
        "",
        "## Blockers",
    ]
    for b in payload.get("blockers", []):
        lines.append(f"- {b}")
    lines.extend(["", "## Top Actions"])
    for i, action in enumerate(payload.get("actions", []), start=1):
        lines.append(f"- {i}) {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="YouTube monetization readiness audit")
    parser.add_argument("--window", type=int, default=20, help="Recent run manifests to include")
    parser.add_argument(
        "--json-out", type=str, default="output/autopilot/monetization_audit.json", help="Output JSON path"
    )
    parser.add_argument("--md-out", type=str, default="output/autopilot/monetization_audit.md", help="Output MD path")
    args = parser.parse_args()

    root = _repo_root()
    load_dotenv(root / ".env", override=False)
    load_dotenv(root / ".env.secrets.local", override=True)
    manifests = _collect_manifests(root / "dist", args.window)
    payload = _audit(manifests)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
