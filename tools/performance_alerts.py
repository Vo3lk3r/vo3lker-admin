from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def send_slack_alert(
    webhook_url: str,
    violations: list[str],
    pass_rate: float,
    healing_actions: list[str] | None = None,
    forecast: dict[str, Any] | None = None,
) -> bool:
    """Send a Slack alert using webhook."""
    if not webhook_url:
        print("[ALERT] No webhook URL provided. Skipping alert.")
        return False

    fields = [
        {"title": "Overall Pass Rate", "value": f"{pass_rate:.1%}", "short": True},
        {"title": "Violations", "value": "\n".join([f"• {v}" for v in violations]), "short": False},
    ]

    if healing_actions:
        fields.append(
            {"title": "Self-Healing Actions", "value": "\n".join([f"🛠️ {a}" for a in healing_actions]), "short": False}
        )

    if forecast and forecast.get("slope"):
        slope = forecast["slope"]
        r2 = forecast.get("r_squared", 0.0)
        fields.append({"title": "Trend Prediction", "value": f"Trend: {slope:+.3f}s/run (R²={r2:.2f})", "short": True})

    message = {
        "text": "⚠️ *vo3lkr Performance Governance Alert*",
        "attachments": [
            {"color": "danger", "fields": fields, "footer": "vo3lkr Performance Monitoring", "ts": int(time.time())}
        ],
    }

    try:
        data = json.dumps(message).encode("utf-8")
        req = urllib.request.Request(webhook_url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as response:
            status = response.getcode()
            if status == 200:
                print("[ALERT] Slack notification sent successfully.")
                return True
            else:
                print(f"[ALERT] Slack notification failed with status {status}.")
                return False
    except Exception as e:
        print(f"[ALERT] Error sending Slack notification: {e}")
        # Fallback to mock print for local debugging
        print("[MOCK SLACK] Message content:")
        print(json.dumps(message, indent=2))
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Send performance alerts based on governance violations")
    parser.add_argument("--history", default="output/performance_history.json", help="Path to performance_history.json")
    parser.add_argument("--slack-webhook", help="Slack webhook URL")
    args = parser.parse_args()

    history_path = Path(args.history)
    if not history_path.exists():
        print(f"Error: History file not found: {history_path}")
        return 1

    try:
        history = load_json(history_path)
        runs = history.get("runs", [])
        if not runs:
            print("No runs found in history.")
            return 0

        last_run = runs[-1]
        gov = last_run.get("governance", {})
        violations = last_run.get("governance_violations", [])
        if not violations:
            violations = gov.get("triggers_violated", [])

        pass_rate = last_run.get("eval_pass_rate", 0.0)
        healing_actions = last_run.get("healing_actions", [])
        forecast = gov.get("forecast")

        if violations or healing_actions:
            print(f"Found {len(violations)} violations and {len(healing_actions)} healing actions.")
            webhook_url = args.slack_webhook or os.environ.get("SLACK_WEBHOOK_URL")
            send_slack_alert(webhook_url, violations, pass_rate, healing_actions, forecast)
            return 0
        else:
            print("No governance violations detected in last run. No alert sent.")
            return 0

    except Exception as e:
        print(f"Error checking for alerts: {e}")
        return 1


if __name__ == "__main__":
    import sys

    # Small hack to support env_var in argparse if not present in older versions
    # or just use os.environ directly.
    sys.exit(main())
