"""
Phase 121: Visual Workflow Debugging.
Generates Mermaid diagrams for agent dependency graphs.
"""

import logging
import os
from typing import Any

logger = logging.getLogger("WorkflowVisualizer")


class WorkflowVisualizer:
    """
    Utility for visualizing complex multi-agent workflows.
    """

    def generate_mermaid(
        self, agent_nodes: dict[str, Any], workflow_name: str | None = None, results: dict[str, Any] | None = None
    ) -> str:
        """
        Generates a Mermaid flowchart string from a dictionary of AgentNodes.
        Includes optional execution results (status, duration).
        """
        lines = ["graph TD"]
        if workflow_name:
            lines.insert(0, f"%% Workflow: {workflow_name}")

        # 1. Define nodes and their styles
        for name, node in agent_nodes.items():
            status = "pending"
            duration = ""
            routing_tag = ""
            if results and name in results:
                res = results[name]
                status = res.get("status", "unknown")
                duration = f"<br/>({res.get('duration', 0):.2f}s)" if "duration" in res else ""

                # PHASE 125: Routing info
                routing = res.get("routing")
                if routing:
                    tier = routing.get("tier", "unknown")
                    model = routing.get("model", "unknown")
                    routing_tag = f"<br/>[{tier.upper()}: {model}]"

            # Label formatting
            label = f"{name}{duration}{routing_tag}"
            if getattr(node, "requires_approval", False):
                lines.append(f"    {name}{{{label} <br/>(Approval Required)}}")
            else:
                lines.append(f"    {name}[{label}]")

            # Status styling
            if status == "success":
                lines.append(f"    style {name} fill:#9f9,stroke:#333,stroke-width:2px")
            elif status == "failure":
                lines.append(f"    style {name} fill:#f99,stroke:#333,stroke-width:4px")
            elif status == "waiting_approval":
                lines.append(f"    style {name} fill:#f96,stroke:#333,stroke-width:2px")
            elif status == "skipped":
                lines.append(f"    style {name} fill:#ccc,stroke:#999,stroke-dasharray: 5 5")

            # 2. Define edges (dependencies)
            dependencies = getattr(node, "depends_on", [])
            for dep in dependencies:
                # Only show dependencies that are also in the current view
                if dep in agent_nodes:
                    lines.append(f"    {dep} --> {name}")

        mermaid_code = "\n".join(lines)

        # Auto-save for debugging
        if workflow_name:
            os.makedirs("docs/workflows", exist_ok=True)
            self.save_mermaid(mermaid_code, f"docs/workflows/{workflow_name}.mermaid")

        return mermaid_code

    def save_mermaid(self, mermaid_code: str, output_path: str):
        """Saves mermaid code to a file."""
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(mermaid_code)
            logger.info(f"PHASE 121: Mermaid graph saved to {output_path}")
        except Exception as e:
            logger.error(f"Failed to save mermaid graph: {e}")


_visualizer = None


def get_visualizer() -> WorkflowVisualizer:
    global _visualizer
    if _visualizer is None:
        _visualizer = WorkflowVisualizer()
    return _visualizer
