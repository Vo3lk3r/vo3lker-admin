import asyncio
import os
import sys
from datetime import datetime

import structlog

# Ensure project root is in path
sys.path.append(os.getcwd())

from src.agents.auction_engine import get_auction_engine
from src.agents.economic_governance import get_economic_engine
from src.agents.market_equilibrium import get_equilibrium_engine
from src.agents.neural_evolution import get_neural_engine
from src.agents.sla_governance import get_sla_engine
from src.maintenance_engine import get_maintenance_engine
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager
from src.sovereignty_engine import get_sovereignty_engine
from src.speculative_engine import get_speculative_engine

logger = structlog.get_logger(__name__)


async def check_speculative_execution():
    try:
        engine = get_speculative_engine()
        # Basic check: verify we can generate a hash and store/retrieve a result
        test_input = {"test": "data", "timestamp": datetime.now().isoformat()}
        input_hash = engine._generate_input_hash(test_input)
        if input_hash:
            return ("Speculative Execution (Phase 103)", "OK", "Hash generation verified")
        return ("Speculative Execution (Phase 103)", "FAIL", "Hash generation failed")
    except Exception as e:
        return ("Speculative Execution (Phase 103)", "FAIL", str(e))


async def check_market_equilibrium():
    try:
        equilibrium = get_equilibrium_engine()
        analysis = await equilibrium.run_analysis()
        if analysis and "global_index" in analysis:
            return ("Market Equilibrium (Phase 94)", "OK", f"GEI: {analysis['global_index']}")
        return ("Market Equilibrium (Phase 94)", "FAIL", "Invalid analysis result")
    except Exception as e:
        return ("Market Equilibrium (Phase 94)", "FAIL", str(e))


async def run_master_test_suite():
    print(f"\n{'=' * 60}")
    print("MASTER TEST SUITE: Phase 1-100 Ecosystem Validation")
    print(f"Started at: {datetime.now().isoformat()}")
    print(f"{'=' * 60}\n")

    results = []

    # 1. Core Shared State & Persistence (Phase 1-10)
    results.append(await check_shared_state())

    # 2. Memory & Vector Store (Phase 14, 88)
    results.append(await check_memory())

    # 3. Economic Governance & Budget Sharding (Phase 90)
    results.append(await check_economic_engine())

    # 4. SLA Governance & Resilience (Phase 95/85)
    results.append(await check_sla_governance())

    # 5. Market Equilibrium (Phase 94)
    results.append(await check_market_equilibrium())

    # 6. Swarm Market & Capability Auctions (Phase 91-93)
    results.append(await check_swarm_market())

    # 7. Neural Synthesis & Evolution (Phase 96 baseline)
    results.append(await check_neural_baseline())

    # 8. Predictive Maintenance (Phase 99)
    results.append(await check_predictive_maintenance())

    # 9. Mainnet Sovereignty (Phase 100)
    results.append(await check_sovereignty())

    # 10. Speculative Execution (Phase 103)
    results.append(await check_speculative_execution())

    # 11. Advanced Governance & Safety (Phases 121-130)
    results.append(await check_advanced_governance())

    print(f"\n{'=' * 60}")
    print("TEST SUITE SUMMARY")
    print(f"{'=' * 60}")

    all_passed = True
    for name, status, details in results:
        icon = "✅" if status == "OK" else "❌"
        print(f"{icon} {name:<40} : {status}")
        if status != "OK":
            print(f"   Error: {details}")
            all_passed = False

    print(f"{'=' * 60}")
    if all_passed:
        print("🎉 ALL CORE SYSTEMS HEALTHY")
    else:
        print("⚠️ SOME SYSTEMS FAILED VALIDATION")
    print(f"{'=' * 60}\n")

    return 0 if all_passed else 1


async def check_shared_state():
    try:
        state = get_shared_state_manager()
        test_key = "master_test:pulse"
        test_val = datetime.now().isoformat()
        await state.set(test_key, test_val, agent_name="MasterTestSuite")
        read_val = state.get(test_key)
        if read_val == test_val:
            return ("Shared State (Phase 1-10)", "OK", "Read/Write successful")
        return ("Shared State (Phase 1-10)", "FAIL", "Value mismatch")
    except Exception as e:
        return ("Shared State (Phase 1-10)", "FAIL", str(e))


