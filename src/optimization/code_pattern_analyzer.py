"""
PHASE 149: Code Pattern Analyzer.
Analyzes the codebase history and current structure to identify recurring patterns,
architectural drift, and optimization opportunities.
"""

import logging
import os
from typing import Any

from src.config import project_root
from src.llm_client import LLMClient

logger = logging.getLogger(__name__)


class CodePatternAnalyzer:
    """
    Utility to perform semantic analysis on code patterns and evolution.
    """

    def __init__(self):
        self.llm = LLMClient()
        self.repo_root = project_root()

    async def analyze_evolution(self, file_path: str, depth: int = 5) -> dict[str, Any]:
        """
        Analyzes how a specific file has evolved and identifies patterns.
        """
        # 1. Get git history (simulated for now, would use git commands)
        # In a real scenario, we'd call 'git log -p -n depth file_path'

        # 2. Extract current code
        full_path = os.path.join(self.repo_root, file_path)
        if not os.path.exists(full_path):
            return {"error": f"File {file_path} not found."}

        with open(full_path, encoding="utf-8") as f:
            current_code = f.read()

        # 3. Prompt LLM for pattern analysis
        prompt = f"""
Analyze the following code for architectural patterns and potential 'code smells' or anti-patterns.

FILE: {file_path}
CODE:
{current_code[:4000]}

Please identify:
1. **Verwendete Patterns**: Welche Design-Entscheidungen (Singleton, Factory, Observer etc.) sind erkennbar?
2. **Komplexitäts-Treiber**: Welche Abschnitte sind schwer zu warten oder zu testen?
3. **Optimierungs-Vorschläge**: Wie könnte die Struktur verbessert werden (z.B. Entkopplung)?
4. **Vergleich zu Standards**: Folgt der Code den etablierten Projekt-Konventionen?
"""

        try:
            analysis_raw = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_CODE_ARCHITECT. You analyze code for deep structural integrity.",
                user_prompt=prompt,
                max_tokens=1500,
            )

            analysis = analysis_raw if isinstance(analysis_raw, str) else analysis_raw.get("content", "")

            return {"file": file_path, "analysis": analysis}
        except Exception as e:
            logger.error(f"PHASE 149: Code analysis failed: {e}")
            return {"error": str(e)}

    async def batch_analyze(self, directory: str = "src") -> list[dict[str, Any]]:
        """Analyzes multiple files in a directory."""
        results = []
        target_dir = os.path.join(self.repo_root, directory)

        for root, _, files in os.walk(target_dir):
            for file in files:
                if file.endswith(".py") and "__" not in file:
                    rel_path = os.path.relpath(os.path.join(root, file), self.repo_root)
                    res = await self.analyze_evolution(rel_path)
                    results.append(res)
                    if len(results) >= 3:  # Limit for prototype
                        break
            if len(results) >= 3:
                break

        return results
