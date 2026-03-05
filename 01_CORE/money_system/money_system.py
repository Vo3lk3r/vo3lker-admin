from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from affiliate_engine import track_affiliate_revenue
from checkout_engine import process_payments
from conversion_engine import optimize_conversions
from customer_engine import manage_customers
from funnel_engine import manage_funnels
from offer_engine import create_offers
from pricing_engine import optimize_pricing
from product_engine import create_digital_products
from profit_engine import calculate_profit
from retention_engine import improve_retention
from revenue_analytics import analyze_revenue
from subscription_engine import manage_subscriptions
from traffic_monetizer import monetize_traffic
from upsell_engine import run_upsells

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "money.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _sample_data() -> dict:
  return {
    "visitors": 21000,
    "orders": 430,
    "avg_order_value": 64.0,
    "payment_failure_rate": 0.06,
    "affiliate_orders": 82,
    "affiliate_commission_rate": 0.21,
    "active_subscriptions": 720,
    "new_subscriptions": 110,
    "churn_rate": 0.033,
    "active_customers": 2900,
    "retention_30d": 37.0,
  }


def _persist(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return path


def run_money_system() -> dict:
  _log("money system run started")
  raw = _sample_data()
  offers = create_offers()
  pricing = optimize_pricing(offers, demand_factor=1.03)
  funnels = manage_funnels(pricing)
  products = create_digital_products()
  checkout = process_payments(raw)
  conversions = optimize_conversions(checkout, funnels)
  affiliate = track_affiliate_revenue(raw)
  upsells = run_upsells(checkout)
  subscriptions = manage_subscriptions(raw)
  traffic = monetize_traffic(raw, pricing)
  retention = improve_retention(raw)
  customers = manage_customers(raw, conversions)
  revenue = analyze_revenue(checkout, affiliate, upsells, subscriptions)
  profit = calculate_profit(revenue, products)

  strategy_feed = _persist(
    WORKSPACE_ROOT / "01_CORE" / "strategy" / "money_system_feed.json",
    {
      "offers": offers,
      "pricing": pricing,
      "funnels": funnels,
      "products": products,
      "checkout": checkout,
      "conversions": conversions,
      "affiliate": affiliate,
      "upsells": upsells,
      "subscriptions": subscriptions,
      "traffic": traffic,
      "retention": retention,
      "customers": customers,
      "revenue": revenue,
      "profit": profit,
    },
  )
  _persist(BASE_DIR / "data" / "latest_money_run.json", revenue)

  result = {
    "offers": offers,
    "pricing": pricing,
    "funnels": funnels,
    "products": products,
    "checkout": checkout,
    "conversions": conversions,
    "affiliate": affiliate,
    "upsells": upsells,
    "subscriptions": subscriptions,
    "traffic": traffic,
    "retention": retention,
    "customers": customers,
    "revenue": revenue,
    "profit": profit,
    "strategy_feed": str(strategy_feed),
  }
  _log(
    "money system run completed "
    f"revenue={revenue['total_revenue']} "
    f"profit={profit['profit']} "
    f"conversion={conversions['conversion_rate']}"
  )
  return result


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Money System")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_money_system()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"total_revenue: {result['revenue']['total_revenue']}")
  print(f"profit_margin: {result['profit']['margin_percent']}")
  print(f"conversion_rate: {result['conversions']['conversion_rate']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
