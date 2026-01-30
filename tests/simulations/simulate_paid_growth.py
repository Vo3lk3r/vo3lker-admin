import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.context_provider import GlobalContextProvider
from src.llm_client import LLMClient
from src.sovereignty_engine import get_sovereignty_engine

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")


async def mock_llm_generate_async(system_prompt, user_prompt, json_mode=False, **kwargs):
    """Mock LLM response generator for growth simulation."""
    print(f"\n[MOCK LLM] System: {system_prompt[:100]}...")
    print(f"[MOCK LLM] User: {user_prompt[:100]}...")

    system_prompt_lower = system_prompt.lower()
    user_prompt_lower = user_prompt.lower()

    # 1. AdsManagerAgent - Creative Generation
    if "ad copywriter" in system_prompt_lower:
        print("[MOCK LLM] Returning Ad Copy")
        return {
            "content": "🚀 BOOST YOUR SALES! Get our exclusive social commerce toolkit today. Limited time offer! #Growth #SocialCommerce",
            "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            "model": "mock-growth-model",
        }

    # 2. RevenueIntelligenceAgent - ROI Analysis
    if (
        "revenue intelligence" in system_prompt_lower
        or "roi_calculation" in user_prompt_lower
        or "revenue" in user_prompt_lower
        or "shopify" in user_prompt_lower
    ):
        print("[MOCK LLM] Returning Enhanced Social Commerce ROI Analysis")
        return {
            "content": json.dumps(
                {
                    "projected_mrr": 15800,
                    "roi_percentage": 520.2,
                    "roas": 4.5,
                    "cac_estimate": 12.50,
                    "ltv_impact": "Positive (High retention predicted)",
                    "analysis": "Campaign showing explosive growth potential. Shopify integration confirms high conversion rates for the social segment.",
                }
            ),
            "usage": {"prompt_tokens": 120, "completion_tokens": 60, "total_tokens": 180},
            "model": "mock-growth-model",
        }

    # Default fallback
    print("[MOCK LLM] Returning Default Fallback")
    return {
        "content": "Mock growth response.",
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
        "model": "mock-growth-model",
    }


async def simulate_paid_growth():
    print("\n" + "=" * 60)
    print("🚀 PHASE 150: PAID GROWTH ACCELERATOR SIMULATION")
    print("=" * 60 + "\n")

    # Set environment to mock mode
    os.environ["APP_ENV"] = "test"
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    # Workflow ID
    workflow_id = "biz_ad_campaign_launch"
    wf_path = Path("src/orchestration/workflows") / f"{workflow_id}.json"

    # Force prompt cache reload
    from src.prompts import _load_cache

    _load_cache(force=True)

    if not wf_path.exists():
        logger.error(f"Workflow file not found: {wf_path}")
        return

    with open(wf_path, encoding="utf-8") as f:
        wf_data = json.load(f)

    # Limit to first step for debugging
    # wf_data["steps"] = wf_data["steps"][:1]

    # Initialize Orchestrator
    orchestrator = AgentOrchestrator()

    # Initial state for the growth workflow
    initial_state = {
        "request": "Launch a Meta Ads campaign for our new Social Commerce Plugin. Budget: $500/day.",
        "auto_launch": True,
        "target_audience": "Small business owners on Shopify",
        "objective": "OUTCOME_SALES",
    }

    # Mock LLM and Connectors
    mock_context = {"memory": [], "knowledge_mesh": [], "registers": {}, "environment": {"current_repo": "local"}}

    with (
        patch.object(LLMClient, "generate_async", side_effect=mock_llm_generate_async),
        patch.object(LLMClient, "is_available", return_value=True),
        patch.object(GlobalContextProvider, "get_context", new_callable=AsyncMock, return_value=mock_context),
    ):
        print(f"DEBUG: LLMClient.generate_async is patched: {getattr(LLMClient.generate_async, '_is_mocked', 'maybe')}")

        # Update Sovereignty Policies to allow these agents in test mode
        sovereignty = get_sovereignty_engine()
        for step in wf_data["steps"]:
            agent_name = step["agent"]
            print(f"🔓 Updating Sovereign Mesh policy for: {agent_name}")
            await sovereignty.update_swarm_policy(
                agent_name, {"allowed_actions": ["agent_execution", "view_only"], "max_tokens_per_run": 5000}
            )

        # Register agents needed for the workflow INSIDE the patch block
        # so they get the patched LLMClient if they instantiate it in __init__
        for step in wf_data["steps"]:
            agent_name = step["agent"]
            if agent_name not in orchestrator._agents:
                print(f"📦 Synthesizing and registering agent: {agent_name}")
                agent_instance = orchestrator._synthesize_agent(agent_name, agent_name)
                orchestrator.register_agent(
                    name=agent_name, agent=agent_instance, depends_on=step.get("depends_on", [])
                )

        print(f"\n▶️ Starting Workflow: {wf_data['name']}")
        print(f"📝 Description: {wf_data.get('description', 'No description')}\n")

        # Execute Workflow
        workflow_steps = [step["agent"] for step in wf_data["steps"]]
        result = await orchestrator.run_workflow(workflow=workflow_steps, initial_state=initial_state)

        # Print Results
        print("\n" + "=" * 60)
        print("📊 SIMULATION RESULTS")
        print("=" * 60)
        print(f"Status: {'✅ SUCCESS' if result.success else '❌ FAILED'}")
        if not result.success:
            print(f"Error: {result.error}")

        print(f"Total Duration: {result.total_duration_seconds:.2f}s")
        print("\nStep-by-Step Breakdown:")
        for agent_name, agent_res in result.agent_results.items():
            print(f"\n🤖 Agent: {agent_name}")
            print(f"   Status: {agent_res.status}")
            if agent_res.output:
                # Truncate large outputs for readability
                output_str = str(agent_res.output)
                if len(output_str) > 200:
                    output_str = output_str[:200] + "..."
                print(f"   Output: {output_str}")
            if agent_res.error:
                print(f"   Error: {agent_res.error}")

    print("\n" + "=" * 60)
    print("🏁 SIMULATION COMPLETE")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    try:
        asyncio.run(asyncio.wait_for(simulate_paid_growth(), timeout=120))
    except asyncio.TimeoutError:
        print("\n❌ SIMULATION TIMED OUT after 120 seconds.")
        sys.exit(1)
