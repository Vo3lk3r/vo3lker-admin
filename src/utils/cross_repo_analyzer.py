"""
Phase 110: Cross-Repo Dependency Graph.
Analyzes dependencies and impact across multiple repositories in the ecosystem.
"""

import logging
from pathlib import Path
from typing import Any

from src.config import get_settings

logger = logging.getLogger("CrossRepoAnalyzer")


class CrossRepoAnalyzer:
    """
    Analyzes inter-project dependencies to predict the impact of changes.
    """

    def __init__(self):
        self.settings = get_settings()
        self.repo_root = Path(self.settings.repo_root)
        self.neighbor_repos: list[Path] = []
        self._discover_neighbors()

    def _discover_neighbors(self):
        """
        Discovers sibling repositories in the same parent directory.
        """
        parent_dir = self.repo_root.parent
        for item in parent_dir.iterdir():
            if item.is_dir() and item != self.repo_root:
                # Check if it looks like a repo (has .git or specific marker)
                if (item / ".git").exists() or (item / "pyproject.toml").exists():
                    self.neighbor_repos.append(item)

        logger.info(f"Discovered {len(self.neighbor_repos)} neighbor repositories.")

    def analyze_dependency_graph(self) -> dict[str, Any]:
        """
        Builds a graph of dependencies between this repo and its neighbors.
        """
        graph = {"root": self.repo_root.name, "dependencies": [], "dependents": []}

        # 1. Analyze what THIS repo depends on
        this_deps = self._get_repo_dependencies(self.repo_root)
        for neighbor in self.neighbor_repos:
            if neighbor.name in this_deps:
                graph["dependencies"].append(neighbor.name)

        # 2. Analyze what neighbors depend on THIS repo
        for neighbor in self.neighbor_repos:
            neighbor_deps = self._get_repo_dependencies(neighbor)
            if self.repo_root.name in neighbor_deps:
                graph["dependents"].append(neighbor.name)

        return graph

    def _get_repo_dependencies(self, repo_path: Path) -> list[str]:
        """
        Extracts dependencies from pyproject.toml or requirements.txt.
        """
        deps = []

        # Check pyproject.toml
        pyproject = repo_path / "pyproject.toml"
        if pyproject.exists():
            try:
                # Basic parsing (could use tomllib/toml)
                content = pyproject.read_text(encoding="utf-8")
                # Look for local path dependencies or specific names
                for line in content.split("\n"):
                    if "path =" in line or "name =" in line:
                        parts = line.split("=")
                        if len(parts) > 1:
                            deps.append(parts[1].strip().strip('"').strip("'"))
            except Exception:
                pass

        # Check requirements.txt
        reqs = repo_path / "requirements.txt"
        if reqs.exists():
            try:
                content = reqs.read_text(encoding="utf-8")
                for line in content.split("\n"):
                    line = line.strip()
                    if line and not line.startswith("#"):
                        deps.append(line)
            except Exception:
                pass

        return deps

    def predict_impact(self, modified_files: list[str]) -> dict[str, Any]:
        """
        Predicts which neighbor repos might be impacted by changes to specific files.
        """
        impact_report = {"modified_files": modified_files, "potentially_impacted_repos": []}

        graph = self.analyze_dependency_graph()

        # If any neighbor depends on us, they are potentially impacted
        if graph["dependents"]:
            # Refine this: only impact if modified files are part of the exported interface
            # For now, we assume any change to the root repo might impact dependents
            impact_report["potentially_impacted_repos"] = graph["dependents"]

        return impact_report


# Singleton
_analyzer = None


def get_cross_repo_analyzer():
    global _analyzer
    if _analyzer is None:
        _analyzer = CrossRepoAnalyzer()
    return _analyzer
