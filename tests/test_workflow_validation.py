from src.orchestration.workflow_validation import validate_workflow


def test_workflow_validation_normalizes_dependencies():
    data = {
        "id": "wf_demo",
        "name": "Demo",
        "description": "test",
        "steps": [
            {"id": "step_1", "agent": "GeneralistAgent", "dependencies": []},
            {"id": "step_2", "agent": "GeneralistAgent", "dependencies": ["step_1"]},
        ],
    }
    result = validate_workflow(data, available_agents={"GeneralistAgent"})
    assert result.ok
    assert result.normalized
    assert result.normalized["steps"][1]["depends_on"] == ["step_1"]


def test_workflow_validation_detects_cycle():
    data = {
        "id": "wf_cycle",
        "name": "Cycle",
        "steps": [
            {"id": "a", "agent": "GeneralistAgent", "depends_on": ["b"]},
            {"id": "b", "agent": "GeneralistAgent", "depends_on": ["a"]},
        ],
    }
    result = validate_workflow(data, available_agents={"GeneralistAgent"})
    assert not result.ok
    assert any("cyclic" in e.lower() for e in result.errors)


def test_workflow_validation_rejects_unknown_agent():
    data = {
        "id": "wf_unknown",
        "name": "Unknown",
        "steps": [{"id": "s1", "agent": "NotARealAgent"}],
    }
    result = validate_workflow(data, available_agents={"GeneralistAgent"})
    assert not result.ok
    assert any("unknown agents" in e.lower() for e in result.errors)
