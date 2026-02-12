from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from statistics import mean


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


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
    hook_scores = []
    max_cps = []
    styles: list[str] = []
    for m in manifests:
        checks = m.get("checks", {})
        qa_pass.append(1 if checks.get("qa_passed") else 0)
        qm = checks.get("qa_metrics", {})
        quality.append(float(qm.get("quality_score", 0)))
        hook_scores.append(float(qm.get("hook", {}).get("hook_score", 0)))
        max_cps.append(float(qm.get("captions", {}).get("max_cps", 0)))
        styles.append(str(m.get("inputs", {}).get("style", "")))

    blockers: list[str] = []
    actions: list[str] = []
    if mean(qa_pass) < 0.9:
        blockers.append("qa_pass_rate_below_90pct")
        actions.append("stabilize_caption_and_audio_gates")
    if mean(quality) < 90:
        blockers.append("quality_score_below_90")
        actions.append("improve_script_structure_and_visual_density")
    if mean(hook_scores) < 80:
        blockers.append("hook_strength_below_target")
        actions.append("increase_hook_testing_variants")
    if mean(max_cps) > 22:
        blockers.append("caption_pacing_too_fast")
        actions.append("tighten_caption_segmentation")

    if not os.environ.get("YOUTUBE_API_KEY"):
        blockers.append("youtube_upload_not_live")
        actions.append("configure_oauth_upload_flow")
    if not os.environ.get("VO3LK3R_SHOPIFY_ACCESS_TOKEN"):
        blockers.append("commerce_attribution_not_live")
        actions.append("configure_shopify_and_utm_tracking")

    style_mix = sorted({s for s in styles if s})
    if len(style_mix) < 2:
        blockers.append("insufficient_style_diversity")
        actions.append("run_multistyle_batch_experiments")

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
        "avg_hook_score": round(mean(hook_scores), 2),
        "avg_caption_max_cps": round(mean(max_cps), 2),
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
        f"- avg_hook_score: {payload['avg_hook_score']}",
        f"- avg_caption_max_cps: {payload['avg_caption_max_cps']}",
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
