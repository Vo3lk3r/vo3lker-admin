from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _as_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _as_int(value: object, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _add_finding(
    findings: list[dict],
    finding_id: str,
    severity: str,
    signal: str,
    why: str,
    next_action: str,
) -> None:
    findings.append(
        {
            "id": finding_id,
            "severity": severity,
            "signal": signal,
            "why": why,
            "next_action": next_action,
        }
    )


def _build(
    quality: dict,
    monetization: dict,
    conversion_all: dict,
    conversion_live: dict,
    publish_readiness: dict,
    live_signal_gate: dict,
    tooling: dict,
) -> dict:
    findings: list[dict] = []

    pass_rate = _as_float(quality.get("pass_rate"), 0.0)
    quality_runs = _as_int(quality.get("runs"), 0)
    if quality_runs < 5:
        _add_finding(
            findings,
            "quality_sample_small",
            "medium",
            f"runs={quality_runs}",
            "Quality trend is unstable with too few runs.",
            "Increase recent run count to at least 5 before major decisions.",
        )
    if pass_rate < 0.7:
        _add_finding(
            findings,
            "quality_pass_rate_low",
            "high",
            f"pass_rate={pass_rate:.2f}",
            "Too many runs fail quality gates; scaling now amplifies bad output.",
            "Pause scaling and fix top fail reasons from quality_regression first.",
        )

    monetization_readiness = _as_float(monetization.get("monetization_readiness"), 0.0)
    if monetization_readiness < 85:
        _add_finding(
            findings,
            "monetization_readiness_low",
            "medium",
            f"monetization_readiness={monetization_readiness:.1f}",
            "Monetization baseline is below target for reliable conversion growth.",
            "Raise CTA/link consistency and chapter quality in packaging.",
        )

    conversion_readiness = _as_float(conversion_all.get("conversion_readiness"), 0.0)
    if conversion_readiness < 80:
        _add_finding(
            findings,
            "conversion_readiness_low",
            "medium",
            f"conversion_readiness={conversion_readiness:.1f}",
            "Funnel conversion quality is too weak for profitable scaling.",
            "Improve topic-offer fit and CTA wording; test 2 variants per topic.",
        )

    live_events = _as_int(conversion_live.get("events_total"), 0)
    live_sales = _as_int(conversion_live.get("sales"), 0)
    if live_events < 10:
        _add_finding(
            findings,
            "live_events_too_low",
            "high",
            f"live_events={live_events}",
            "Live signal volume is too low; decisions are based on weak evidence.",
            "Capture more validated live events before picking winners.",
        )
    if live_sales < 1:
        _add_finding(
            findings,
            "live_sales_missing",
            "high",
            f"live_sales={live_sales}",
            "No live sales confirmation; revenue winners are not trustworthy yet.",
            "Run live CTA tests until at least one sale is attributed.",
        )

    if live_signal_gate and bool(live_signal_gate.get("ok")) is False:
        _add_finding(
            findings,
            "live_signal_gate_blocked",
            "high",
            f"decision={live_signal_gate.get('decision', 'unknown')}",
            "Gate explicitly blocks scaling due to insufficient live signal.",
            "Stay in optimization mode; do not scale budget or volume yet.",
        )

    ready_rate = _as_float(publish_readiness.get("publish_ready_rate"), 0.0)
    live_ready_rate = _as_float(publish_readiness.get("live_ready_rate"), 0.0)
    if ready_rate < 0.7:
        _add_finding(
            findings,
            "publish_ready_rate_low",
            "medium",
            f"publish_ready_rate={ready_rate:.2f}",
            "Too few runs are publish-ready, creating throughput waste.",
            "Fix recurring readiness blockers before increasing run count.",
        )
    if live_ready_rate < 0.3:
        _add_finding(
            findings,
            "live_ready_rate_low",
            "high",
            f"live_ready_rate={live_ready_rate:.2f}",
            "Too few runs are truly monetization-live-ready with real CTA base URL.",
            "Configure live CTA base URL and refresh token to move from placeholder to live links.",
        )

    ffmpeg_ok = bool((tooling.get("executables") or {}).get("ffmpeg"))
    if not ffmpeg_ok:
        _add_finding(
            findings,
            "ffmpeg_not_in_path",
            "low",
            "ffmpeg_in_path=false",
            "System ffmpeg is unavailable; fallback binaries may reduce stability.",
            "Install ffmpeg in PATH for more deterministic media pipeline behavior.",
        )

    severity_weight = {"high": 20, "medium": 10, "low": 5}
    risk_score = min(100, sum(severity_weight.get(f["severity"], 0) for f in findings))
    high_count = sum(1 for f in findings if f["severity"] == "high")
    medium_count = sum(1 for f in findings if f["severity"] == "medium")
    low_count = sum(1 for f in findings if f["severity"] == "low")

    actions: list[str] = []
    for finding in findings:
        action = str(finding.get("next_action", "")).strip()
        if action and action not in actions:
            actions.append(action)

    decision = "scale_ready"
    if high_count > 0:
        decision = "block_scale"
    elif risk_score >= 30:
        decision = "optimize_before_scale"

    return {
        "decision": decision,
        "risk_score": risk_score,
        "findings_total": len(findings),
        "high_count": high_count,
        "medium_count": medium_count,
        "low_count": low_count,
        "findings": findings,
        "top_actions": actions[:10],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Blindspot Audit",
        "",
        f"- decision: {payload.get('decision')}",
        f"- risk_score: {payload.get('risk_score')}/100",
        f"- findings_total: {payload.get('findings_total')}",
        f"- high/medium/low: {payload.get('high_count')}/{payload.get('medium_count')}/{payload.get('low_count')}",
        "",
        "## Findings",
    ]
    for f in payload.get("findings", []):
        lines.append(
            f"- [{f.get('severity', 'unknown')}] {f.get('id', 'unknown')}: {f.get('signal', '')} | "
            f"why={f.get('why', '')} | action={f.get('next_action', '')}"
        )
    lines.extend(["", "## Top Actions"])
    for i, action in enumerate(payload.get("top_actions", []), start=1):
        lines.append(f"- {i}) {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build monetization blindspot audit from autopilot outputs.")
    parser.add_argument("--quality", default="output/autopilot/quality_regression.json")
    parser.add_argument("--monetization", default="output/autopilot/monetization_audit.json")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--conversion-live", default="output/autopilot/conversion_report_live.json")
    parser.add_argument("--publish-readiness", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--live-signal-gate", default="output/autopilot/live_signal_gate.json")
    parser.add_argument("--tooling", default="output/autopilot/tooling_audit.json")
    parser.add_argument("--json-out", default="output/autopilot/blindspot_audit.json")
    parser.add_argument("--md-out", default="output/autopilot/blindspot_audit.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(
        quality=_load_json(root / args.quality),
        monetization=_load_json(root / args.monetization),
        conversion_all=_load_json(root / args.conversion),
        conversion_live=_load_json(root / args.conversion_live),
        publish_readiness=_load_json(root / args.publish_readiness),
        live_signal_gate=_load_json(root / args.live_signal_gate),
        tooling=_load_json(root / args.tooling),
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
