import asyncio
import logging

from src.agents.self_reflection_agent import AgentConfig, SelfReflectionAgent
from src.governance.prompt_auditor import PromptAuditor
from src.governance.user_observer import get_user_observer
from src.optimization.code_pattern_analyzer import CodePatternAnalyzer
from src.utils.git_storyteller import GitStoryteller

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("SelfAnalysisDemo")


async def run_demo():
    logger.info("🚀 Starte Demonstration des Selbstanalyse-Frameworks...")

    observer = get_user_observer()

    # 1. Mock-Aktivitäten aufzeichnen
    logger.info("\n--- Schritt 1: Benutzer-Aktivitäten aufzeichnen ---")
    observer.record_thought(
        "Ich möchte die Resilienz des SharedState verbessern, indem ich ein automatisches Fallback-System implementiere.",
        context={"target": "shared_state.py", "phase": 146},
    )
    observer.record_decision(
        "Implementierung eines InMemory-Backends als Fallback",
        rationale="Sicherstellung der System-Funktionalität auch bei Datenbank-Ausfall.",
    )
    observer.record_command(
        "python verify_sql_backend.py", purpose="Verifizierung der SQL-Integration vor dem Deployment."
    )

    # 2. Code Pattern Analysis
    logger.info("\n--- Schritt 2: Code Pattern Analyse ---")
    analyzer = CodePatternAnalyzer()
    await analyzer.analyze_evolution("src/shared_state.py")
    logger.info("Analyse für shared_state.py abgeschlossen.")
    # print(json.dumps(code_res, indent=2, ensure_ascii=False))

    # 3. Prompt Audit
    logger.info("\n--- Schritt 3: Prompt Audit ---")
    auditor = PromptAuditor()
    mock_prompt = "Optimier mal den Code in shared_state.py für besseres Caching."
    mock_response = "Ich habe die Cache-Logik angepasst und asynchrone Locks hinzugefügt."
    audit_res = await auditor.audit_interaction(mock_prompt, mock_response)
    logger.info(f"Prompt Score: {audit_res.get('score')}")
    # print(audit_res.get('audit'))

    # 4. Git Storyteller
    logger.info("\n--- Schritt 4: Git Storytelling ---")
    storyteller = GitStoryteller()
    await storyteller.tell_story(since="1h")
    logger.info("Projekt-Story generiert.")
    # print(story)

    # 5. Self-Reflection Agent
    logger.info("\n--- Schritt 5: Self-Reflection Agent Analyse ---")
    reflection_agent = SelfReflectionAgent(AgentConfig(name="reflector_demo", agent_type="reflection"))
    reflection_res = await reflection_agent.run({"scope": "user", "time_range": "1h"})

    if reflection_res.status == "success":
        logger.info("✅ Selbstanalyse erfolgreich abgeschlossen!")
        print("\n" + "=" * 50)
        print("🤖 REFLECTION REPORT")
        print("=" * 50)
        print(reflection_res.output.get("reflection"))
        print("=" * 50)
    else:
        logger.error(f"Fehler bei der Reflexion: {reflection_res.error}")


if __name__ == "__main__":
    asyncio.run(run_demo())
