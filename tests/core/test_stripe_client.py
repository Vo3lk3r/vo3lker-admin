from __future__ import annotations

import httpx
import pytest

from src.utils.stripe_client import StripeClient


class _ResponseStub:
    def __init__(self, status_code: int = 200, payload=None, text: str = ""):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.request = httpx.Request("GET", "https://api.stripe.com/v1/test")

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("error", request=self.request, response=self)

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _AsyncClientStub:
    def __init__(self, response: _ResponseStub):
        self._response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def request(self, method, url, headers=None, data=None):
        return self._response


@pytest.mark.asyncio
async def test_request_rejects_empty_endpoint():
    client = StripeClient(api_key="sk_test")
    result = await client._request("GET", "", None)
    assert result["error"] == "Invalid endpoint"


@pytest.mark.asyncio
async def test_request_wraps_non_dict_json(monkeypatch):
    monkeypatch.setattr(
        "src.utils.stripe_client.httpx.AsyncClient", lambda: _AsyncClientStub(_ResponseStub(payload=[]))
    )
    client = StripeClient(api_key="sk_test")
    result = await client._request("GET", "balance", None)
    assert result == {"data": []}


@pytest.mark.asyncio
async def test_request_handles_non_json_http_error(monkeypatch):
    stub = _ResponseStub(status_code=400, payload=ValueError("invalid json"), text="bad request")
    monkeypatch.setattr("src.utils.stripe_client.httpx.AsyncClient", lambda: _AsyncClientStub(stub))

    client = StripeClient(api_key="sk_test")
    result = await client._request("POST", "customers", {"email": "a@b.com"})
    assert result["status_code"] == 400
    assert result["error"] == "bad request"


@pytest.mark.asyncio
async def test_create_customer_requires_email():
    client = StripeClient(api_key="sk_test")
    result = await client.create_customer("  ")
    assert result["error"] == "Email is required"


@pytest.mark.asyncio
async def test_create_usage_record_validates_quantity_and_item_id():
    client = StripeClient(api_key="sk_test")
    result_item = await client.create_usage_record(" ", 1)
    result_qty = await client.create_usage_record("si_123", -1)
    assert result_item["error"] == "subscription_item_id is required"
    assert result_qty["error"] == "quantity must be >= 0"
