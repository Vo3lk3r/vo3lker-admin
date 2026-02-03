"""
Integration tests for meta_governor_runner.py

Target: 6-8 tests covering classify → risk → gate → route → write/report → audit
Expected coverage gain: +2.0-2.5% (178 lines of runner code)
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.meta_governor_runner import (
    classify,
    compute_risk,
    load_yaml_like,
    run,
)


@pytest.fixture
def minimal_intake() -> dict:
    """Minimal intake for happy path testing."""
    return {
        "case_id": "TEST_2026_MINIMAL",
        "timestamp": "2026-01-09T12:00:00Z",
        "request": "Test request",
        "context": "",
        "assets": [],
        "flags": {},
    }


@pytest.fixture
def behoerden_intake() -> dict:
    """Intake with Behörden keywords (should trigger gate=True)."""
    return {
        "case_id": "TEST_2026_BEHOERDEN",
        "timestamp": "2026-01-09T12:00:00Z",
        "request": "Jobcenter Anhörung Bescheid Frist beachten",
        "context": "Ich habe einen Widerspruch zum Jobcenter",
        "assets": ["doc1.pdf", "doc2.pdf"],
        "flags": {"deadline_present": True, "legal_document": True},
    }


@pytest.fixture
def minimal_config_yaml(tmp_path: Path) -> Path:
    """Create a minimal meta_governor_config.yaml for testing."""
    config_content = """
gates:
    hard_categories: [BEHOERDEN, TECH_CRITICAL]
    thresholds:
        legal: 6
        financial: 7
        security: 8

routing:
    map:
        BEHOERDEN: [LEGAL_AGENT, EXPERT_REVIEW]
        FINANZEN: [FINANCE_AGENT, AUDITOR]
        TECH: [DEVOPS_AGENT]
        GENERAL: [GENERALIST]
    fallback: [GENERALIST]
