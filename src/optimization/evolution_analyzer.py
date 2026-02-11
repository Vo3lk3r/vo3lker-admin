import logging
from datetime import datetime
from pathlib import Path

from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.prompts import render

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)-8s] %(message)s")
logger = logging.getLogger("EvolutionAnalyzer")


class EvolutionAnalyzer:
    """
    Analyzes training results from ChromaDB and generates a LEARNINGS.md report.
    This implements a primitive version of Phase 55: Autonomous Neural Evolution.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.memory = get_memory_manager()
        self.llm = llm or LLMClient()  # Default to injected or new OpenAI client
        self.learnings_file = Path("LEARNINGS.md")

    async def analyze_latest_results(self, limit: int = 10) -> str:
        """Holt die letzten Trainings-Ergebnisse und analysiert Muster."""
        logger.info(f"Analysiere die letzten {limit} Trainings-Zyklen...")

        # Simulierter Abruf (ChromaDB Query)
        # In einer echten Umgebung würden wir hier nach metadata={"type": "training_result"} filtern
        try:
            limit = max(1, int(limit))
        except (TypeError, ValueError):
            limit = 10
        results = self.memory.search("training_result", limit=limit)
        if not isinstance(results, list):
            results = []

        if not results:
            logger.warning("Keine Trainings-Ergebnisse im Memory gefunden.")
            return "No data for analysis."

        context_items = []
        for r in results:
            metadata = getattr(r, "metadata", {})
            metadata = metadata if isinstance(metadata, dict) else {}
            goal = metadata.get("goal", "No goal specified")
            content = str(getattr(r, "content", "") or "")
            content_preview = content[:500] if content else "No content"
            context_items.append(f"- Goal: {goal}\n  Result: {content_preview}...")

        context = "\n".join(context_items)

        system_prompt = render("evolution_analyst_system")
        user_prompt = render("evolution_analyst_user", context=context)

        response = await self.llm.generate_async(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        report = response.get("content", "Analysis failed.") if isinstance(response, dict) else response
        report = str(report or "Analysis failed.")
        self._update_learnings_md(report)
        return report

    def _update_learnings_md(self, new_report: str):
        """Aktualisiert die LEARNINGS.md Datei."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        header = f"\n## Evolution Report - {timestamp}\n\n"

        mode = "a" if self.learnings_file.exists() else "w"

        try:
            with open(self.learnings_file, mode, encoding="utf-8") as f:
                if mode == "w":
                    f.write("# Vo3lk3r Swarm Evolution & Learnings\n")
                    f.write("Autonom generierte Berichte aus dem Background Training (Phase 84).\n\n")
                f.write(header)
                f.write(str(new_report or ""))
                f.write("\n\n---\n")
        except Exception as e:
            logger.error(f"LEARNINGS.md update failed: {e}")
            return

        logger.info("LEARNINGS.md wurde aktualisiert.")


async def main():
    analyzer = EvolutionAnalyzer()
    await analyzer.analyze_latest_results()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
