from __future__ import annotations

import argparse
import json
from datetime import datetime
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


def _build(manifests: list[dict]) -> dict:
    by_style: dict[str, list[dict[str, float | bool]]] = {}
    by_topic: dict[str, list[float]] = {}
    by_week: dict[str, list[dict[str, float | bool]]] = {}
    for m in manifests:
        style = str(m.get("inputs", {}).get("style", "unknown"))
        topic = str(m.get("inputs", {}).get("topic_text", "unknown"))
        score = float(m.get("checks", {}).get("qa_metrics", {}).get("quality_score", 0.0))
        qa_passed = bool(m.get("checks", {}).get("qa_passed", False))
        ov = bool(m.get("checks", {}).get("qa_metrics", {}).get("checks", {}).get("override_consistency_ok", True))
        row = {"score": score, "qa_passed": qa_passed, "override_ok": ov}
        by_style.setdefault(style, []).append(row)
        by_topic.setdefault(topic, []).append(score)
        ts = str(m.get("timestamp_utc", "")).strip()
        week = "unknown"
        if ts:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                iso = dt.isocalendar()
                week = f"{iso.year}-W{iso.week:02d}"
            except Exception:
                pass
        by_week.setdefault(week, []).append(row)

    style_rows = []
    for style, rows in by_style.items():
        scores = [float(r["score"]) for r in rows]
        qa_rate = sum(1 for r in rows if bool(r["qa_passed"])) / max(1, len(rows))
        override_rate = sum(1 for r in rows if bool(r["override_ok"])) / max(1, len(rows))
        style_rows.append(
            {
                "style": style,
                "runs": len(scores),
                "avg_quality": round(mean(scores), 2),
                "min_quality": round(min(scores), 2),
                "max_quality": round(max(scores), 2),
                "qa_pass_rate": round(qa_rate, 3),
                "override_consistency_rate": round(override_rate, 3),
            }
        )
    style_rows.sort(key=lambda x: (x["avg_quality"], x["runs"]), reverse=True)

    topic_rows = []
    for topic, scores in by_topic.items():
        topic_rows.append({"topic": topic, "runs": len(scores), "avg_quality": round(mean(scores), 2)})
    topic_rows.sort(key=lambda x: (x["avg_quality"], x["runs"]), reverse=True)

    weekly_rows = []
    for week, rows in by_week.items():
        scores = [float(r["score"]) for r in rows]
        weekly_rows.append(
            {
                "week": week,
                "runs": len(rows),
                "avg_quality": round(mean(scores), 2) if scores else 0.0,
                "qa_pass_rate": round(sum(1 for r in rows if bool(r["qa_passed"])) / max(1, len(rows)), 3),
            }
        )
    weekly_rows.sort(key=lambda r: r["week"], reverse=True)

    return {
        "runs": len(manifests),
        "style_cohorts": style_rows,
        "topic_cohorts": topic_rows[:10],
        "weekly_cohorts": weekly_rows[:8],
        "best_style": style_rows[0]["style"] if style_rows else "unknown",
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# YouTube Cohort Report",
        "",
        f"- runs: {payload.get('runs', 0)}",
        f"- best_style: {payload.get('best_style', 'unknown')}",
        "",
        "## Style Cohorts",
    ]
    for row in payload.get("style_cohorts", []):
        lines.append(
            f"- {row['style']}: runs={row['runs']}, avg={row['avg_quality']}, min={row['min_quality']}, max={row['max_quality']}, qa_rate={row.get('qa_pass_rate', 0)}, override_rate={row.get('override_consistency_rate', 0)}"
        )
    lines.extend(["", "## Top Topic Cohorts"])
    for row in payload.get("topic_cohorts", []):
        lines.append(f"- {row['topic']}: runs={row['runs']}, avg={row['avg_quality']}")
    lines.extend(["", "## Weekly Cohorts"])
    for row in payload.get("weekly_cohorts", []):
        lines.append(f"- {row['week']}: runs={row['runs']}, avg={row['avg_quality']}, qa_rate={row['qa_pass_rate']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build cohort report by style/topic from run manifests.")
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--json-out", default="output/autopilot/cohort_report.json")
    parser.add_argument("--md-out", default="output/autopilot/cohort_report.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window))
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
