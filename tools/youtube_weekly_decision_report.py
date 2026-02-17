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


def _build(
    monetization: dict, conversion: dict, publish: dict, blindspot: dict, cohort: dict, quarantine: dict
) -> dict:
    actions: list[str] = []
    decision = "hold"
    rationale: list[str] = []

    monetization_readiness = float(monetization.get("monetization_readiness", 0.0))
    conversion_readiness = float(conversion.get("conversion_readiness", 0.0))
    publish_ready_rate = float(publish.get("publish_ready_rate", 0.0))
    live_ready_rate = float(publish.get("live_ready_rate", 0.0))
    blindspot_decision = str(blindspot.get("decision", "unknown"))
    quarantine_runs = int(quarantine.get("quarantine_runs", 0))
    best_style = str(cohort.get("best_style", "tech_authority"))

    if blindspot_decision == "block_scale":
        decision = "optimize"
        rationale.append("blindspot_blocks_scaling")
    elif monetization_readiness >= 90 and publish_ready_rate >= 0.8:
        decision = "scale"
        rationale.append("monetization_and_publish_ready")
    else:
        rationale.append("insufficient_readiness")

    if live_ready_rate < 0.4:
        actions.append("increase_live_cta_coverage_and_capture_live_events")
    if conversion_readiness < 85:
        actions.append("improve_offer_fit_and_cta_copy")
    if quarantine_runs > 0:
        actions.append("triage_quarantine_failures_before_scaling")
    if best_style:
        actions.append(f"allocate_more_budget_to_style:{best_style}")
    actions.extend(["run_thumbnail_ab_experiments", "review_top_3_winners_weekly"])

    deduped: list[str] = []
    for item in actions:
        if item not in deduped:
            deduped.append(item)

    return {
        "decision": decision,
        "rationale": rationale,
        "metrics": {
            "monetization_readiness": monetization_readiness,
            "conversion_readiness": conversion_readiness,
            "publish_ready_rate": publish_ready_rate,
            "live_ready_rate": live_ready_rate,
            "quarantine_runs": quarantine_runs,
            "best_style": best_style,
        },
        "actions": deduped[:10],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Weekly Decision Report",
        "",
        f"- decision: {payload.get('decision', 'unknown')}",
        f"- rationale: {', '.join(payload.get('rationale', []))}",
        "",
        "## Metrics",
    ]
    metrics = payload.get("metrics", {})
    for k in [
        "monetization_readiness",
        "conversion_readiness",
        "publish_ready_rate",
        "live_ready_rate",
        "quarantine_runs",
        "best_style",
    ]:
        lines.append(f"- {k}: {metrics.get(k)}")
    lines.extend(["", "## Top Actions"])
    for idx, action in enumerate(payload.get("actions", []), start=1):
        lines.append(f"- {idx}) {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build weekly scale/optimize decision report.")
    parser.add_argument("--monetization", default="output/autopilot/monetization_audit.json")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--publish", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--blindspot", default="output/autopilot/blindspot_audit.json")
    parser.add_argument("--cohort", default="output/autopilot/cohort_report.json")
    parser.add_argument("--quarantine", default="output/autopilot/quarantine_triage.json")
    parser.add_argument("--json-out", default="output/autopilot/weekly_decision_report.json")
    parser.add_argument("--md-out", default="output/autopilot/weekly_decision_report.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(
        _load(root / args.monetization),
        _load(root / args.conversion),
        _load(root / args.publish),
        _load(root / args.blindspot),
        _load(root / args.cohort),
        _load(root / args.quarantine),
    )
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
