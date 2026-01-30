import asyncio
import sys
from pathlib import Path

# Add root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from src.utils.telegram_client import get_telegram_client


async def test_alert():
    client = get_telegram_client()
    print(f"Testing Telegram Alert with Token: {client.token[:10]}... and Chat ID: {client.chat_id}")

    result = await client.send_alert(
        "SYSTEM_INITIALIZATION",
        "VO3LK3R System ist nun voll operational.\n\n"
        "✅ Telegram Ops: Aktiv\n"
        "✅ Chat-ID: Verknüpft\n"
        "🚀 Training: In Progress",
    )

    if "ok" in result and result["ok"]:
        print("✅ Test-Alert erfolgreich gesendet!")
    else:
        print(f"❌ Fehler beim Senden: {result}")


if __name__ == "__main__":
    asyncio.run(test_alert())
