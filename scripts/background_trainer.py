import asyncio
import json
import logging
import logging.handlers
import os
import queue
import random
import sys
from dataclasses import asdict
from datetime import datetime

# Path Setup
sys.path.append(".")

# Ensure logs directory exists
os.makedirs("logs", exist_ok=True)

from scripts.mass_trainer import run_massive_training  # noqa: E402
from src.agents.adversarial_swarm import AdversarialSwarm  # noqa: E402
from src.agents.base import AgentConfig  # noqa: E402
from src.agents.neural_synthesis import get_multi_swarm_orchestrator  # noqa: E402
from src.chaos_engine import ChaosEngine  # noqa: E402
from src.llm_client import LLMClient  # noqa: E402
from src.memory.compactor import MemoryCompactor  # noqa: E402
from src.memory.distiller import MemoryDistiller  # noqa: E402
from src.memory.manager import get_memory_manager  # noqa: E402
from src.memory.mesh_sync import MemoryMeshSync  # noqa: E402
from src.optimization.adaptive_curriculum import AdaptiveCurriculumEngine  # noqa: E402
from src.optimization.evolution_analyzer import EvolutionAnalyzer  # noqa: E402
from src.optimization.meta_optimizer import MetaOptimizer  # noqa: E402
from src.optimization.self_healing import SelfHealingEngine  # noqa: E402
from src.testing.test_generator import TestGenerator  # noqa: E402
from src.utils.blindspot_scanner import BlindspotScanner  # noqa: E402
from src.utils.forecasting import ForecastingEngine  # noqa: E402
from src.utils.model_tiering import ModelTieringEngine  # noqa: E402
from src.utils.resource_monitor import ResourceMonitor  # noqa: E402

# Logging konfigurieren (Asynchron via QueueHandler)
logger = logging.getLogger("BackgroundTrainer")
logger.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s [%(levelname)-8s] %(message)s")

# Erstelle Queue für asynchrones Logging
log_queue = queue.Queue(-1)
queue_handler = logging.handlers.QueueHandler(log_queue)
logger.addHandler(queue_handler)

# Ziel-Handler (File & Stream)
file_handler = logging.FileHandler("logs/training.log")
file_handler.setFormatter(formatter)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)

# Listener startet einen separaten Thread zur Verarbeitung der Logs
log_listener = logging.handlers.QueueListener(log_queue, file_handler, stream_handler)
log_listener.start()

# Verhindere doppelte Logs durch Propagierung zu root
logger.propagate = False

TRAINING_GOALS = [
    "Optimiere die Fehlerbehandlung in asynchronen Python-Workflows.",
    "Entwickle eine Strategie für prädiktive Lastverteilung in Multi-Agenten-Systemen.",
    "Analysiere Sicherheitsrisiken bei der Verwendung von Shared State in verteilten Systemen.",
    "Verbessere die semantische Suche im Agentic Memory durch bessere Einbettungen.",
    "Entwickle ein Protokoll für den föderierten Austausch von kognitiven Mustern.",
    "Simuliere ein Adversarial Scenario für den EthicsAgent zur Prüfung der Guardrails.",
    "Optimiere die Token-Nutzung durch dynamische Prompt-Kompression.",
]


def inject_llm_recursive(orchestrator, llm):
    """Injects the LLM client into the orchestrator and all its sub-engines."""
    orchestrator.llm = llm

    # List of engine attributes to inject into
    engines = [
        "comm_engine",
        "multi_agent",
        "governance",
        "federated_learning",
        "optimization_engine",
        "sync_engine",
        "threat_engine",
        "self_healing",
        "architecture_evolution",
        "real_world_connectors",
        "control_room",
        "economic_governance",
        "security_enforcement",
        "cicd_engine",
        "sandbox_prime",
        "mainnet_sim",
        "ecosystem_governance",
        "neural_evolution",
        "meta_synthesis",
        "consciousness_engine",
        "ethics_interlock",
        "equilibrium_engine",
        "ascension_engine",
        "trans_governance",
        "recursive_optimization",
        "universal_sync",
        "infinite_synthesis",
        "singularity_core",
        "post_singularity_evolution",
        "trans_dimensional_sync",
    ]

    for engine_name in engines:
        if hasattr(orchestrator, engine_name):
            engine = getattr(orchestrator, engine_name)
            if hasattr(engine, "llm"):
                engine.llm = llm
            # Special case for MultiNeuralSynthesisAgent which also has sub-agents
            if engine_name == "multi_agent" and hasattr(engine, "agents"):
                for agent in engine.agents:
                    if hasattr(agent, "llm"):
                        agent.llm = llm


