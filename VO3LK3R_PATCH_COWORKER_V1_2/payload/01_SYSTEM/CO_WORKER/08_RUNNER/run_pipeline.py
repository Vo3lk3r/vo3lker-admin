#!/usr/bin/env python3
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ForecastInput:
    price_eur: float
    traffic_monthly: int
    conversion_rate: float
    refund_rate: float
    platform_fee_percent: float


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def calc_forecast(fi: ForecastInput) -> dict:
    cr = clamp01(fi.conversion_rate)
    rr = clamp01(fi.refund_rate)
    fee = clamp01(fi.platform_fee_percent)
    gross = fi.price_eur * fi.traffic_monthly * cr
    net = gross * (1 - rr) * (1 - fee)
    return {"gross_revenue": round(gross, 2), "monthly_net": round(net, 2), "yearly_net": round(net * 12, 2)}


def calc_score(f: dict) -> tuple[float, str]:
    cashflow = f.get("cashflow", 0)
    scalability = f.get("scalability", 0)
    reusability = f.get("reusability", 0)
    complexity = f.get("complexity", 0)
    risk = f.get("risk", 0)
    total = cashflow + scalability + reusability - 0.8 * complexity - 1.2 * risk
    total = round(total, 2)
    if total >= 18:
        return total, "green"
    if total >= 12:
        return total, "yellow"
    return total, "red"


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--outdir", default="out")
    args = ap.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    fi = ForecastInput(**data["forecast_input"])
    score, ampel = calc_score(data.get("score_factors", {}))
    fc = calc_forecast(fi)

    decision = {
        "product_name": data.get("product_name", "UNNAMED"),
        "score": score,
        "ampel": ampel,
        "forecast": fc,
        "risk_level": data.get("risk_level", "MEDIUM"),
        "recommendation": "weiter" if ampel == "green" else ("warten" if ampel == "yellow" else "verwerfen"),
        "assumptions": data.get("assumptions", []),
        "sources": data.get("sources", []),
    }

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "decision.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")
    print(json.dumps(decision, indent=2))


if __name__ == "__main__":
    main()
