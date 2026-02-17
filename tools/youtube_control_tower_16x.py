from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    pairs: list[tuple[float, Path]] = []
    for p in dist_root.glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    for p in (dist_root / "_quarantine").glob("*/run_manifest.json"):
        pairs.append((p.stat().st_mtime, p))
    pairs.sort(key=lambda x: x[0], reverse=True)
    out: list[dict] = []
    for _, p in pairs[: max(1, window)]:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _pct(ok: int, total: int) -> float:
    return round((ok / max(1, total)) * 100.0, 1)


def _section(name: str, score: float, status: str, note: str) -> dict:
    return {"name": name, "score": round(float(score), 1), "status": status, "note": note}


def _build(manifests: list[dict], reports: dict[str, dict], repo_root: Path) -> dict:
    n = len(manifests)
    qa_pass = sum(1 for m in manifests if bool(m.get("checks", {}).get("qa_passed", False)))
    qa_rate = _pct(qa_pass, n)

    retention_score = min(100.0, qa_rate)
    ctr_score = 65.0 if reports.get("bandit_allocator", {}).get("arms") else 35.0
    persona_score = 70.0 if reports.get("cohort_report", {}).get("style_cohorts") else 40.0
    offer_score = min(100.0, float(reports.get("monetization_audit", {}).get("monetization_readiness", 0)))
    attribution_score = min(100.0, float(reports.get("conversion_report", {}).get("conversion_readiness", 0)))
    compliance_score = 100.0 - (15.0 * int(reports.get("blindspot_audit", {}).get("high_count", 0)))
    brand_score = 75.0 if reports.get("trend_radar", {}).get("recommended_next_style") else 45.0
    narrative_score = float(reports.get("narrative_series", {}).get("narrative_readiness", 55.0))
    community_score = 70.0 if reports.get("live_capture_plan", {}).get("candidate_runs") else 40.0
    unit_score = min(100.0, float(reports.get("profit_dashboard", {}).get("conversion_readiness", 0)))
    upload_score = min(100.0, float(reports.get("publish_readiness", {}).get("publish_ready_rate", 0)) * 100.0)
    experiment_score = 75.0 if reports.get("thumbnail_experiment", {}) or reports.get("bandit_allocator", {}).get("arms") else 40.0
    recovery_score = 100.0 if reports.get("process_hygiene", {}).get("status") == "ok" else 55.0
    ip_score = 60.0 if (repo_root / "assets").exists() else 30.0
    final_cut_score = float(reports.get("final_cut_gate", {}).get("final_cut_readiness", 55.0))
    northstar = round((offer_score * 0.25) + (attribution_score * 0.35) + (upload_score * 0.2) + (unit_score * 0.2), 1)

    sections = [
        _section("retention_real_signal", retention_score, "ok" if retention_score >= 85 else "warn", f"qa_pass_rate={qa_rate}%"),
        _section("ctr_feedback_loop", ctr_score, "ok" if ctr_score >= 75 else "warn", "bandit+thumbnail feedback"),
        _section("persona_segmentation", persona_score, "ok" if persona_score >= 70 else "warn", "style cohorts"),
        _section("offer_depth", offer_score, "ok" if offer_score >= 85 else "warn", "monetization readiness"),
        _section("attribution_delay_model", attribution_score, "ok" if attribution_score >= 85 else "warn", "conversion readiness"),
        _section("platform_compliance", compliance_score, "ok" if compliance_score >= 85 else "warn", "blindspot risk"),
        _section("brand_system_consistency", brand_score, "ok" if brand_score >= 75 else "warn", "trend/style consistency"),
        _section("narrative_series_engine", narrative_score, "ok" if narrative_score >= 75 else "warn", "story quality proxy"),
        _section("community_ops", community_score, "ok" if community_score >= 70 else "warn", "live capture plan"),
        _section("unit_economics", unit_score, "ok" if unit_score >= 85 else "warn", "profit dashboard proxy"),
        _section("upload_ops", upload_score, "ok" if upload_score >= 85 else "warn", "publish readiness"),
        _section("experiment_discipline", experiment_score, "ok" if experiment_score >= 75 else "warn", "bandit/thumbnail experiments"),
        _section("disaster_recovery", recovery_score, "ok" if recovery_score >= 85 else "warn", "watchdog + quarantine"),
        _section("ip_license_audit", ip_score, "ok" if ip_score >= 75 else "warn", "asset license instrumentation"),
        _section("human_final_cut_gate", final_cut_score, "warn", "manual review gate missing"),
        _section("northstar_kpi", northstar, "ok" if northstar >= 80 else "warn", "blended monetization KPI"),
    ]

    red = [s["name"] for s in sections if s["score"] < 60]
    yellow = [s["name"] for s in sections if 60 <= s["score"] < 80]
    actions = []
    if red:
        actions.append("block_scale_until_red_sections_fixed")
    if "ctr_feedback_loop" in yellow:
        actions.append("run_thumbnail_ab_and_title_ab_with_ctr_logging")
    if "human_final_cut_gate" in yellow or "human_final_cut_gate" in red:
        actions.append("introduce_manual_final_cut_checklist_before_publish")
    if "ip_license_audit" in yellow:
        actions.append("add_asset_license_manifest_per_video")
    actions.append("recompute_control_tower_16x_after_next_batch")

    overall_score = round(sum(float(s["score"]) for s in sections) / len(sections), 1)
    decision = "scale_ready" if overall_score >= 82 and not red else "optimize_first"
    return {
        "runs_analyzed": n,
        "overall_score": overall_score,
        "decision": decision,
        "red_sections": red,
        "yellow_sections": yellow,
        "sections": sections,
        "actions": actions,
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# YouTube Control Tower 16x",
        "",
        f"- runs_analyzed: {payload.get('runs_analyzed', 0)}",
        f"- overall_score: {payload.get('overall_score', 0)}",
        f"- decision: {payload.get('decision', 'unknown')}",
        f"- red_sections: {', '.join(payload.get('red_sections', []))}",
        f"- yellow_sections: {', '.join(payload.get('yellow_sections', []))}",
        "",
        "## Sections",
    ]
    for s in payload.get("sections", []):
        lines.append(f"- {s['name']}: score={s['score']}, status={s['status']} ({s['note']})")
    lines.extend(["", "## Actions"])
    for a in payload.get("actions", []):
        lines.append(f"- {a}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Integrate and score 16 quality/monetization control areas.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/control_tower_16x.json")
    parser.add_argument("--md-out", default="output/autopilot/control_tower_16x.md")
    args = parser.parse_args()

    root = _repo_root()
    narrative_series_report = _load(root / "output/autopilot/narrative_series_engine.json")
    if not narrative_series_report:
        narrative_series_report = _load(root / "output/autopilot/narrative_series.json")

    reports = {
        "monetization_audit": _load(root / "output/autopilot/monetization_audit.json"),
        "conversion_report": _load(root / "output/autopilot/conversion_report.json"),
        "publish_readiness": _load(root / "output/autopilot/publish_readiness.json"),
        "blindspot_audit": _load(root / "output/autopilot/blindspot_audit.json"),
        "cohort_report": _load(root / "output/autopilot/cohort_report.json"),
        "trend_radar": _load(root / "output/autopilot/trend_radar.json"),
        "bandit_allocator": _load(root / "output/autopilot/bandit_allocator.json"),
        "profit_dashboard": _load(root / "output/autopilot/profit_dashboard.json"),
        "live_capture_plan": _load(root / "output/autopilot/live_capture_plan.json"),
        "process_hygiene": _load(root / "output/autopilot/process_hygiene.json"),
        "thumbnail_experiment": _load(root / "output/autopilot/thumbnail_experiment.json"),
        "narrative_series": narrative_series_report,
        "final_cut_gate": _load(root / "output/autopilot/final_cut_gate.json"),
    }
    manifests = _collect_manifests(root / "dist", args.window)
    payload = _build(manifests, reports, root)

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
