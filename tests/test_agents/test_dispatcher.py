"""Tests for AgentDispatcher – operate AI agents end-to-end."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from src.agents.dispatcher import (
    AGENT_REGISTRY,
    AgentDispatcher,
    DispatchResult,
    dispatch_sync,
)
from src.agents.implementations import (
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_ssot_root(tmp_path: Path) -> Path:
    """Minimal 01_SYSTEM tree expected by agent implementations."""
    system = tmp_path / "01_SYSTEM"
    registers = system / "registers"
    base = system / "base"
    registers.mkdir(parents=True)
    base.mkdir(parents=True)

    (registers / "legal_cases.csv").write_text(
        "id,title,status,created_at_iso\n"
        "TEST-001,Test Case,Active,2026-01-01T00:00:00Z",
        encoding="utf-8",
    )
    (registers / "tasks.csv").write_text(
        "id,title,status,priority,due_date_iso\n"
        "TASK-1,Task 1,in_progress,high,2026-02-01",
        encoding="utf-8",
    )
    (base / "CONNECTOR_CONFIG.json").write_text(
        json.dumps({"connectors": {"azure_openai": {}, "github": {}}}),
        encoding="utf-8",
    )
    return tmp_path


# ---------------------------------------------------------------------------
# Registry tests
# ---------------------------------------------------------------------------


class TestAgentRegistry:
    def test_all_known_route_names_are_registered(self) -> None:
        expected = {
            "LEGAL_NAVIGATOR",
            "FINANCE_CONTROLLER",
            "DEVOPS_ENGINEER",
            "CONTENT_PRODUCER",
            "FUNNEL_BUILDER",
            "GENERALIST",
        }
        assert set(AGENT_REGISTRY.keys()) == expected

    def test_registry_maps_to_correct_classes(self) -> None:
        assert AGENT_REGISTRY["LEGAL_NAVIGATOR"] is LegalNavigatorAgent
        assert AGENT_REGISTRY["FINANCE_CONTROLLER"] is FinanceControllerAgent
        assert AGENT_REGISTRY["DEVOPS_ENGINEER"] is DevOpsEngineerAgent
        assert AGENT_REGISTRY["CONTENT_PRODUCER"] is ContentProducerAgent
        assert AGENT_REGISTRY["FUNNEL_BUILDER"] is FunnelBuilderAgent
        assert AGENT_REGISTRY["GENERALIST"] is GeneralistAgent


# ---------------------------------------------------------------------------
# Dispatcher construction
# ---------------------------------------------------------------------------


class TestAgentDispatcherInit:
    def test_default_construction(self) -> None:
        dispatcher = AgentDispatcher()
        assert isinstance(dispatcher, AgentDispatcher)

    def test_custom_max_workers(self) -> None:
        dispatcher = AgentDispatcher(max_workers=2)
        assert dispatcher._max_workers == 2

    def test_missing_config_file_still_constructs(self, tmp_path: Path) -> None:
        dispatcher = AgentDispatcher(config_path=tmp_path / "nonexistent.yaml")
        assert isinstance(dispatcher, AgentDispatcher)


# ---------------------------------------------------------------------------
# dispatch() – input validation
# ---------------------------------------------------------------------------


class TestDispatchValidation:
    @pytest.mark.asyncio
    async def test_missing_case_id_raises(self) -> None:
        dispatcher = AgentDispatcher()
        with pytest.raises(ValueError, match="case_id"):
            await dispatcher.dispatch({"request": "some request"})

    @pytest.mark.asyncio
    async def test_missing_request_key_raises(self) -> None:
        dispatcher = AgentDispatcher()
        with pytest.raises(ValueError, match="request"):
            await dispatcher.dispatch({"case_id": "CASE-001"})


# ---------------------------------------------------------------------------
# dispatch() – routing correctness
# ---------------------------------------------------------------------------


class TestDispatchRouting:
    @pytest.mark.asyncio
    async def test_behoerden_routes_to_legal_navigator(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-BEH-001",
                    "request": "Jobcenter Anhörung Widerspruch einlegen",
                    "flags": {},
                }
            )

        assert result.category == "BEHOERDEN"
        assert "LEGAL_NAVIGATOR" in result.agents_run
        legal_result = result.workflow_result.agent_results["LEGAL_NAVIGATOR"]
        assert legal_result.status == "success"

    @pytest.mark.asyncio
    async def test_tech_request_routes_to_devops_engineer(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-TECH-001",
                    "request": "GitHub Actions CI workflow failing, deploy to staging",
                    "flags": {},
                }
            )

        assert result.category == "TECH"
        assert "DEVOPS_ENGINEER" in result.agents_run

    @pytest.mark.asyncio
    async def test_finance_request_routes_to_finance_controller(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-FIN-001",
                    "request": "Rechnung prüfen und Steuer berechnen",
                    "flags": {},
                }
            )

        assert result.category == "FINANZEN"
        assert "FINANCE_CONTROLLER" in result.agents_run

    @pytest.mark.asyncio
    async def test_unknown_category_falls_back_to_generalist(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-GEN-001",
                    "request": "Something completely unrelated without any keywords",
                    "flags": {},
                }
            )

        # Generalist is the fallback agent
        assert "GENERALIST" in result.agents_run
        assert result.workflow_result is not None


# ---------------------------------------------------------------------------
# dispatch() – result shape
# ---------------------------------------------------------------------------


class TestDispatchResultShape:
    @pytest.mark.asyncio
    async def test_result_has_required_fields(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-SHAPE-001",
                    "request": "Deploy docker container to staging",
                    "flags": {},
                }
            )

        assert isinstance(result, DispatchResult)
        assert result.case_id == "CASE-SHAPE-001"
        assert isinstance(result.category, str)
        assert isinstance(result.agents_run, list)
        assert isinstance(result.gate_required, bool)
        assert isinstance(result.gate_reasons, list)
        assert result.workflow_result is not None
        assert isinstance(result.classification, dict)

    @pytest.mark.asyncio
    async def test_classification_contains_confidence(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-CLS-001",
                    "request": "Jobcenter Bescheid anfechten",
                    "flags": {"deadline_present": True},
                }
            )

        assert "confidence" in result.classification
        assert 0.0 <= result.classification["confidence"] <= 1.0

    @pytest.mark.asyncio
    async def test_gate_triggered_for_high_risk_legal(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-GATE-001",
                    "request": "Jobcenter Frist Widerspruch",
                    "flags": {"deadline_present": True, "legal_document": True},
                }
            )

        # BEHOERDEN + deadline_present triggers gate
        assert result.gate_required is True
        assert result.gate_reasons  # at least one reason recorded

    @pytest.mark.asyncio
    async def test_workflow_result_success(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            dispatcher = AgentDispatcher()
            result = await dispatcher.dispatch(
                {
                    "case_id": "CASE-WF-001",
                    "request": "Deploy docker image to registry",
                    "flags": {},
                }
            )

        assert result.workflow_result.success is True
        assert result.workflow_result.total_duration_seconds >= 0


# ---------------------------------------------------------------------------
# dispatch_sync() convenience wrapper
# ---------------------------------------------------------------------------


class TestDispatchSync:
    def test_sync_wrapper_returns_dispatch_result(self, mock_ssot_root: Path) -> None:
        with patch("src.agents.implementations._project_root", return_value=mock_ssot_root):
            result = dispatch_sync(
                {
                    "case_id": "CASE-SYNC-001",
                    "request": "Rechnung über 200 EUR prüfen",
                    "flags": {},
                }
            )

        assert isinstance(result, DispatchResult)
        assert result.case_id == "CASE-SYNC-001"
        assert result.workflow_result.success is True