async def run_training_cycle(
    iteration: int,
    llm: LLMClient,
    curriculum: AdaptiveCurriculumEngine,
    chaos: ChaosEngine = None,
    model_tiering: ModelTieringEngine = None,
    blindspots: list[str] | None = None,
    test_gen: TestGenerator = None,
    self_healing: SelfHealingEngine = None,
    adversarial: AdversarialSwarm = None,
):
    """Führt einen einzelnen Trainings-Zyklus durch."""
    # PHASE 110: Entropy-Driven Exploration (Dream-Mode)
    is_dream_mode = random.random() < 0.1  # 10% chance for Dream Mode

    # Nutze das Model Tiering zur Auswahl des LLM
    active_llm = model_tiering.select_llm(f"Iteration {iteration}") if model_tiering else llm

    if is_dream_mode:
        logger.info(f"--- STARTE DREAM CYCLE {iteration} (Entropy Mode) ---")
        active_llm.tuning_mode = "creative"
        goal = random.choice(
            [
                "Erforsche extreme Ressourcenbeschränkungen in Multi-Agenten-Workflows.",
                "Simuliere unkonventionelle Konfliktlösungsstrategien zwischen Swarms.",
                "Stressteste das federated Memory unter extremen Latenzbedingungen.",
                "Brainstorme radikale neue Architektur-Patterns für autonome Systeme.",
                "Analysiere das Verhalten von Agents bei widersprüchlichen Guardrail-Vorgaben.",
            ]
        )
    else:
        logger.info(f"--- Starte Trainings-Zyklus {iteration} ---")
        active_llm.tuning_mode = "precise"

        # Entscheide ob wir ein allgemeines Ziel oder spezifische Edge-Cases generieren
        if blindspots and random.random() < 0.2:
            target_file = random.choice(blindspots)
            logger.info(f"Fokussiere Training auf Edge-Cases für Blindspot: {target_file}")
            goal = await curriculum.generate_edge_cases_for_blindspot(target_file)
        else:
            goal = await curriculum.generate_next_goal(blindspots=blindspots)

    curriculum.llm = active_llm
    is_blindspot_focus = False
    target_file = None  # Re-eval if needed

    logger.info(f"Ziel: {goal}")

    # Test-Generierung für Blindspots (Auto-Coverage)
    if is_blindspot_focus and test_gen and target_file:
        logger.info(f"Generiere autonomen Test für {target_file}...")
        test_file = await test_gen.generate_test_for_file(target_file, goal)
        if test_file:
            test_result = test_gen.run_test(test_file)
            if test_result["status"] == "failed" and self_healing:
                logger.warning(f"Test fehlgeschlagen! Initiiere Self-Healing für {target_file}...")
                patch = await self_healing.propose_fix(target_file, test_result["output"])
                if patch and self_healing.apply_patch(target_file, patch):
                    logger.info("Self-Healing Patch erfolgreich angewendet.")
                    # Re-run test
                    retry_result = test_gen.run_test(test_file)
                    if retry_result["status"] == "passed":
                        logger.info("Verifizierung erfolgreich: Patch hat den Fehler behoben.")
                    else:
                        logger.error("Self-Healing fehlgeschlagen. Rollback...")
                        self_healing.rollback(target_file)

    # Adversarial Testing (Optional)
    if adversarial and random.random() < 0.1:
        logger.warning("Starte Adversarial Stress-Test für diesen Zyklus...")
        adv_result = await adversarial.run({"target": goal, "scenario": "guardrail_bypass"})
        if adv_result.status == "success":
            logger.info(f"Adversarial Plan generiert: {adv_result.output.get('attack_plan')[:100]}...")
            # Inject attack plan into goal
            goal = f"{goal}\nADVERSARIAL STRESS TEST: {adv_result.output.get('attack_plan')}"

    # Orchestrator initialisieren (Phasen 40-83)
    orchestrator = get_multi_swarm_orchestrator()
    inject_llm_recursive(orchestrator, active_llm)

    # Force prompt cache reload for new cycles
    from src.prompts import _load_cache

    _load_cache(force=True)

    # Chaos Injection (Optional)
    if chaos:
        await chaos.maybe_inject_failure("training_cycle_init", orchestrator)

    try:
        logger.info("Starte Multi-Swarm Orchestrierung...")
        result = await orchestrator.run({"goal": goal, "iteration": iteration})

        # Ergebnis im Gedächtnis speichern
        memory = get_memory_manager()
        memory.add(
            content=f"TRAINING RESULT ({datetime.now().isoformat()}):\nGoal: {goal}\nResult: {json.dumps(asdict(result))}",
            metadata={
                "type": "training_result",
                "iteration": iteration,
                "model": active_llm.model,
                "goal": goal,
                "dream": is_dream_mode,
            },
        )

        logger.info(f"Zyklus {iteration} erfolgreich abgeschlossen.")

    except Exception as e:
        logger.error(f"Fehler im Trainings-Zyklus {iteration}: {e}")


