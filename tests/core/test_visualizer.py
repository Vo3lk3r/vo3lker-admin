from __future__ import annotations

from types import SimpleNamespace

from src.utils.visualizer import WorkflowVisualizer


def test_generate_mermaid_handles_invalid_results_and_dependencies(tmp_path, monkeypatch):
    viz = WorkflowVisualizer()
    nodes = {
        "A agent": SimpleNamespace(depends_on=["B-agent"], requires_approval=False),
        "B-agent": SimpleNamespace(depends_on="bad", requires_approval=True),
    }
    results = {
        "A agent": {"status": "success", "duration": "bad-number", "routing": {"tier": "fast", "model": "m1"}},
        "B-agent": "bad-shape",
    }

    calls = []
    monkeypatch.setattr(viz, "save_mermaid", lambda code, path: calls.append((code, path)))
    code = viz.generate_mermaid(nodes, workflow_name="../bad name", results=results)

    assert "graph TD" in code
    assert "A_agent" in code
    assert "B_agent" in code
    assert "B_agent --> A_agent" in code
    assert calls
    assert calls[0][1].endswith("docs/workflows/.._bad_name.mermaid")


def test_generate_mermaid_creates_unique_node_ids():
    viz = WorkflowVisualizer()
    nodes = {
        "node-a": SimpleNamespace(depends_on=[], requires_approval=False),
        "node a": SimpleNamespace(depends_on=["node-a"], requires_approval=False),
    }
    code = viz.generate_mermaid(nodes, workflow_name=None, results={})
    assert "node_a[" in code
    assert "node_a_2[" in code
    assert "node_a --> node_a_2" in code
