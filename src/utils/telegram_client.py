from typing import Any

import httpx
import structlog

from src.config import settings
from src.errors import ErrorContext, wrap_exception

logger = structlog.get_logger(__name__)


class TelegramClient:
    """
    Client for interacting with the Telegram Bot API.
    Provides methods for sending alerts and operational notifications.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.token = str(settings.telegram_bot_token or "").strip()
        self.chat_id = str(settings.telegram_chat_id or "").strip()
        self.base_url = f"https://api.telegram.org/bot{self.token}"

        if not self.token:
            logger.warning("TELEGRAM_BOT_TOKEN not configured. Telegram integration will be disabled.")
        if not self.chat_id:
            logger.warning("TELEGRAM_CHAT_ID not configured. Proactive alerts will be disabled.")

        self._initialized = True

    async def _request(self, method: str, endpoint: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """Internal helper for making Telegram API requests."""
        if not self.token:
            return {"error": "Telegram Bot Token missing"}

        url = f"{self.base_url}/{endpoint}"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.request(method, url, json=data)
                response.raise_for_status()
                try:
                    payload = response.json()
                except Exception:
                    payload = {"ok": False, "error": "Invalid JSON response", "text": response.text}
                return payload if isinstance(payload, dict) else {"ok": False, "payload": payload}
            except httpx.HTTPStatusError as e:
                logger.error(f"Telegram API error: {e.response.text}", status_code=e.response.status_code)
                try:
                    payload = e.response.json()
                except Exception:
                    payload = {"ok": False, "error_code": e.response.status_code, "description": e.response.text}
                return payload if isinstance(payload, dict) else {"ok": False, "payload": payload}
            except Exception as e:
                raise wrap_exception(
                    e,
                    context=ErrorContext(
                        file_path="src/utils/telegram_client.py",
                        function_name="_request",
                        affected_data={"url": url, "method": method},
                    ),
                ) from e

    async def send_message(self, text: str, chat_id: str | None = None) -> dict[str, Any]:
        """Sends a text message to a specific chat or the default admin chat."""
        target_chat = str(chat_id or self.chat_id or "").strip()
        if not target_chat:
            logger.error("No chat_id provided and no default TELEGRAM_CHAT_ID configured.")
            return {"error": "No chat_id available"}

        data = {"chat_id": target_chat, "text": str(text or ""), "parse_mode": "Markdown"}
        return await self._request("POST", "sendMessage", data)

    async def send_alert(self, alert_type: str, message: str) -> dict[str, Any]:
        """Specialized method for sending formatted system alerts."""
        emoji = "🚨" if "CRITICAL" in alert_type.upper() else "⚠️"
        formatted_text = f"{emoji} *VO3LK3R ALERT: {alert_type}*\n\n{message}"
        return await self.send_message(formatted_text)


def get_telegram_client() -> TelegramClient:
    """Returns the singleton instance of the TelegramClient."""
    return TelegramClient()
