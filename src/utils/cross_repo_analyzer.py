"""
Phase 110: Cross-Repo Dependency Graph.
Analyzes dependencies and impact across multiple repositories in the ecosystem.
"""

import logging
import re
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
        try:
            for item in parent_dir.iterdir():
                # Check if it looks like a repo (has .git or specific marker)
                if (
                    item.is_dir()
                    and item != self.repo_root
                    and ((item / ".git").exists() or (item / "pyproject.toml").exists())
                ):
                    self.neighbor_repos.append(item)
        except Exception as e:
            logger.warning(f"Failed to discover neighbor repositories in {parent_dir}: {e}")

        logger.info(f"Discovered {len(self.neighbor_repos)} neighbor repositories.")

    @staticmethod
    def _normalize_dependency_name(raw: str) -> str:
        """
        Normalize dependency strings to a comparable package/repo token.
        Examples:
        - "vo3lkr-core>=1.2.0" -> "vo3lkr-core"
        - "name = 'vo3lkr-core'" -> "vo3lkr-core"
        - "git+https://...#egg=vo3lkr-core" -> "vo3lkr-core"
        """
        token = (raw or "").strip().strip('"').strip("'")
        if not token:
            return ""
        if "#egg=" in token:
            token = token.split("#egg=", 1)[1]
        token = re.split(r"[<>=!~\[\]\s;]+", token, maxsplit=1)[0]
        return token.strip().lower()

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
        deps: list[str] = []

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
                            dep = self._normalize_dependency_name(parts[1])
                            if dep:
                                deps.append(dep)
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
                        dep = self._normalize_dependency_name(line)
                        if dep:
                            deps.append(dep)
            except Exception:
                pass

        # Keep deterministic order while deduplicating.
        return list(dict.fromkeys(deps))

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
_analyzer: CrossRepoAnalyzer | None = None


def get_cross_repo_analyzer():
    global _analyzer
    if _analyzer is None:
        _analyzer = CrossRepoAnalyzer()
    return _analyzer
