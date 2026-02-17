"""
Adaptive Curriculum Engine - Phase 23/84.
Generates dynamic training goals based on past performance analysis.
"""

import logging
import random
from pathlib import Path

from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.prompts import render

logger = logging.getLogger("AdaptiveCurriculum")


class AdaptiveCurriculumEngine:
    """
    Analyzes past training results and generates new, targeted goals.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient(ollama_model="llama3.1:8b")
        self.memory = get_memory_manager()
        self.base_goals = [
            "Optimiere die Fehlerbehandlung in asynchronen Python-Workflows.",
            "Entwickle eine Strategie für prädiktive Lastverteilung in Multi-Agenten-Systemen.",
            "Analysiere Sicherheitsrisiken bei der Verwendung von Shared State in verteilten Systemen.",
            "Verbessere die semantische Suche im Agentic Memory durch bessere Einbettungen.",
            "Entwickle ein Protokoll für den föderierten Austausch von kognitiven Mustern.",
            "Simuliere ein Adversarial Scenario für den EthicsAgent zur Prüfung der Guardrails.",
            "Optimiere die Token-Nutzung durch dynamische Prompt-Kompression.",
        ]

    async def generate_next_goal(self, blindspots: list[str] | None = None) -> str:
        """
        Generates the next training goal based on performance history and identified blindspots.
        """
        try:
            # 1. Get latest training results from memory
            results = self.memory.search("type: training_result", limit=10)
            if not isinstance(results, list):
                results = []

            blindspot_context = ""
            if blindspots:
                cleaned_blindspots = [str(b).strip() for b in blindspots if str(b).strip()]
                if cleaned_blindspots:
                    blindspot_context = "\n\nCRITICAL BLINDSPOTS (Untested Code areas):\n" + "\n".join(
                        cleaned_blindspots
                    )

            if not results and not blindspots:
                logger.info("No past results or blindspots found, using base goal.")
                return self._fallback_goal()

            # 2. Extract performance data
            performance_context = "\n".join(
                [str(getattr(r, "content", "")) for r in results if getattr(r, "content", "")]
            )

            # 3. Use LLM to identify weaknesses and generate a new goal
            system_prompt = render("curriculum_architect_system")

            user_prompt = render(
                "curriculum_architect_user",
                PERFORMANCE_CONTEXT=performance_context,
                BLINDSPOT_CONTEXT=blindspot_context,
            )

            response = await self.llm.generate_async(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=100
            )
            new_goal = response.get("content", "") if isinstance(response, dict) else response
            new_goal = str(new_goal or "").strip()

            # Post-processing cleaning
            lines = [line.strip() for line in new_goal.splitlines() if line.strip()]
            if lines:
                # Filter out lines that look like file paths, meta-instructions, or JSON
                meta_keywords = [
                    "src\\",
                    "src/",
                    "task:",
                    "goal:",
                    "return only",
                    "example of",
                    "critical instruction",
                    "critical in",
                    "bad response",
                    "good response",
                    "{",
                    "}",
                    '"',
                ]
                filtered_lines = [
                    line_text
                    for line_text in lines
                    if not any(keyword in line_text.lower() for keyword in meta_keywords)
                ]

                if filtered_lines:
                    new_goal = filtered_lines[0]
                else:
                    # Fallback: remove common prefixes manually
                    new_goal = lines[0]
                    for kw in ["Goal:", "Ziel:", "Goal Text:"]:
                        if new_goal.lower().startswith(kw.lower()):
                            new_goal = new_goal[len(kw) :].strip()

            # Final trim of quotes
            new_goal = new_goal.strip("'").strip('"')

            # Sanity check: if LLM returns garbage, use base goal
            if len(new_goal) < 10 or "error" in new_goal.lower():
                return self._fallback_goal()

            logger.info(f"Generated adaptive goal: {new_goal}")
            return new_goal

        except Exception as e:
            logger.error(f"Failed to generate adaptive goal: {e}")
            return self._fallback_goal()

    async def generate_edge_cases_for_blindspot(self, file_path: str) -> str:
        """
        Generates specific edge-case scenarios for a given file.
        """
        try:
            full_path = Path(file_path)
            if not full_path.exists():
                return f"Fehler: Datei {file_path} nicht gefunden."

            code = full_path.read_text(encoding="utf-8")

            system_prompt = render("edge_case_architect_system")

            user_prompt = render("edge_case_architect_user", FILE_PATH=file_path, CODE=code)

            response = await self.llm.generate_async(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=300
            )

            content = response.get("content", "") if isinstance(response, dict) else response
            return str(content or "").strip() or "Fehler bei der Generierung von Edge-Cases."
        except Exception as e:
            logger.error(f"Failed to generate edge cases for {file_path}: {e}")
            return "Fehler bei der Generierung von Edge-Cases."

    def _fallback_goal(self) -> str:
        goals = [g for g in self.base_goals if isinstance(g, str) and g.strip()]
        if not goals:
            return "Optimiere die Zuverlaessigkeit des Systems durch robuste Fehlerbehandlung."
        return random.choice(goals)