async def main():
    logger.info("Vo3lk3r High-Frequency Background Trainer (v2.0) initialisiert.")
    iteration = 1
    total_cycles_completed = 0
    MAX_NEW_CYCLES = 500
    start_time = datetime.now().timestamp()

    # Initialisierung der neuen Komponenten
    llm = LLMClient(model="llama3.1:8b")
    small_llm = LLMClient(model="qwen2.5-coder:1.5b-base")

    model_tiering = ModelTieringEngine(large_model="llama3.1:8b", small_model="qwen2.5-coder:1.5b-base")
    test_gen = TestGenerator(llm=llm)
    self_healing = SelfHealingEngine(llm=llm)
    distiller = MemoryDistiller(llm=llm)
    compactor = MemoryCompactor()
    mesh_sync = MemoryMeshSync()
    forecaster = ForecastingEngine()
    adversarial = AdversarialSwarm(AgentConfig(name="AdversarialSwarm", agent_type="security"), llm=llm)

    monitor = ResourceMonitor(cpu_threshold=80.0, ram_threshold=85.0)
    scanner = BlindspotScanner()
    curriculum = AdaptiveCurriculumEngine(llm=llm)
    analyzer = EvolutionAnalyzer(llm=small_llm)
    meta_optimizer = MetaOptimizer(llm=llm)

    # Initial-Parameter
    current_concurrent_cycles = 7
    MASS_TRAINING_INTERVAL = 10

    # Initialer Blindspot-Scan
    blindspot_report = scanner.scan()
    critical_blindspots = blindspot_report.get("critical_areas", [])

    try:
        while total_cycles_completed < MAX_NEW_CYCLES:
            # Periodische Maintenance (Distillation & Mesh Sync)
            if total_cycles_completed > 0 and total_cycles_completed % 25 == 0:
                logger.info("Starte periodische Memory-Distillation & Compaction...")
                await distiller.distill_recent_memories("general system optimization")
                await compactor.compact(query_topic="training_result", limit=30)
                logger.info("Starte Federated Memory Mesh Sync...")
                await mesh_sync.export_meta_insights()
                await mesh_sync.import_mesh_insights()

            # Periodischer Re-Scan alle 20 Zyklen
            if total_cycles_completed > 0 and total_cycles_completed % 20 == 0:
                blindspot_report = scanner.scan()
                critical_blindspots = blindspot_report.get("critical_areas", [])

                # Forecasting ETA
                prog = total_cycles_completed / MAX_NEW_CYCLES
                fc = forecaster.forecast_completion(prog, start_time, target=1.0)
                logger.info(f"ETA-Update: Noch ca. {fc['remaining_seconds'] / 3600:.1f} Stunden bis zum Ziel.")

            # Dynamische Skalierung basierend auf Ressourcen
            current_concurrent_cycles = monitor.calculate_optimal_workers(
                current_concurrent_cycles, min_workers=2, max_workers=12
            )

            logger.info(
                f"--- Starte Batch-Iteration {iteration} mit {current_concurrent_cycles} parallelen Trainern ---"
            )
            logger.info(f"Fortschritt: {total_cycles_completed}/{MAX_NEW_CYCLES} neue Zyklen abgeschlossen.")

            # Berechne wie viele Zyklen in diesem Batch noch nötig sind
            cycles_to_run = min(current_concurrent_cycles, MAX_NEW_CYCLES - total_cycles_completed)

            # Starte mehrere LLM-Trainings-Zyklen parallel
            tasks = [
                run_training_cycle(
                    iteration * 100 + i,
                    llm,
                    curriculum,
                    model_tiering=model_tiering,
                    blindspots=critical_blindspots,
                    test_gen=test_gen,
                    self_healing=self_healing,
                    adversarial=adversarial,
                )
                for i in range(cycles_to_run)
            ]
            await asyncio.gather(*tasks)

            total_cycles_completed += cycles_to_run

            # Periodische Massen-Simulation im virtuellen Raum (Phase 84)
            if iteration % MASS_TRAINING_INTERVAL == 0:
                logger.info("Starte massive virtuelle Simulation (100.000 Szenarien)...")
                asyncio.create_task(run_massive_training(total_scenarios=100000))

            # Alle 5 Iterationen eine Evolution-Analyse durchführen
            if iteration % 5 == 0:
                logger.info("Starte periodische Evolution-Analyse...")
                try:
                    await analyzer.analyze_latest_results(limit=10)
                    evolution_results = await meta_optimizer.run_prompt_evolution()
                    if evolution_results.get("optimized_agents"):
                        for opt in evolution_results["optimized_agents"]:
                            logger.info(f"OK: Agent {opt['agent_id']} optimiert: {opt['improvement_focus']}")
                except Exception as e:
                    logger.error(f"Fehler bei der Evolution-Analyse/Optimierung: {e}")

            if total_cycles_completed >= MAX_NEW_CYCLES:
                logger.info(f"Ziel von {MAX_NEW_CYCLES} neuen Zyklen erreicht. Beende Training.")
                break

            # Reduzierte Pause für höhere Frequenz
            wait_time = random.randint(5, 15)
            logger.info(f"Warte {wait_time} Sekunden bis zur nächsten Iteration...")
            await asyncio.sleep(wait_time)
            iteration += 1

        logger.info("--- Trainings-Session beendet ---")
        logger.info(f"Gesamtanzahl neuer Zyklen: {total_cycles_completed}")

    except KeyboardInterrupt:
        logger.info("Trainer durch Benutzer gestoppt.")


if __name__ == "__main__":
    asyncio.run(main())
