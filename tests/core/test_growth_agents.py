from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.agents import growth_agents as ga
from src.agents.base import AgentConfig


class _FakeLLM:
    def __init__(self, available=True, response=None):
        self._available = available
        self._response = response if response is not None else {"content": "ok", "model": "fake"}
        self.calls = 0

    def is_available(self):
        return self._available

    async def generate_async(self, **kwargs):
        self.calls += 1
        return self._response


class _FakeMeta:
    async def create_campaign(self, name: str):
        return {"status": "meta_ok", "name": name}


class _FakeGoogle:
    async def create_campaign(self, name: str):
        return {"status": "google_ok", "name": name}


class _FakeShopify:
    async def get_store_metrics(self):
        return {"total_sales": 1000, "order_count": 10}


@pytest.mark.asyncio
async def test_ads_manager_selects_meta_and_autolaunch(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ga, "LLMClient", lambda: _FakeLLM(response={"content": "creative", "model": "m"}))
    monkeypatch.setattr(ga, "get_meta_ads_connector", lambda: _FakeMeta())
    monkeypatch.setattr(ga, "get_google_ads_connector", lambda: _FakeGoogle())

    agent = ga.AdsManagerAgent(AgentConfig(name="ads", agent_type="ads", goal=""))
    out = await agent._execute({"request": "Launch on Meta/Facebook", "auto_launch": True})
    assert out["platform"] == "meta"
    assert out["creative_draft"] == "creative"
    assert out["integration_result"]["status"] == "meta_ok"


@pytest.mark.asyncio
async def test_ads_manager_handles_non_dict_llm_response(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ga, "LLMClient", lambda: _FakeLLM(response="raw creative string"))
    monkeypatch.setattr(ga, "get_meta_ads_connector", lambda: _FakeMeta())
    monkeypatch.setattr(ga, "get_google_ads_connector", lambda: _FakeGoogle())

    agent = ga.AdsManagerAgent(AgentConfig(name="ads", agent_type="ads", goal=""))
    out = await agent._execute({"request": "google ads", "auto_launch": False})
    assert out["platform"] == "google"
    assert out["creative_draft"] == "raw creative string"
    assert out["integration_result"] == {}


@pytest.mark.asyncio
async def test_revenue_intelligence_parses_json_and_includes_metrics(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        ga, "LLMClient", lambda: _FakeLLM(response={"content": '{"projected_mrr": 9000, "roi_percentage": 210}'})
    )
    monkeypatch.setattr(ga, "get_shopify_connector", lambda: _FakeShopify())
    monkeypatch.setattr(ga, "render", lambda template, **kwargs: f"{template}:{kwargs.get('budget', '')}")

    agent = ga.RevenueIntelligenceAgent(AgentConfig(name="rev", agent_type="rev", goal=""))
    out = await agent._execute({"request": "budget 1000", "AdsManagerAgent.output": {"spend": 100}})
    assert out["projected_mrr"] == 9000
    assert out["roi_percentage"] == 210
    assert out["shopify_metrics"]["order_count"] == 10


@pytest.mark.asyncio
async def test_revenue_intelligence_fallback_on_invalid_json(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ga, "LLMClient", lambda: _FakeLLM(response={"content": "not-json"}))
    monkeypatch.setattr(ga, "get_shopify_connector", lambda: _FakeShopify())
    monkeypatch.setattr(ga, "render", lambda template, **kwargs: template)

    agent = ga.RevenueIntelligenceAgent(AgentConfig(name="rev", agent_type="rev", goal=""))
    out = await agent._execute({"request": "budget 1000"})
    assert out["analysis"] == "Baseline growth predicted."
    assert out["roas"] == 0.0


@pytest.mark.asyncio
async def test_community_manager_returns_static_payload(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ga, "LLMClient", lambda: _FakeLLM())
    monkeypatch.setattr(ga, "get_youtube_connector", lambda: SimpleNamespace())
    monkeypatch.setattr(ga, "get_tiktok_connector", lambda: SimpleNamespace())

    agent = ga.CommunityManagerAgent(AgentConfig(name="community", agent_type="community", goal=""))
    out = await agent._execute({"request": "scan comments"})
    assert out["status"] == "completed"
    assert out["engagement_score"] == 95