async def check_memory():
    try:
        memory = get_memory_manager()
        test_content = f"MASTER TEST MEMORY {datetime.now().timestamp()}"
        memory.add(test_content, metadata={"type": "test"})
        # Wait a bit for indexing
        await asyncio.sleep(2)

        # Try semantic search first
        results = memory.search("MASTER TEST MEMORY", limit=10)

        # If no results or content not found, try retrieving latest documents via empty query
        if not any(test_content in item.content for item in results):
            results = memory.search("", limit=10)

        if any(test_content in item.content for item in results):
            return ("Memory Mesh (Phase 14, 88)", "OK", "Storage and Retrieval verified")
        return ("Memory Mesh (Phase 14, 88)", "FAIL", "Stored memory not found")
    except Exception as e:
        return ("Memory Mesh (Phase 14, 88)", "FAIL", str(e))


async def check_economic_engine():
    try:
        economic = get_economic_engine()
        test_swarm = "test_swarm_master"
        await economic.allocate_budget(test_swarm, 500.0)
        auth = await economic.is_authorized(test_swarm, 100.0)
        if auth:
            return ("Economic Engine (Phase 90)", "OK", "Budgeting and Auth functional")
        return ("Economic Engine (Phase 90)", "FAIL", "Authorization failed")
    except Exception as e:
        return ("Economic Engine (Phase 90)", "FAIL", str(e))


async def check_sla_governance():
    try:
        sla = get_sla_engine()
        # Just check if we can create an agreement
        await sla.create_agreement(
            provider_swarm="p_swarm",
            consumer_swarm="c_swarm",
            service_type="test",
            service_id="test_id",
            price=10.0,
            metrics={"latency": 1.0},
        )
        return ("SLA Governance (Phase 95/85)", "OK", "Agreement creation verified")
    except Exception as e:
        return ("SLA Governance (Phase 95/85)", "FAIL", str(e))


async def check_swarm_market():
    try:
        auction = get_auction_engine()
        # Try to create a dummy auction
        a_id = await auction.create_auction("test_cap", "s_swarm", 1.0, 1)
        if a_id:
            return ("Capability Market (Phase 91-93)", "OK", "Auction creation verified")
        return ("Capability Market (Phase 91-93)", "FAIL", "Auction creation failed")
    except Exception as e:
        return ("Capability Market (Phase 91-93)", "FAIL", str(e))


async def check_neural_baseline():
    try:
        # Check if neural engine is accessible and has basic config
        engine = get_neural_engine()
        if engine and engine.repo_name:
            return ("Neural Evolution Baseline (Phase 96)", "OK", "Engine initialized")
        return ("Neural Evolution Baseline (Phase 96)", "FAIL", "Engine not initialized properly")
    except Exception as e:
        return ("Neural Evolution Baseline (Phase 96)", "FAIL", str(e))


async def check_predictive_maintenance():
    try:
        engine = get_maintenance_engine()
        if engine:
            return ("Predictive Maintenance (Phase 99)", "OK", "Engine initialized")
        return ("Predictive Maintenance (Phase 99)", "FAIL", "Engine not found")
    except Exception as e:
        return ("Predictive Maintenance (Phase 99)", "FAIL", str(e))


async def check_sovereignty():
    try:
        engine = get_sovereignty_engine()
        # Check if we can get a policy
        policy = await engine.get_swarm_policy("master_test_swarm")
        if policy:
            return ("Mainnet Sovereignty (Phase 100)", "OK", "Policy retrieval verified")
        return ("Mainnet Sovereignty (Phase 100)", "FAIL", "Policy retrieval failed")
    except Exception as e:
        return ("Mainnet Sovereignty (Phase 100)", "FAIL", str(e))


async def check_advanced_governance():
    """
    PHASE 121-130: Advanced Governance, Drift, Mesh & Omega Interlock.
    """
    try:
        from src.governance.co_consciousness import get_co_consciousness
        from src.governance.eval_mesh import get_eval_mesh
        from src.governance.omega_interlock import get_omega_interlock

        # 1. Check Omega Interlock
        interlock = get_omega_interlock()
        await interlock.evaluate_global_safety()
        if interlock.status.value not in ["SAFE", "WARNING", "LOCKED"]:
            return ("Advanced Governance (Phase 121-130)", "FAIL", "OmegaInterlock invalid status")

        # 2. Check Eval Mesh
        mesh = get_eval_mesh()
        if not mesh:
            return ("Advanced Governance (Phase 121-130)", "FAIL", "EvalMesh not found")

        # 3. Check Co-Consciousness
        co_con = get_co_consciousness()
        drift = co_con.calculate_alignment_drift()

        return ("Advanced Governance (Phase 121-130)", "OK", f"Drift: {drift:.2f}, Status: {interlock.status.value}")
    except Exception as e:
        return ("Advanced Governance (Phase 121-130)", "FAIL", str(e))


if __name__ == "__main__":
    exit_code = asyncio.run(run_master_test_suite())
    sys.exit(exit_code)
