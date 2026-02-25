import os
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

def now():
    return datetime.now(timezone.utc).isoformat()

def http_get(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")

def test_openai(api_key: str):
    url = "https://api.openai.com/v1/models"
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        status, _ = http_get(url, headers=headers)
        return {"ok": status == 200, "http": status, "hint": "OK" if status == 200 else "Unexpected"}
    except urllib.error.HTTPError as e:
        return {"ok": False, "http": e.code, "hint": "Invalid/Revoked or Permission"}
    except Exception as e:
        return {"ok": False, "http": None, "hint": f"Network/Other error: {e.__class__.__name__}"}

def test_github(token: str):
    url = "https://api.github.com/user"
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "vo3lk3r-secrets-audit"}
    try:
        status, _ = http_get(url, headers=headers)
        return {"ok": status == 200, "http": status, "hint": "OK" if status == 200 else "Unexpected"}
    except urllib.error.HTTPError as e:
        return {"ok": False, "http": e.code, "hint": "Invalid/Revoked or Permission"}
    except Exception as e:
        return {"ok": False, "http": None, "hint": f"Network/Other error: {e.__class__.__name__}"}

def test_telegram(bot_token: str):
    url = f"https://api.telegram.org/bot{bot_token}/getMe"
    try:
        status, _ = http_get(url)
        return {"ok": status == 200, "http": status, "hint": "OK" if status == 200 else "Unexpected"}
    except urllib.error.HTTPError as e:
        return {"ok": False, "http": e.code, "hint": "Invalid/Revoked"}
    except Exception as e:
        return {"ok": False, "http": None, "hint": f"Network/Other error: {e.__class__.__name__}"}

def main():
    tests = []
    if os.getenv("OPENAI_API_KEY"):
        tests.append(("OPENAI_API_KEY", test_openai, os.getenv("OPENAI_API_KEY")))
    if os.getenv("GITHUB_TOKEN"):
        tests.append(("GITHUB_TOKEN", test_github, os.getenv("GITHUB_TOKEN")))
    if os.getenv("TELEGRAM_BOT_TOKEN"):
        tests.append(("TELEGRAM_BOT_TOKEN", test_telegram, os.getenv("TELEGRAM_BOT_TOKEN")))

    results = {"testedAt": now(), "results": []}
    for name, fn, secret in tests:
        r = fn(secret)
        results["results"].append({"name": name, **r, "testedAt": now()})
        time.sleep(0.2)

    out_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, f"{datetime.now().strftime('%Y-%m-%d__%H%M%S')}__secrets_status.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print("DONE:", out_file)
    for row in results["results"]:
        print(f"- {row['name']}: ok={row['ok']} http={row['http']} hint={row['hint']}")

if __name__ == "__main__":
    main()