"""
    cfg_path = tmp_path / "meta_governor_config.yaml"
    cfg_path.write_text(config_content, encoding="utf-8")
    return cfg_path


class TestMinimalCaseHappyPath:
    """Test: Minimal intake → run → all artifacts created"""

    def test_run_minimal_case_happy_path(self, tmp_path: Path, minimal_intake: dict, minimal_config_yaml: Path) -> None:
        """Minimaler Intake → alle erforderlichen Artefakte entstehen."""
        # Arrange
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(minimal_intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert - all artifacts exist
        assert (out_dir / "classification.json").exists()
        assert (out_dir / "routing.json").exists()
        assert (out_dir / "gate.json").exists()
        assert (out_dir / "risk_matrix.md").exists()
        assert (out_dir / "run_report.md").exists()
        assert (out_dir / "audit.jsonl").exists()

        # Verify classification
        cls = json.loads((out_dir / "classification.json").read_text(encoding="utf-8"))
        assert cls["case_id"] == "TEST_2026_MINIMAL"
        assert "category" in cls
        assert isinstance(cls["confidence"], float)
        assert 0.0 <= cls["confidence"] <= 1.0

        # Verify routing
        routing = json.loads((out_dir / "routing.json").read_text(encoding="utf-8"))
        assert routing["case_id"] == "TEST_2026_MINIMAL"
        assert "primary_agents" in routing
        assert isinstance(routing["primary_agents"], list)
        assert len(routing["primary_agents"]) > 0

        # Verify gate
        gate = json.loads((out_dir / "gate.json").read_text(encoding="utf-8"))
        assert gate["case_id"] == "TEST_2026_MINIMAL"
        assert isinstance(gate["gate"], bool)
        assert "risk" in gate
        assert "reasons" in gate

        # Verify risk matrix markdown
        risk_md = (out_dir / "risk_matrix.md").read_text(encoding="utf-8")
        assert "Risk Matrix" in risk_md
        assert "TEST_2026_MINIMAL" in risk_md

        # Verify run report markdown
        run_report = (out_dir / "run_report.md").read_text(encoding="utf-8")
        assert "Run Report" in run_report
        assert "TEST_2026_MINIMAL" in run_report

        # Verify audit.jsonl
        audit_lines = (out_dir / "audit.jsonl").read_text(encoding="utf-8").strip().split("\n")
        assert len(audit_lines) >= 3  # classification, gate_decision, routing
        audit_events = [json.loads(line) for line in audit_lines]
        event_types = {e.get("event_type") for e in audit_events}
        assert "classification" in event_types
        assert "gate_decision" in event_types
        assert "routing" in event_types


class TestGateBehavior:
    """Test: Gate logic with various triggers"""

    def test_gate_true_for_behoerden_keywords(
        self, tmp_path: Path, behoerden_intake: dict, minimal_config_yaml: Path
    ) -> None:
        """Jobcenter/Frist/Bescheid Keywords → Gate TRUE + 'Hard category' reason."""
        # Arrange
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(behoerden_intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        gate = json.loads((out_dir / "gate.json").read_text(encoding="utf-8"))
        assert gate["gate"] is True, "Gate should be TRUE for Behörden category"

        # Verify reasons contain hard category mention
        reasons_str = " ".join(gate["reasons"])
        assert "Hard category" in reasons_str or "BEHOERDEN" in reasons_str, (
            f"Expected hard category reason, got: {reasons_str}"
        )

        # Verify classification is BEHOERDEN
        cls = json.loads((out_dir / "classification.json").read_text(encoding="utf-8"))
        assert cls["category"] == "BEHOERDEN"

    def test_low_confidence_triggers_gate(self, tmp_path: Path, minimal_config_yaml: Path) -> None:
        """Confidence < 0.70 → Gate TRUE."""
        # Arrange - create intake with ambiguous content (no clear keywords)
        intake = {
            "case_id": "TEST_2026_LOW_CONF",
            "timestamp": "2026-01-09T12:00:00Z",
            "request": "xyz abc foo bar",  # No keywords → low confidence
            "context": "some random text",
            "assets": [],
            "flags": {},
        }
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        cls = json.loads((out_dir / "classification.json").read_text(encoding="utf-8"))
        gate = json.loads((out_dir / "gate.json").read_text(encoding="utf-8"))

        if cls["confidence"] < 0.70:
            assert gate["gate"] is True, "Gate should be TRUE when confidence < 0.70"
            assert any("confidence" in r.lower() for r in gate["reasons"]), (
                f"Expected confidence reason, got: {gate['reasons']}"
            )


class TestRoutingSelection:
    """Test: Routing map selects correct agents by category"""

    @pytest.mark.parametrize(
        "request_text,expected_category,expected_agents",
        [
            ("Jobcenter Bescheid Frist", "BEHOERDEN", ["LEGAL_AGENT", "EXPERT_REVIEW"]),
            ("GitHub Actions Deploy Workflow", "TECH", ["DEVOPS_AGENT"]),
            ("Rechnung Steuer Vertrag", "FINANZEN", ["FINANCE_AGENT", "AUDITOR"]),
        ],
    )
    def test_routing_map_selects_agents(
        self,
        tmp_path: Path,
        minimal_config_yaml: Path,
        request_text: str,
        expected_category: str,
        expected_agents: list,
    ) -> None:
        """Kategorie → korrekte Primary Agents über routing.map."""
        # Arrange
        intake = {
            "case_id": f"TEST_ROUTE_{expected_category}",
            "timestamp": "2026-01-09T12:00:00Z",
            "request": request_text,
            "context": "",
            "assets": [],
            "flags": {},
        }
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        cls = json.loads((out_dir / "classification.json").read_text(encoding="utf-8"))
        routing = json.loads((out_dir / "routing.json").read_text(encoding="utf-8"))

        assert cls["category"] == expected_category, f"Expected category {expected_category}, got {cls['category']}"
        assert routing["primary_agents"] == expected_agents, (
            f"Expected agents {expected_agents}, got {routing['primary_agents']}"
        )


class TestAuditEvents:
    """Test: audit.jsonl contains required event types"""

    def test_audit_contains_required_event_types(
        self, tmp_path: Path, minimal_intake: dict, minimal_config_yaml: Path
    ) -> None:
        """audit.jsonl enthält mindestens classification/gate_decision/routing Events."""
        # Arrange
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(minimal_intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        audit_path = out_dir / "audit.jsonl"
        assert audit_path.exists()

        audit_lines = audit_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(audit_lines) >= 3, f"Expected at least 3 audit events, got {len(audit_lines)}"

        audit_events = [json.loads(line) for line in audit_lines]
        event_types = {e.get("event_type") for e in audit_events}

        required_types = {"classification", "gate_decision", "routing"}
        assert required_types.issubset(event_types), (
            f"Missing event types. Expected {required_types}, got {event_types}"
        )

        # Verify each event has required fields
        for event in audit_events:
            assert "ts" in event, "Event missing 'ts' field"
            assert "case_id" in event, "Event missing 'case_id' field"
            assert "event_type" in event, "Event missing 'event_type' field"
            assert "actor" in event, "Event missing 'actor' field"


class TestDeterminism:
    """Test: Same input → same outputs (except timestamps)"""

    def test_determinism_same_input_same_outputs_except_timestamps(
        self, tmp_path: Path, behoerden_intake: dict, minimal_config_yaml: Path
    ) -> None:
        """Run zweimal mit identischem Intake → classification/gate/routing identisch (außer Timestamps)."""
        # Arrange
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(behoerden_intake, ensure_ascii=False), encoding="utf-8")

        # Act - first run
        out_dir1 = tmp_path / "output1"
        run(intake_path=intake_path, out_dir=out_dir1, config_path=minimal_config_yaml)

        # Act - second run
        out_dir2 = tmp_path / "output2"
        run(intake_path=intake_path, out_dir=out_dir2, config_path=minimal_config_yaml)

        # Assert
        def _strip_timestamps(obj: dict) -> dict:
            """Recursively remove timestamp fields from dict."""
            if not isinstance(obj, dict):
                return obj
            return {k: _strip_timestamps(v) for k, v in obj.items() if k != "ts"}

        # Classification should be identical
        cls1 = json.loads((out_dir1 / "classification.json").read_text(encoding="utf-8"))
        cls2 = json.loads((out_dir2 / "classification.json").read_text(encoding="utf-8"))
        assert _strip_timestamps(cls1) == _strip_timestamps(cls2), "Classifications should match"

        # Gate (without audit timestamps) should be identical
        gate1 = json.loads((out_dir1 / "gate.json").read_text(encoding="utf-8"))
        gate2 = json.loads((out_dir2 / "gate.json").read_text(encoding="utf-8"))
        assert _strip_timestamps(gate1) == _strip_timestamps(gate2), "Gate decisions should match"

        # Routing should be identical
        route1 = json.loads((out_dir1 / "routing.json").read_text(encoding="utf-8"))
        route2 = json.loads((out_dir2 / "routing.json").read_text(encoding="utf-8"))
        assert _strip_timestamps(route1) == _strip_timestamps(route2), "Routing should match"


class TestMissingAssets:
    """Test: Missing assets → open_questions + gate"""

    def test_missing_assets_creates_open_questions_and_gate(self, tmp_path: Path, minimal_config_yaml: Path) -> None:
        """Keine Assets → open_questions nicht leer + Gate TRUE (soft gate)."""
        # Arrange
        intake = {
            "case_id": "TEST_NO_ASSETS",
            "timestamp": "2026-01-09T12:00:00Z",
            "request": "General inquiry without assets",
            "context": "",
            "assets": [],  # No assets!
            "flags": {},
        }
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "output"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        gate = json.loads((out_dir / "gate.json").read_text(encoding="utf-8"))
        assert gate["gate"] is True, "Gate should be TRUE when no assets present"
        assert len(gate["open_questions"]) > 0, "Should have open_questions when no assets"
        assert any("assets" in q.lower() for q in gate["open_questions"]), (
            f"Expected asset question, got: {gate['open_questions']}"
        )


class TestOutputDirCreation:
    """Test: Output directory is created if not exists"""

    def test_outdir_created_if_not_exists(
        self, tmp_path: Path, minimal_intake: dict, minimal_config_yaml: Path
    ) -> None:
        """Output-Dir wird erstellt, wenn nicht vorhanden."""
        # Arrange
        intake_path = tmp_path / "intake.json"
        intake_path.write_text(json.dumps(minimal_intake, ensure_ascii=False), encoding="utf-8")
        out_dir = tmp_path / "deep" / "nested" / "output"  # Does not exist

        assert not out_dir.exists(), "Out dir should not exist before run"

        # Act
        run(intake_path=intake_path, out_dir=out_dir, config_path=minimal_config_yaml)

        # Assert
        assert out_dir.exists(), "Output dir should be created"
        assert (out_dir / "classification.json").exists()


class TestLoadYamlLike:
    """Test: load_yaml_like handles minimal YAML parsing"""

    def test_load_yaml_like_parses_simple_structure(self, tmp_path: Path) -> None:
        """load_yaml_like parses simple key:value structures."""
        # Arrange
        yaml_content = """
