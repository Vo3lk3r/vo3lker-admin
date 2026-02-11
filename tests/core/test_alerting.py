from __future__ import annotations

import pytest

from src.security.alerting import AlertManager


class _AsyncClientStub:
    def __init__(self, calls):
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json=None):
        self.calls.append((url, json))


@pytest.mark.asyncio
async def test_send_alert_reports_no_channels(monkeypatch):
    vals = {"alerting:slack_webhook": "", "alerting:telegram_token": "", "alerting:telegram_chat_id": ""}
    monkeypatch.setattr("src.security.alerting.secrets.get_secret", lambda ns, key: vals.get(f"{ns}:{key}", ""))
    manager = AlertManager()
    result = await manager.send_alert(None, None)
    assert result == {"slack": False, "telegram": False}


@pytest.mark.asyncio
async def test_send_alert_posts_to_slack_and_telegram(monkeypatch):
    vals = {
        "alerting:slack_webhook": "https://hooks.slack.test",
        "alerting:telegram_token": "tok",
        "alerting:telegram_chat_id": "chat",
    }
    monkeypatch.setattr("src.security.alerting.secrets.get_secret", lambda ns, key: vals.get(f"{ns}:{key}", ""))
    calls = []
    monkeypatch.setattr("src.security.alerting.httpx.AsyncClient", lambda: _AsyncClientStub(calls))
    manager = AlertManager()
    result = await manager.send_alert("hello", "warn")
    assert result == {"slack": True, "telegram": True}
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_send_alert_skips_incomplete_telegram_config(monkeypatch):
    vals = {
        "alerting:slack_webhook": "",
        "alerting:telegram_token": "tok",
        "alerting:telegram_chat_id": "",
    }
    monkeypatch.setattr("src.security.alerting.secrets.get_secret", lambda ns, key: vals.get(f"{ns}:{key}", ""))
    calls = []
    monkeypatch.setattr("src.security.alerting.httpx.AsyncClient", lambda: _AsyncClientStub(calls))
    manager = AlertManager()
    result = await manager.send_alert("hello")
    assert result == {"slack": False, "telegram": False}
    assert calls == []
