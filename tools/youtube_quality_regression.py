from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def collect_manifests(dist_dir: Path, window: int) -> list[dict]:
    manifests: list[tuple[float, Path]] = []
    for path in dist_dir.glob("*/run_manifest.json"):
        manifests.append((path.stat().st_mtime, path))
    for path in (dist_dir / "_quarantine").glob("*/run_manifest.json"):
        manifests.append((path.stat().st_mtime, path))
    manifests.sort(key=lambda item: item[0], reverse=True)
    selected = [p for _, p in manifests[: max(1, window)]]
    out = []
    for p in selected:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def summarize(manifests: list[dict]) -> dict:
    if not manifests:
        return {
            "runs": 0,
            "pass_rate": 0.0,
            "avg_quality_score": 0.0,
            "avg_lufs": 0.0,
            "top_fail_reasons": ["no_data"],
        }
    pass_flags = []
    quality_scores = []
    lufs_values = []
    run_ids: list[str] = []
    fail_reasons: dict[str, int] = {}
    for m in manifests:
        run_ids.append(str(m.get("run_id", "")))
        checks = m.get("checks", {})
        pass_flag = bool(checks.get("qa_passed", False))
        pass_flags.append(1 if pass_flag else 0)
        metrics = checks.get("qa_metrics", {})
        quality_scores.append(float(metrics.get("quality_score", 0.0)))
        audio = metrics.get("audio", {})
        lufs_values.append(float(audio.get("estimated_lufs", 0.0)))
        if not pass_flag:
            for key, value in metrics.get("checks", {}).items():
                if value is False:
                    fail_reasons[key] = fail_reasons.get(key, 0) + 1
    top_reasons = sorted(fail_reasons.items(), key=lambda kv: kv[1], reverse=True)
    recent_scores = quality_scores[:3]
    older_scores = quality_scores[3:] if len(quality_scores) > 3 else quality_scores
    recent_avg = mean(recent_scores) if recent_scores else 0.0
    older_avg = mean(older_scores) if older_scores else recent_avg
    degraded = (recent_avg + 3.0) < older_avg
    return {
        "runs": len(manifests),
        "pass_rate": round(mean(pass_flags), 3),
        "avg_quality_score": round(mean(quality_scores), 2),
        "recent_avg_quality_score": round(recent_avg, 2),
        "older_avg_quality_score": round(older_avg, 2),
        "degraded": degraded,
        "avg_lufs": round(mean(lufs_values), 2),
        "last_run_ids": [rid for rid in run_ids[:5] if rid],
        "top_fail_reasons": [k for k, _ in top_reasons[:3]] or ["none"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="YouTube factory quality regression summary")
    parser.add_argument("--window", type=int, default=10, help="How many recent runs to include")
    parser.add_argument("--out", type=str, default="output/autopilot/quality_regression.json", help="Output JSON path")
    args = parser.parse_args()

    root = _repo_root()
    manifests = collect_manifests(root / "dist", args.window)
    summary = summarize(manifests)
    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    latest = root / "output" / "autopilot" / "quality_regression_latest.json"
    latest.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
