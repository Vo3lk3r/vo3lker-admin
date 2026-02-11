from typing import Any

import httpx
import structlog

from src.config import settings
from src.errors import ErrorContext, wrap_exception

logger = structlog.get_logger(__name__)


class StripeClient:
    """
    Client for interacting with the Stripe API.
    Uses httpx for lightweight integration without the official stripe library.
    """

    BASE_URL = "https://api.stripe.com/v1"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.stripe_api_key
        if not self.api_key:
            logger.warning("Stripe API Key not configured. Stripe integration will be disabled.")

        self.headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/x-www-form-urlencoded"}

    async def _request(self, method: str, endpoint: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """Internal helper for making Stripe API requests."""
        if not self.api_key:
            return {"error": "Stripe API Key missing"}

        normalized_endpoint = str(endpoint or "").lstrip("/")
        if not normalized_endpoint:
            return {"error": "Invalid endpoint"}
        payload = data if isinstance(data, dict) else {}
        url = f"{self.BASE_URL}/{normalized_endpoint}"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.request(method, url, headers=self.headers, data=payload)
                response.raise_for_status()
                body = response.json()
                return body if isinstance(body, dict) else {"data": body}
            except httpx.HTTPStatusError as e:
                logger.error(f"Stripe API error: {e.response.text}", status_code=e.response.status_code)
                try:
                    error_body = e.response.json()
                except Exception:
                    error_body = {"error": e.response.text, "status_code": e.response.status_code}
                return error_body if isinstance(error_body, dict) else {"error": str(error_body)}
            except Exception as e:
                raise wrap_exception(
                    e,
                    context=ErrorContext(
                        file_path="src/utils/stripe_client.py",
                        function_name="_request",
                        affected_data={"url": url, "method": method},
                    ),
                ) from e

    async def create_customer(
        self, email: str, name: str | None = None, metadata: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Creates a new customer in Stripe."""
        normalized_email = str(email or "").strip()
        if not normalized_email:
            return {"error": "Email is required"}
        data = {"email": normalized_email}
        if name:
            data["name"] = name
        if metadata:
            for k, v in metadata.items():
                key = str(k).strip()
                if key:
                    data[f"metadata[{key}]"] = "" if v is None else str(v)

        return await self._request("POST", "customers", data)

    async def create_usage_record(
        self, subscription_item_id: str, quantity: int, action: str = "set"
    ) -> dict[str, Any]:
        """Creates a usage record for metered billing."""
        normalized_item_id = str(subscription_item_id or "").strip()
        if not normalized_item_id:
            return {"error": "subscription_item_id is required"}
        try:
            normalized_quantity = int(quantity)
        except Exception:
            return {"error": "quantity must be an integer"}
        if normalized_quantity < 0:
            return {"error": "quantity must be >= 0"}

        normalized_action = str(action or "set").strip() or "set"
        endpoint = f"subscription_items/{normalized_item_id}/usage_records"
        data = {"quantity": normalized_quantity, "action": normalized_action, "timestamp": "now"}
        return await self._request("POST", endpoint, data)

    async def get_balance(self) -> dict[str, Any]:
        """Retrieves the account balance."""
        return await self._request("GET", "balance")


def get_stripe_client() -> StripeClient:
    return StripeClient()