gates:
  hard_categories:
    - BEHOERDEN
  thresholds:
    legal: 6

routing:
  map:
    TECH: [DEVOPS]
  fallback: [GENERALIST]
"""
        yaml_path = tmp_path / "config.yaml"
        yaml_path.write_text(yaml_content, encoding="utf-8")

        # Act
        config = load_yaml_like(yaml_path)

        # Assert
        assert "gates" in config
        assert "routing" in config
        assert config["gates"].get("hard_categories") is not None
        assert config["routing"].get("map") is not None


class TestClassify:
    """Test: classify() function directly"""

    def test_classify_returns_required_fields(self, minimal_intake: dict) -> None:
        """classify() returns all required fields."""
        # Act
        result = classify(minimal_intake)

        # Assert
        assert "case_id" in result
        assert "category" in result
        assert "confidence" in result
        assert "labels" in result
        assert "rationale" in result
        assert "signals" in result
        assert isinstance(result["confidence"], float)
        assert 0.0 <= result["confidence"] <= 1.0


class TestRisk:
    """Test: compute_risk() function directly"""

    def test_compute_risk_returns_all_dimensions(self, minimal_intake: dict) -> None:
        """compute_risk() returns all 5 risk dimensions."""
        # Act
        risk = compute_risk(minimal_intake, "GENERAL")

        # Assert
        expected_dims = {"legal", "financial", "public", "security", "operational"}
        assert set(risk.keys()) == expected_dims
        for _k, v in risk.items():
            assert isinstance(v, int)
            assert 0 <= v <= 10

    def test_compute_risk_behoerden_has_high_legal(self, behoerden_intake: dict) -> None:
        """compute_risk() für BEHOERDEN → legal score erhöht."""
        # Act
        risk = compute_risk(behoerden_intake, "BEHOERDEN")

        # Assert
        assert risk["legal"] >= 7, f"Expected legal risk >= 7 for BEHOERDEN, got {risk['legal']}"
