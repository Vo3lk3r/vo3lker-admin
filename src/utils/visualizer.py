"""
Phase 121: Visual Workflow Debugging.
Generates Mermaid diagrams for agent dependency graphs.
"""

import logging
import os
import re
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
        node_ids: dict[str, str] = {}

        # 1. Define nodes and their styles
        for name, node in (agent_nodes or {}).items():
            node_id = self._to_node_id(name, node_ids.values())
            node_ids[name] = node_id
            status = "pending"
            duration = ""
            routing_tag = ""
            if results and name in results:
                res = results[name]
                if not isinstance(res, dict):
                    res = {}
                status = str(res.get("status", "unknown"))
                duration_val = self._to_float(res.get("duration")) if "duration" in res else None
                duration = f"<br/>({duration_val:.2f}s)" if duration_val is not None else ""

                # PHASE 125: Routing info
                routing = res.get("routing")
                if isinstance(routing, dict):
                    tier = str(routing.get("tier", "unknown"))
                    model = str(routing.get("model", "unknown"))
                    routing_tag = f"<br/>[{tier.upper()}: {model}]"

            # Label formatting
            label = f"{name}{duration}{routing_tag}"
            if getattr(node, "requires_approval", False):
                lines.append(f"    {node_id}{{{label} <br/>(Approval Required)}}")
            else:
                lines.append(f"    {node_id}[{label}]")

            # Status styling
            if status == "success":
                lines.append(f"    style {node_id} fill:#9f9,stroke:#333,stroke-width:2px")
            elif status == "failure":
                lines.append(f"    style {node_id} fill:#f99,stroke:#333,stroke-width:4px")
            elif status == "waiting_approval":
                lines.append(f"    style {node_id} fill:#f96,stroke:#333,stroke-width:2px")
            elif status == "skipped":
                lines.append(f"    style {node_id} fill:#ccc,stroke:#999,stroke-dasharray: 5 5")

            # 2. Define edges (dependencies)
            dependencies = getattr(node, "depends_on", [])
            if not isinstance(dependencies, list):
                dependencies = []
            for dep in dependencies:
                # Only show dependencies that are also in the current view
                if dep in agent_nodes:
                    dep_id = node_ids.get(dep) or self._to_node_id(dep, node_ids.values())
                    node_ids.setdefault(dep, dep_id)
                    lines.append(f"    {dep_id} --> {node_id}")

        mermaid_code = "\n".join(lines)

        # Auto-save for debugging
        if workflow_name:
            os.makedirs("docs/workflows", exist_ok=True)
            safe_name = self._safe_filename(workflow_name)
            self.save_mermaid(mermaid_code, f"docs/workflows/{safe_name}.mermaid")

        return mermaid_code

    def save_mermaid(self, mermaid_code: str, output_path: str):
        """Saves mermaid code to a file."""
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(mermaid_code)
            logger.info(f"PHASE 121: Mermaid graph saved to {output_path}")
        except Exception as e:
            logger.error(f"Failed to save mermaid graph: {e}")

    @staticmethod
    def _safe_filename(name: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name).strip())
        return safe or "workflow"

    @staticmethod
    def _to_float(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_node_id(name: str, existing_ids) -> str:
        base = re.sub(r"[^A-Za-z0-9_]", "_", str(name))
        if not base or base[0].isdigit():
            base = f"n_{base}"
        candidate = base
        suffix = 1
        existing = set(existing_ids)
        while candidate in existing:
            suffix += 1
            candidate = f"{base}_{suffix}"
        return candidate


_visualizer = None


def get_visualizer() -> WorkflowVisualizer:
    global _visualizer
    if _visualizer is None:
        _visualizer = WorkflowVisualizer()
    return _visualizer
