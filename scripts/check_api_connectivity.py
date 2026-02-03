import asyncio
import os
from typing import Any

import requests
from dotenv import load_dotenv

# Load .env file
load_dotenv()


# Mock settings loading for this standalone check
def get_env_keys() -> dict[str, str]:
    return {
        "AZURE_OPENAI_API_KEY": os.getenv("AZURE_OPENAI_API_KEY", ""),
        "AZURE_OPENAI_ENDPOINT": os.getenv("AZURE_OPENAI_ENDPOINT", ""),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
        "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "STRIPE_API_KEY": os.getenv("STRIPE_API_KEY", ""),
        "GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", ""),
        "DIGISTORE24_API_KEY": os.getenv("DIGISTORE24_API_KEY", ""),
        "YOUTUBE_API_KEY": os.getenv("YOUTUBE_API_KEY", os.getenv("YT_API_KEY", "")),
    }


async def check_azure_openai(endpoint: str, api_key: str) -> dict[str, Any]:
    if not endpoint or not api_key:
        return {"status": "SKIPPED", "message": "Missing endpoint or API key"}

    # Simple model list call as a check
    url = f"{endpoint.rstrip('/')}/openai/models?api-version=2024-08-01-preview"
    headers = {"api-key": api_key}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return {"status": "OK", "message": "Connection successful"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}: {response.text[:100]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_openai(api_key: str) -> dict[str, Any]:
    if not api_key:
        return {"status": "SKIPPED", "message": "Missing API key"}

    url = "https://api.openai.com/v1/models"
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return {"status": "OK", "message": "Connection successful"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}: {response.text[:100]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_telegram(bot_token: str) -> dict[str, Any]:
    if not bot_token:
        return {"status": "SKIPPED", "message": "Missing bot token"}

    url = f"https://api.telegram.org/bot{bot_token}/getMe"

    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("ok"):
                return {"status": "OK", "message": f"Bot @{data['result'].get('username')} is active"}
            return {"status": "FAILED", "message": f"Telegram Error: {data.get('description')}"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_stripe(api_key: str) -> dict[str, Any]:
    if not api_key:
        return {"status": "SKIPPED", "message": "Missing API key"}

    url = "https://api.stripe.com/v1/balance"
    auth = (api_key, "")

    try:
        response = requests.get(url, auth=auth, timeout=10)
        if response.status_code == 200:
            return {"status": "OK", "message": "Connection successful"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}: {response.text[:100]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_github(token: str) -> dict[str, Any]:
    if not token:
        return {"status": "SKIPPED", "message": "Missing GITHUB_TOKEN"}

    url = "https://api.github.com/user"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            user = response.json().get("login", "unknown")
            return {"status": "OK", "message": f"Authenticated as {user}"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}: {response.text[:100]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_digistore24(api_key: str) -> dict[str, Any]:
    if not api_key:
        return {"status": "SKIPPED", "message": "Missing API key"}

    url = "https://www.digistore24.com/affiliate/account/"
    headers = {"X-API-Key": api_key}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return {"status": "OK", "message": "Connection successful"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def check_youtube(api_key: str) -> dict[str, Any]:
    if not api_key:
        return {"status": "SKIPPED", "message": "Missing API key"}

    url = "https://www.googleapis.com/youtube/v3/videos"
    params = {"part": "snippet", "chart": "mostPopular", "key": api_key}

    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            return {"status": "OK", "message": "Connection successful"}
        else:
            return {"status": "FAILED", "message": f"HTTP {response.status_code}: {response.text[:100]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


async def run_checks():
    keys = get_env_keys()
    results = {}

    print("--- API Key Connectivity Check ---")

    results["Azure OpenAI"] = await check_azure_openai(keys["AZURE_OPENAI_ENDPOINT"], keys["AZURE_OPENAI_API_KEY"])
    results["Standard OpenAI"] = await check_openai(keys["OPENAI_API_KEY"])
    results["Telegram Bot"] = await check_telegram(keys["TELEGRAM_BOT_TOKEN"])
    results["Stripe"] = await check_stripe(keys["STRIPE_API_KEY"])
    results["GitHub"] = await check_github(keys["GITHUB_TOKEN"])
    results["Digistore24"] = await check_digistore24(keys["DIGISTORE24_API_KEY"])
    results["YouTube"] = await check_youtube(keys["YOUTUBE_API_KEY"])

    for service, res in results.items():
        status = res["status"]
        msg = res["message"]
        color = ""
        if status == "OK":
            print(f"✅ {service}: {status} - {msg}")
        elif status == "SKIPPED":
            print(f"⚪ {service}: {status} - {msg}")
        else:
            print(f"❌ {service}: {status} - {msg}")


if __name__ == "__main__":
    asyncio.run(run_checks())
