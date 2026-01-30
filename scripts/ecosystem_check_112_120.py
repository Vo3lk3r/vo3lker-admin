import asyncio
import logging
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.agents.economic_governance import get_economic_engine
from src.governance.budget_auditor import get_budget_auditor
from src.governance.resource_scaler import get_resource_scaler

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("EcosystemCheck")


class MockCriticalAgent(Agent):
    async def _execute(self, input_data: dict) -> dict:
        # Simulate some work
        await asyncio.sleep(0.5)
        return {"status": "success", "data": "Financial audit complete", "risk_score": 0.01}


async def run_ecosystem_check():
    print("\n" + "=" * 50)
    print("PHASE 112-120: COMPREHENSIVE ECOSYSTEM CHECK")
    print("=" * 50)

    orchestrator = AgentOrchestrator()

    # 1. Setup Critical Agent (Phase 113, 115)
    print("\n[1] Registering critical agent (Phase 113, 115)...")
    critical_agent = MockCriticalAgent(
        AgentConfig(name="finance_critical", agent_type="audit", goal="Audit financial transactions for compliance.")
    )
    orchestrator.register_agent("finance_critical", critical_agent)

    # 2. Setup Budget (Phase 120)
    print("\n[2] Setting up budget (Phase 120)...")
    economic = get_economic_engine()
    economic.global_cap = 10000.0
    await economic.allocate_budget("finance_critical", 500.0)

    # 3. Run Workflow
    print("\n[3] Running workflow (triggers Verification, Checkpoints, etc.)...")
    # Set test mode to skip some slow external calls
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    result = await orchestrator.run_workflow(workflow=["finance_critical"], initial_state={"tx_id": "tx_999"})

    if result.success:
        print("✅ SUCCESS: Workflow completed.")
    else:
        print(f"❌ FAILED: Workflow failed: {result.error}")

    # 4. Verify Phase 115: Checkpoint creation
    print("\n[4] Verifying Phase 115 Checkpoints...")
    state = orchestrator._state
    checkpoints = state.get_checkpoints()
    if any("pre_finance_critical" in cp for cp in checkpoints):
        print(f"✅ SUCCESS: Checkpoint found: {[cp for cp in checkpoints if 'pre_finance_critical' in cp]}")
    else:
        print("❌ FAILED: No checkpoint found for critical agent.")

    # 5. Verify Phase 117: Resource Scaling recording
    print("\n[5] Verifying Phase 117 Metrics...")
    scaler = get_resource_scaler()
    if "shared_state" in scaler.metrics_history and len(scaler.metrics_history["shared_state"]) > 0:
        print("✅ SUCCESS: Resource metrics recorded for 'shared_state'.")
    else:
        print("❌ FAILED: No metrics found in ResourceScaler.")

    # 6. Verify Phase 120: Budget Audit
    print("\n[6] Verifying Phase 120 Audit...")
    auditor = get_budget_auditor()
    audit_res = await auditor.run_audit()
    if audit_res.is_valid:
        print(f"✅ SUCCESS: Budget audit passed. Total spent: {audit_res.total_spent}")
    else:
        print(f"❌ FAILED: Budget audit failed unexpectedly: {audit_res.anomalies}")

    # 7. Verify Phase 119: Knowledge Graph
    print("\n[7] Verifying Phase 119 Knowledge Graph...")
    from src.memory.knowledge_graph import KnowledgeGraph

    kg = KnowledgeGraph()
    print(f"Knowledge Graph Status: {len(kg.entities)} entities, {len(kg.relations)} relations.")
    print("✅ SUCCESS: Knowledge Graph is accessible.")

    print("\n" + "=" * 50)
    print("ECOSYSTEM CHECK COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(run_ecosystem_check())
