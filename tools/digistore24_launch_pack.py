from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _build_payload(base_url: str) -> dict:
    checkout = f"{base_url.rstrip('/')}/offer"
    thank_you = f"{base_url.rstrip('/')}/thank-you"
    delivery = f"{base_url.rstrip('/')}/delivery"
    affiliate = f"{base_url.rstrip('/')}/affiliate-kit"

    digital = {
        "id": "ai_creator_starter_30",
        "type": "digital_product",
        "name": "AI Creator Starter 30",
        "price_eur": 49,
        "target": "new creators who need first monetization system",
        "deliverables": [
            "Playbook PDF",
            "Prompt bundle",
            "90 minute video module",
            "Launch checklist",
        ],
        "core_promise": "publish first monetizable video system in 30 days",
    }
    service = {
        "id": "ai_monetization_audit_90",
        "type": "service",
        "name": "AI Monetization Audit 90",
        "price_eur": 249,
        "format": "live video call + written action plan",
        "duration_min": 90,
        "target": "creators with existing pipeline who need quality and conversion fixes",
        "core_promise": "identify top 3 bottlenecks and give execution roadmap",
    }
    funnel = {
        "checkout_url": checkout,
        "thank_you_url": thank_you,
        "delivery_url": delivery,
        "required_pages": [
            "order form with offer and guarantee summary",
            "thank-you page with immediate next action",
            "delivery page with assets and onboarding",
        ],
    }
    affiliate_kit = {
        "kit_url": affiliate,
        "required_assets": [
            "short pitch copy",
            "3 headline variants",
            "email swipe (1 short, 1 long)",
            "1 image pack for social",
            "faq with objections and answers",
        ],
        "commission_note": "set commission in Digistore24 vendor settings before marketplace release",
    }
    cta_test = {
        "rule": "one CTA per video only",
        "variants": [
            {
                "variant": "A",
                "opening": "Hole dir jetzt das Starter-Playbook und setze es heute um.",
                "pinned_comment": "Link im ersten Kommentar. 1 Schritt: Playbook laden und starten.",
            },
            {
                "variant": "B",
                "opening": "Wenn du ein skalierbares Setup willst, starte mit dem Audit.",
                "pinned_comment": "Audit-Link im Kommentar. Buche den Slot und erhalte den 30-Tage-Plan.",
            },
        ],
        "tracking_window_hours": 48,
        "success_metric_order": [
            "click_to_lead_rate",
            "lead_to_sale_rate",
            "revenue_total",
        ],
    }

    return {
        "generated_at": _now_iso(),
        "mode": "digistore24_launch_pack",
        "products": [digital, service],
        "funnel": funnel,
        "affiliate_kit": affiliate_kit,
        "cta_test": cta_test,
        "next_actions": [
            "create digital product in Digistore24",
            "create service product in Digistore24",
            "set order form + thank-you + delivery links",
            "publish affiliate kit and enable marketplace release",
            "run 48h one-CTA A/B tracking",
        ],
    }


def _to_markdown(payload: dict) -> str:
    digital, service = payload["products"]
    cta_a, cta_b = payload["cta_test"]["variants"]
    lines = [
        "# Digistore24 Launch Pack",
        "",
        f"- generated_at: {payload['generated_at']}",
        "",
        "## Product Stack",
        f"- Digital: {digital['name']} ({digital['price_eur']} EUR)",
        f"- Service: {service['name']} ({service['price_eur']} EUR)",
        "",
        "## Funnel Mapping",
        f"- checkout: {payload['funnel']['checkout_url']}",
        f"- thank_you: {payload['funnel']['thank_you_url']}",
        f"- delivery: {payload['funnel']['delivery_url']}",
        "",
        "## Affiliate Kit",
        f"- kit_url: {payload['affiliate_kit']['kit_url']}",
    ]
    for asset in payload["affiliate_kit"]["required_assets"]:
        lines.append(f"- asset: {asset}")
    lines.extend(
        [
            "",
            "## One CTA A/B (48h)",
            f"- A opening: {cta_a['opening']}",
            f"- B opening: {cta_b['opening']}",
            f"- metric_order: {', '.join(payload['cta_test']['success_metric_order'])}",
            "",
            "## Next 5 Execution Steps",
        ]
    )
    for step in payload["next_actions"]:
        lines.append(f"- {step}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Digistore24 launch pack artifacts.")
    parser.add_argument(
        "--base-url",
        default="https://vo3lk3r.github.io/vo3lker-admin-pages",
        help="Base URL for checkout/thank-you/delivery links.",
    )
    parser.add_argument(
        "--out-dir",
        default="output/autopilot/digistore24",
        help="Output directory for launch artifacts.",
    )
    args = parser.parse_args()

    payload = _build_payload(args.base_url)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "launch_pack.json"
    md_path = out_dir / "launch_pack.md"
    checklist_path = out_dir / "task_checklist.md"

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    md_path.write_text(_to_markdown(payload), encoding="utf-8")
    checklist_path.write_text(
        "\n".join(
            [
                "# Digistore24 Task Checklist",
                "",
                "- [ ] Digitalprodukt in Digistore24 anlegen",
                "- [ ] Dienstleistungsprodukt in Digistore24 anlegen",
                "- [ ] Order Form + Thank You + Delivery Seiten verlinken",
                "- [ ] Affiliate Kit bereitstellen und Marketplace aktivieren",
                "- [ ] 48h One-CTA A/B Tracking laufen lassen",
            ]
        ),
        encoding="utf-8",
    )

    print(str(json_path))
    print(str(md_path))
    print(str(checklist_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
