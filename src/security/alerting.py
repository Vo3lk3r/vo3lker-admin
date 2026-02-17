import httpx
import structlog

from src.security.secret_manager import secrets

logger = structlog.get_logger(__name__)


class AlertManager:
    """
    Central Alerting System for VO3LK3R OS.
    Supports Slack and Telegram via Webhooks retrieved from SecretManager.
    """

    def __init__(self):
        self.slack_webhook = secrets.get_secret("alerting", "slack_webhook")
        self.telegram_bot_token = secrets.get_secret("alerting", "telegram_token")
        self.telegram_chat_id = secrets.get_secret("alerting", "telegram_chat_id")

    async def send_alert(self, message: str, level: str = "INFO") -> dict[str, bool]:
        """
        Sends an alert to all configured channels.
        """
        safe_level = str(level or "INFO").upper()
        safe_message = str(message or "").strip()
        prefix = f"🚨 [{safe_level}] VO3LK3R_SYSTEM_ALERT: "
        full_message = f"{prefix}\n{safe_message}"
        sent = {"slack": False, "telegram": False}

        # 1. Slack Alert
        if self.slack_webhook:
            try:
                async with httpx.AsyncClient() as client:
                    await client.post(self.slack_webhook, json={"text": full_message})
                logger.info("slack_alert_sent", level=safe_level)
                sent["slack"] = True
            except Exception as e:
                logger.error("slack_alert_failed", error=str(e))

        # 2. Telegram Alert
        if self.telegram_bot_token and self.telegram_chat_id:
            try:
                url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
                async with httpx.AsyncClient() as client:
                    await client.post(url, json={"chat_id": self.telegram_chat_id, "text": full_message})
                logger.info("telegram_alert_sent", level=safe_level)
                sent["telegram"] = True
            except Exception as e:
                logger.error("telegram_alert_failed", error=str(e))

        if not self.slack_webhook and not (self.telegram_bot_token and self.telegram_chat_id):
            logger.warning("no_alert_channels_configured", message=safe_message)

        return sent


# Global instance
alert_manager = AlertManager()
