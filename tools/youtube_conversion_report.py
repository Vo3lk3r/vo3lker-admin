from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_events(path: Path, window: int) -> list[dict]:
    if not path.exists():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    items: list[dict] = []
    for line in lines[-max(1, window * 20) :]:
        try:
            items.append(json.loads(line))
        except Exception:
            continue
    return items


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


def _safe_div(a: float, b: float) -> float:
    if b <= 0:
        return 0.0
    return a / b


def _build(events: list[dict], manifests: list[dict]) -> dict:
    clicks = sum(1 for e in events if e.get("event") == "click")
    leads = sum(1 for e in events if e.get("event") == "lead")
    sales = sum(1 for e in events if e.get("event") == "sale")
    revenue = sum(float(e.get("value", 0.0) or 0.0) for e in events if e.get("event") == "sale")
    run_ids = sorted({str(e.get("run_id", "")).strip() for e in events if str(e.get("run_id", "")).strip()})

    runs_with_links = 0
    link_counts: list[int] = []
    for m in manifests:
        links = m.get("checks", {}).get("qa_metrics", {})
        _ = links  # keep linter silent in case schema evolves
        meta_path = m.get("outputs", {}).get("metadata")
        upload_kit = m.get("outputs", {}).get("upload_kit", {})
        if isinstance(upload_kit, dict) and upload_kit.get("links"):
            runs_with_links += 1
            # currently we only know link file presence from manifest, not actual count.
            link_counts.append(2)
        else:
            link_counts.append(0)
        _ = meta_path

    click_to_lead = _safe_div(float(leads), float(clicks))
    lead_to_sale = _safe_div(float(sales), float(leads))
    sale_per_click = _safe_div(float(sales), float(clicks))
    avg_links = mean(link_counts) if link_counts else 0.0

    blockers: list[str] = []
    actions: list[str] = []
    if clicks < 10:
        blockers.append("insufficient_click_volume")
        actions.append("increase_distribution_and_stronger_cta")
    if click_to_lead < 0.1 and clicks > 0:
        blockers.append("low_click_to_lead_rate")
        actions.append("improve_landing_message_match")
    if lead_to_sale < 0.1 and leads > 0:
        blockers.append("low_lead_to_sale_rate")
        actions.append("improve_offer_clarity_and_followup")
    if runs_with_links < max(1, int(len(manifests) * 0.8)):
        blockers.append("links_not_consistent_across_runs")
        actions.append("enforce_conversion_links_in_packaging")

    readiness = 100 - min(70, len(blockers) * 15)
    readiness = max(0, readiness)
    if not actions:
        actions = ["scale_daily_runs", "run_thumbnail_experiments", "review_top_converting_topics"]

    return {
        "events_total": len(events),
        "runs_with_events": len(run_ids),
        "clicks": clicks,
        "leads": leads,
        "sales": sales,
        "revenue_total": round(revenue, 2),
        "click_to_lead_rate": round(click_to_lead, 3),
        "lead_to_sale_rate": round(lead_to_sale, 3),
        "sale_per_click_rate": round(sale_per_click, 3),
        "runs_analyzed": len(manifests),
        "runs_with_links": runs_with_links,
        "avg_links_per_run": round(avg_links, 2),
        "conversion_readiness": readiness,
        "blockers": blockers,
        "actions": actions[:10],
    }


def _write_md(path: Path, p: dict) -> None:
    lines = [
        "# Conversion Report",
        "",
        f"- events_total: {p['events_total']}",
        f"- runs_with_events: {p['runs_with_events']}",
        f"- clicks: {p['clicks']}",
        f"- leads: {p['leads']}",
        f"- sales: {p['sales']}",
        f"- revenue_total: {p['revenue_total']}",
        f"- click_to_lead_rate: {p['click_to_lead_rate']}",
        f"- lead_to_sale_rate: {p['lead_to_sale_rate']}",
        f"- sale_per_click_rate: {p['sale_per_click_rate']}",
        f"- runs_analyzed: {p['runs_analyzed']}",
        f"- runs_with_links: {p['runs_with_links']}",
        f"- avg_links_per_run: {p['avg_links_per_run']}",
        f"- conversion_readiness: {p['conversion_readiness']}/100",
        "",
        "## Blockers",
    ]
    for b in p.get("blockers", []):
        lines.append(f"- {b}")
    lines.extend(["", "## Top Actions"])
    for i, a in enumerate(p.get("actions", []), start=1):
        lines.append(f"- {i}) {a}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build conversion report from conversion events + run manifests.")
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--events", default="output/autopilot/conversion_events.jsonl")
    parser.add_argument("--json-out", default="output/autopilot/conversion_report.json")
    parser.add_argument("--md-out", default="output/autopilot/conversion_report.md")
    args = parser.parse_args()

    root = _repo_root()
    events = _collect_events(root / args.events, args.window)
    manifests = _collect_manifests(root / "dist", args.window)
    payload = _build(events, manifests)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
