from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from affiliate_engine import track_affiliate_revenue
from checkout_engine import process_payments
from conversion_optimizer import optimize_conversions
from funnel_engine import manage_funnels
from offer_engine import create_offers
from pricing_engine import optimize_pricing
from product_engine import create_digital_products
from profit_analyzer import optimize_profit
from revenue_analytics import analyze_revenue
from subscription_engine import manage_subscriptions
from upsell_engine import run_upsells

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "revenue.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _sample_sales_data() -> dict:
  return {
    "orders": 380,
    "avg_order_value": 68.0,
    "payment_failure_rate": 0.07,
    "affiliate_orders": 72,
    "affiliate_commission_rate": 0.22,
    "active_subscriptions": 640,
    "new_subscriptions": 95,
    "churn_rate": 0.035,
  }


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_revenue_engine() -> dict:
  _log("revenue run started")
  raw = _sample_sales_data()
  offers = create_offers()
  pricing = optimize_pricing(offers, demand_index=1.04)
  funnels = manage_funnels(pricing)
  products = create_digital_products()
  checkout = process_payments(pricing, raw)
  conversion = optimize_conversions(checkout, funnels)
  affiliate = track_affiliate_revenue(raw)
  upsells = run_upsells(checkout)
  subscriptions = manage_subscriptions(raw)
  revenue = analyze_revenue(checkout, affiliate, upsells, subscriptions)
  profit = optimize_profit(revenue, products)

  strategy_feed = _persist(
    WORKSPACE_ROOT / "01_CORE" / "strategy" / "revenue_feed.json",
    {
      "offers": offers,
      "pricing": pricing,
      "funnels": funnels,
      "products": products,
      "checkout": checkout,
      "conversion": conversion,
      "affiliate": affiliate,
      "upsells": upsells,
      "subscriptions": subscriptions,
      "revenue": revenue,
      "profit": profit,
    },
  )
  _persist(BASE_DIR / "data" / "latest_revenue_run.json", revenue)

  result = {
    "offers": offers,
    "pricing": pricing,
    "funnels": funnels,
    "products": products,
    "checkout": checkout,
    "conversion": conversion,
    "affiliate": affiliate,
    "upsells": upsells,
    "subscriptions": subscriptions,
    "revenue": revenue,
    "profit": profit,
    "strategy_feed": str(strategy_feed),
  }
  _log(
    "revenue run completed "
    f"total_revenue={revenue['total_revenue']} "
    f"margin={profit['margin_percent']} "
    f"conversion={conversion['conversion_rate']}"
  )
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Revenue Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_revenue_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"total_revenue: {result['revenue']['total_revenue']}")
  print(f"profit_margin: {result['profit']['margin_percent']}")
  print(f"conversion_rate: {result['conversion']['conversion_rate']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
