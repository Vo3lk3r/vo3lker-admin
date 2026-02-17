import asyncio
import json
import logging

from src.agents.base import AgentConfig
from src.agents.daily_summary_agent import DailySummaryAgent
from src.agents.proactive_optimizer_agent import ProactiveOptimizerAgent
from src.agents.self_reflection_agent import SelfReflectionAgent
from src.governance.user_observer import get_user_observer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UniversalAIDemo")


async def demo_universal_ai_loop():
    logger.info("--- PHASE 156: Universal AI Loop Demo Starting ---")

    observer = get_user_observer()

    # 1. Simulate Observation
    logger.info("1. Simuliere Beobachtung von Aktivitäten...")
    observer.record_activity("project_switch", {"from": "old_project", "to": "vo3lkr-setup-check"})
    observer.record_activity("file_open", {"path": "src/mcp_server.py"})
    observer.record_decision("mcp_extension", "Hinzufügen von Selbst-Analyse-Agenten für bessere Proaktivität.")
    observer.record_thought("Ich sollte den Workflow für das Deployment automatisieren, da ich es oft manuell mache.")

    # 2. Run Self-Reflection
    logger.info("2. Starte Self-Reflection Analyse...")
    reflection_agent = SelfReflectionAgent(AgentConfig(name="demo_reflection", agent_type="SELF_REFLECTION"))
    reflection_result = await reflection_agent._execute({"scope": "all", "time_range": "1h"})
    reflection_text = reflection_result.get("reflection", "Keine Reflexion generiert.")
    logger.info(f"Reflexions-Ergebnis: {reflection_text[:200]}...")

    # 3. Proactive Optimization Proposal
    logger.info("3. Generiere proaktive Workflow-Vorschläge...")
    optimizer_agent = ProactiveOptimizerAgent(AgentConfig(name="demo_optimizer", agent_type="PROACTIVE_OPTIMIZER"))
    optimizer_result = await optimizer_agent._execute({"reflection_data": reflection_text})

    proposed_goal = optimizer_result.get("proposed_goal", "Kein Ziel")
    workflow_plan = optimizer_result.get("workflow_plan", {})

    logger.info(f"Vorgeschlagenes Ziel: {proposed_goal}")
    logger.info(f"Workflow-Plan: {json.dumps(workflow_plan, indent=2, ensure_ascii=False)}")

    # 4. Daily Strategic Summary
    logger.info("4. Erzeuge täglichen Strategie-Bericht...")
    summary_agent = DailySummaryAgent(AgentConfig(name="demo_summary", agent_type="DAILY_STRATEGIST"))
    summary_result = await summary_agent._execute({"time_range": "1h"})

    logger.info("\n--- TÄGLICHER STRATEGIE-BERICHT ---\n")
    print(summary_result.get("report", "Fehler beim Erzeugen des Berichts."))
    logger.info("\n--- DEMO ENDE ---")


if __name__ == "__main__":
    asyncio.run(demo_universal_ai_loop())
