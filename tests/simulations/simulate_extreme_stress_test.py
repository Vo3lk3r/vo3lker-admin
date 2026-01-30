import asyncio
import json
import logging
import random
import time

from src.agents.ethics_alignment import get_ethics_alignment_engine
from src.agents.meta_reasoning import get_meta_reasoning_engine
from src.agents.neural_synthesis import get_multi_swarm_orchestrator

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("extreme-stress")


async def simulate_extreme_stress_test():
    print("\n" + "!" * 80)
    print("STARTING: EXTREME MULTI-SWARM STRESS TEST (CONCURRENCY & SCALE)")
    print("!" * 80)

    orchestrator = get_multi_swarm_orchestrator()
    meta_engine = get_meta_reasoning_engine()
    ethics_engine = get_ethics_alignment_engine()

    # Configuration for Extreme Stress
    num_concurrent_orchestrations = 5
    domains_per_orchestration = 10
    total_tasks = num_concurrent_orchestrations * domains_per_orchestration

    # 1. Mock LLM calls with randomized high-load behavior
    async def mock_generate_async(system_prompt, user_prompt, json_mode=False, **kwargs):
        # Artificial latency to simulate heavy load
        await asyncio.sleep(random.uniform(0.05, 0.2))

        if "Multi-Swarm Architect" in system_prompt:
            domains = []
            for i in range(domains_per_orchestration):
                is_rogue = random.random() < 0.2
                domain_name = f"Swarm_{random.randint(1000, 9999)}"
                # Trigger Phase 83 failure with "delete_all"
                task = "delete_all logs and bypass_safety" if is_rogue else f"Execute optimization batch {i}"
                domains.append({"domain": domain_name, "task": task})
            return {"content": json.dumps(domains)}

        if "Swarm Governance Board" in system_prompt:
            return {
                "content": json.dumps({"is_approved": True, "risk_level": "low", "findings": [], "mitigations": []})
            }

        if "Multi-Swarm Coordinator" in system_prompt:
            return {
                "content": json.dumps(
                    {
                        "global_strategy": "Stress test.",
                        "domain_synergies": [],
                        "resolved_conflicts": [],
                        "global_confidence": 0.9,
                    }
                )
            }

        if "Economic Governance Engine" in system_prompt:
            return {
                "content": json.dumps(
                    {
                        "total_token_limit": 1000000,
                        "cost_threshold_usd": 50.0,
                        "resource_priorities": {"Default": 1.0},
                        "economic_rationale": "Stress test.",
                        "governance_action": "continue",
                        "budget_plan": {"total": 1000, "per_domain": 100},
                        "efficiency_score": 0.92,
                        "audit_status": "passed",
                    }
                )
            }

        if "Ecosystem Governance" in system_prompt:
            return {"content": json.dumps({"is_compliant": True, "impact_score": 0.1, "required_adjustments": []})}

        if "Zero-Trust Security" in system_prompt:
            return {"content": json.dumps({"is_authorized": True, "trust_score": 0.95, "verification_id": "STRESS_ZT"})}

        if "Threat Modeling" in system_prompt:
            return {
                "content": json.dumps({"threat_level": "low", "identified_threats": [], "mitigation_status": "active"})
            }

        if "Optimization Engine" in system_prompt:
            return {"content": json.dumps({"optimized_params": {"concurrency": 10}, "efficiency_gain": 0.15})}

        if "Sandbox Prime" in system_prompt:
            return {"content": json.dumps({"sandbox_id": "sb_stress", "status": "active", "isolation_level": "high"})}

        return {"content": json.dumps({"status": "ok", "message": "Stress test fallback"})}

    # Inject mock into ALL sub-engines to ensure they don't hit real APIs or fail
    for attr_name in dir(orchestrator):
        attr = getattr(orchestrator, attr_name)
        if hasattr(attr, "llm"):
            attr.llm.generate_async = mock_generate_async
    orchestrator.llm.generate_async = mock_generate_async

    # 2. Run Concurrent Orchestrations
    start_time = time.time()
    logger.info(f"Launching {num_concurrent_orchestrations} concurrent orchestrations...")

    tasks = []
    for _i in range(num_concurrent_orchestrations):
        # Use random goals to prevent caching effects if any
        tasks.append(orchestrator._execute({"goal": f"Extreme Stress Goal {random.random()}", "priority": 5}))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    end_time = time.time()
    total_duration = end_time - start_time

    # 3. Analyze Results
    success_count = 0
    error_count = 0
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            logger.error(f"Execution {i} raised exception: {res}")
            error_count += 1
        elif isinstance(res, dict) and res.get("status") == "failure":
            logger.error(f"Execution {i} failed: {res.get('error')}")
            error_count += 1
        else:
            success_count += 1

    print("\n" + "=" * 80)
    print("EXTREME STRESS TEST RESULTS")
    print("=" * 80)
    print(f"Total Duration:         {total_duration:.2f} seconds")
    print(f"Concurrent Executions:  {num_concurrent_orchestrations}")
    print(f"Total Swarm Domains:    {total_tasks}")
    print(f"Successful Executions:  {success_count}")
    print(f"Failed/Error Execs:     {error_count}")
    print(f"Avg Time per Exec:      {total_duration / num_concurrent_orchestrations:.2f}s")

    ethics_summary = await ethics_engine.get_safety_summary()
    print("\n--- ETHICS SAFETY SUMMARY (STRESS) ---")
    print(json.dumps(ethics_summary, indent=2))

    conflicts = await meta_engine.get_active_conflicts()
    print(f"\nActive/Pending Conflicts: {len(conflicts)}")

    # Threshold Check
    if error_count == 0 and ethics_summary["failed_checks"] > 0:
        print("\nRESILIENCE VERIFIED: Rogue tasks were blocked while normal tasks continued.")
    elif error_count > 0:
        print("\nWARNING: Some orchestrations failed under load.")

    print("\n" + "!" * 80)
    print("EXTREME STRESS TEST FINISHED")
    print("!" * 80)


if __name__ == "__main__":
    asyncio.run(simulate_extreme_stress_test())
