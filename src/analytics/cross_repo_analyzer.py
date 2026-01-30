import os
from pathlib import Path

import structlog
import yaml

logger = structlog.get_logger(__name__)


class CrossRepoAnalyzer:
    """
    Analyzes neighboring repositories for architectural patterns and best practices.
    Imports documentation and structural insights to enrich agent context.
    """

    def __init__(self, base_search_path: str = ".."):
        self.base_path = Path(base_search_path).resolve()
        self.knowledge_base_path = Path("docs/ssot/cross_repo_knowledge.yml")
        self.patterns = {"docs": [], "structures": [], "dependencies": set()}

    def scan_neighboring_repos(self):
        """
        Scans adjacent directories for documentation and source code structures.
        """
        logger.info("cross_repo_scan_initiated", base_path=str(self.base_path))

        if not self.base_path.exists():
            logger.error("base_path_not_found")
            return

        for item in self.base_path.iterdir():
            if item.is_dir() and not item.name.startswith(".") and item.name != "vo3lkr-setup-check":
                self._analyze_repo(item)

        self._save_knowledge()

    def _analyze_repo(self, repo_path: Path):
        """
        Deeper analysis of a single repository.
        """
        logger.info("analyzing_repo", name=repo_path.name)

        # 1. Look for Documentation
        for ext in ["*.md", "*.txt"]:
            for doc in repo_path.glob(ext):
                self.patterns["docs"].append({"repo": repo_path.name, "file": doc.name, "path": str(doc)})

        # 2. Analyze Structure
        src_path = repo_path / "src"
        if src_path.exists():
            self.patterns["structures"].append(
                {"repo": repo_path.name, "has_src": True, "subdirs": [d.name for d in src_path.iterdir() if d.is_dir()]}
            )

        # 3. Check Dependencies (simplified)
        req_file = repo_path / "requirements.txt"
        if req_file.exists():
            try:
                with open(req_file) as f:
                    for line in f:
                        if "==" in line:
                            self.patterns["dependencies"].add(line.split("==")[0].strip())
            except Exception:
                pass

    def _save_knowledge(self):
        """
        Persists discovered patterns to a central knowledge file.
        """
        self.patterns["dependencies"] = list(self.patterns["dependencies"])
        try:
            os.makedirs(self.knowledge_base_path.parent, exist_ok=True)
            with open(self.knowledge_base_path, "w", encoding="utf-8") as f:
                yaml.dump(self.patterns, f, default_flow_style=False)
            logger.info("cross_repo_knowledge_saved", path=str(self.knowledge_base_path))
        except Exception as e:
            logger.error("failed_to_save_knowledge", error=str(e))


# Global instance
repo_analyzer = CrossRepoAnalyzer()
