from __future__ import annotations

import pytest

from src.utils import telegram_client as tc


class _Resp:
    def __init__(self, payload=None, text="ok", status_code=200, json_raises=False):
        self._payload = payload
        self.text = text
        self.status_code = status_code
        self._json_raises = json_raises

    def raise_for_status(self):
        if self.status_code >= 400:
            raise tc.httpx.HTTPStatusError("bad", request=None, response=self)

    def json(self):
        if self._json_raises:
            raise ValueError("bad json")
        return self._payload


class _Client:
    def __init__(self, resp):
        self.resp = resp

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def request(self, *_args, **_kwargs):
        return self.resp


def _make_client(token="t", chat_id="c"):
    c = object.__new__(tc.TelegramClient)
    c.token = token
    c.chat_id = chat_id
    c.base_url = f"https://api.telegram.org/bot{token}"
    c._initialized = True
    return c


@pytest.mark.asyncio
async def test_send_message_requires_chat_id():
    client = _make_client(token="t", chat_id="")
    out = await client.send_message("hello")
    assert out["error"] == "No chat_id available"


@pytest.mark.asyncio
async def test_request_handles_non_json_success(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tc.httpx, "AsyncClient", lambda: _Client(_Resp(payload=None, text="plain", json_raises=True)))
    client = _make_client()
    out = await client._request("POST", "sendMessage", {"x": 1})
    assert out["ok"] is False
    assert out["error"] == "Invalid JSON response"


@pytest.mark.asyncio
async def test_request_handles_http_error_without_json(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        tc.httpx,
        "AsyncClient",
        lambda: _Client(_Resp(payload=None, text="forbidden", status_code=403, json_raises=True)),
    )
    client = _make_client()
    out = await client._request("POST", "sendMessage", {"x": 1})
    assert out["ok"] is False
    assert out["error_code"] == 403
