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


def _load_manifest_for_run_id(dist_root: Path, run_id: str) -> dict | None:
    candidates = [
        dist_root / run_id / "run_manifest.json",
        dist_root / "_quarantine" / run_id / "run_manifest.json",
        dist_root / "_quarantine_resolved" / run_id / "run_manifest.json",
    ]
    for path in candidates:
        if not path.exists():
            continue
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
    return None


def _augment_manifests_for_events(dist_root: Path, manifests: list[dict], events: list[dict]) -> list[dict]:
    out = list(manifests)
    known = {str(m.get("run_id", "")).strip() for m in out if str(m.get("run_id", "")).strip()}
    run_ids = {str(e.get("run_id", "")).strip() for e in events if str(e.get("run_id", "")).strip()}
    for run_id in run_ids:
        if run_id in known:
            continue
        manifest = _load_manifest_for_run_id(dist_root, run_id)
        if manifest:
            out.append(manifest)
            known.add(run_id)
    return out


def _safe_div(a: float, b: float) -> float:
    if b <= 0:
        return 0.0
    return a / b


def _normalize_tier(value: object) -> str:
    tier = str(value or "").strip().lower()
    if tier in {"live", "imported", "synthetic"}:
        return tier
    return "imported"


def _manifest_map(manifests: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for m in manifests:
        run_id = str(m.get("run_id", "")).strip()
        if run_id:
            out[run_id] = m
    return out


def _collect_recovery_aliases(dist_root: Path) -> dict[str, str]:
    aliases: dict[str, str] = {}
    resolved_root = dist_root / "_quarantine_resolved"
    if not resolved_root.exists():
        return aliases
    for marker in resolved_root.glob("*/RECOVERED.json"):
        try:
            payload = json.loads(marker.read_text(encoding="utf-8"))
        except Exception:
            continue
        old_id = str(payload.get("old_run_id", "")).strip()
        new_id = str(payload.get("recovered_run_id", "")).strip()
        if old_id and new_id:
            aliases[old_id] = new_id
    return aliases


def _per_run_stats(events: list[dict], manifests: list[dict], alias_map: dict[str, str] | None = None) -> list[dict]:
    alias_map = alias_map or {}
    m_by_id = _manifest_map(manifests)
    bucket: dict[str, dict[str, float | dict[str, int]]] = {}
    for e in events:
        run_id = str(e.get("run_id", "")).strip()
        if not run_id:
            continue
        if run_id not in bucket:
            bucket[run_id] = {
                "clicks": 0.0,
                "leads": 0.0,
                "sales": 0.0,
                "revenue": 0.0,
                "tier_counts": {"live": 0, "imported": 0, "synthetic": 0},
            }
        ev = str(e.get("event", "")).strip()
        tier = _normalize_tier(e.get("data_quality_tier"))
        tier_counts = bucket[run_id]["tier_counts"]
        assert isinstance(tier_counts, dict)
        tier_counts[tier] = int(tier_counts.get(tier, 0)) + 1
        if ev == "click":
            bucket[run_id]["clicks"] = float(bucket[run_id]["clicks"]) + 1
        elif ev == "lead":
            bucket[run_id]["leads"] = float(bucket[run_id]["leads"]) + 1
        elif ev == "sale":
            bucket[run_id]["sales"] = float(bucket[run_id]["sales"]) + 1
            bucket[run_id]["revenue"] = float(bucket[run_id]["revenue"]) + float(e.get("value", 0.0) or 0.0)

    rows: list[dict] = []
    for run_id, s in bucket.items():
        manifest = m_by_id.get(run_id, {})
        if not manifest and run_id in alias_map:
            manifest = m_by_id.get(alias_map[run_id], {})
        quality = float(manifest.get("checks", {}).get("qa_metrics", {}).get("quality_score", 0.0))
        qa_passed = bool(manifest.get("checks", {}).get("qa_passed", False))
        clicks = float(s["clicks"])
        leads = float(s["leads"])
        sales = float(s["sales"])
        revenue = float(s["revenue"])
        tier_counts = (
            s["tier_counts"] if isinstance(s["tier_counts"], dict) else {"live": 0, "imported": 0, "synthetic": 0}
        )
        score = (revenue * 1.0) + (sales * 20.0) + (leads * 5.0) + (clicks * 1.0) + (quality * 0.1)
        primary_tier = max(tier_counts, key=lambda k: int(tier_counts.get(k, 0)))
        rows.append(
            {
                "run_id": run_id,
                "style": str(manifest.get("inputs", {}).get("style", "unknown")),
                "topic": str(manifest.get("inputs", {}).get("topic_text", "")),
                "clicks": int(clicks),
                "leads": int(leads),
                "sales": int(sales),
                "revenue": round(revenue, 2),
                "quality_score": round(quality, 2),
                "qa_passed": qa_passed,
                "data_quality_tier": primary_tier,
                "tier_counts": tier_counts,
                "profit_score": round(score, 2),
            }
        )
    rows.sort(key=lambda x: (x["profit_score"], x["revenue"], x["sales"]), reverse=True)
    return rows


def _build(
    events: list[dict], manifests: list[dict], tier_filter: str = "all", alias_map: dict[str, str] | None = None
) -> dict:
    tier_filter = str(tier_filter or "all").strip().lower()
    if tier_filter not in {"all", "live", "imported", "synthetic"}:
        tier_filter = "all"
    filtered_events = events
    if tier_filter != "all":
        filtered_events = [e for e in events if _normalize_tier(e.get("data_quality_tier")) == tier_filter]

    tier_counts = {"live": 0, "imported": 0, "synthetic": 0}
    for e in events:
        tier_counts[_normalize_tier(e.get("data_quality_tier"))] += 1
    live_events_total = int(tier_counts["live"])
    imported_events_total = int(tier_counts["imported"])
    synthetic_events_total = int(tier_counts["synthetic"])

    clicks = sum(1 for e in filtered_events if e.get("event") == "click")
    leads = sum(1 for e in filtered_events if e.get("event") == "lead")
    sales = sum(1 for e in filtered_events if e.get("event") == "sale")
    revenue = sum(float(e.get("value", 0.0) or 0.0) for e in filtered_events if e.get("event") == "sale")
    run_ids = sorted({str(e.get("run_id", "")).strip() for e in filtered_events if str(e.get("run_id", "")).strip()})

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
    per_run = _per_run_stats(filtered_events, manifests, alias_map=alias_map)
    winners = per_run[:5]

    return {
        "events_total": len(filtered_events),
        "events_total_all_tiers": len(events),
        "tier_filter": tier_filter,
        "tier_counts": tier_counts,
        "live_events_total": live_events_total,
        "imported_events_total": imported_events_total,
        "synthetic_events_total": synthetic_events_total,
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
        "top_winners": winners,
        "blockers": blockers,
        "actions": actions[:10],
    }


def _write_md(path: Path, p: dict) -> None:
    lines = [
        "# Conversion Report",
        "",
        f"- events_total: {p['events_total']}",
        f"- events_total_all_tiers: {p.get('events_total_all_tiers', p['events_total'])}",
        f"- tier_filter: {p.get('tier_filter', 'all')}",
        f"- live/imported/synthetic: {p.get('live_events_total', 0)}/{p.get('imported_events_total', 0)}/{p.get('synthetic_events_total', 0)}",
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
    parser.add_argument(
        "--tier-filter",
        default="all",
        choices=["all", "live", "imported", "synthetic"],
        help="Only include events of selected data quality tier.",
    )
    parser.add_argument("--json-out", default="output/autopilot/conversion_report.json")
    parser.add_argument("--md-out", default="output/autopilot/conversion_report.md")
    args = parser.parse_args()

    root = _repo_root()
    events = _collect_events(root / args.events, args.window)
    manifests = _collect_manifests(root / "dist", args.window)
    manifests = _augment_manifests_for_events(root / "dist", manifests, events)
    aliases = _collect_recovery_aliases(root / "dist")
    payload = _build(events, manifests, tier_filter=args.tier_filter, alias_map=aliases)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
