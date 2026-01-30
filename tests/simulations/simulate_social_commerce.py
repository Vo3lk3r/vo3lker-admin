import asyncio
import json
import os
import sys
from unittest.mock import AsyncMock, patch

# Ensure project root is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.agent_orchestrator import AgentOrchestrator
from src.context_provider import GlobalContextProvider
from src.llm_client import LLMClient


async def mock_llm_generate_async(system_prompt, user_prompt, **kwargs):
    """Simulates social commerce specific LLM responses."""
    system_prompt_lower = system_prompt.lower()
    user_prompt_lower = user_prompt.lower()

    if "contentproduceragent" in system_prompt_lower or "shoppable_content_hook" in user_prompt_lower:
        print("[MOCK LLM] Returning Shoppable Content Hook")
        return {
            "content": "✨ Entdecke den neuen Vo3lk3r Social Commerce Plugin! ✨\n\nDu willst direkt über Instagram verkaufen? Unser neues Plugin macht's möglich. 🛍️\n\n👉 Klicke auf den Shoppable Tag im Bild oder den Link in der Bio für 20% Rabatt auf dein erstes Jahr!\n\n#SocialCommerce #Shopify #InstagramShopping #Vo3lk3r",
            "usage": {"prompt_tokens": 150, "completion_tokens": 80, "total_tokens": 230},
            "model": "mock-social-model",
        }

    if "funnelbuilderagent" in system_prompt_lower or "social_commerce_funnel_strategy" in user_prompt_lower:
        print("[MOCK LLM] Returning Social Commerce Funnel Strategy")
        return {
            "content": "### Social Commerce Funnel Strategie: Instagram & Pinterest\n\n1. **Phase: Awareness (Native Tagging)**\n   - Einsatz von High-Quality Video Hooks mit integrierten Produkt-Tags auf Instagram Reels.\n   - Pinterest Idea Pins zur Demonstration der Produktvorteile.\n\n2. **Phase: Consideration (Community Engagement)**\n   - Automatisierte DMs bei Kommentaren mit spezifischen Keywords.\n   - Live-Shopping Events zur Beantwortung von Kundenfragen.\n\n3. **Phase: Conversion (Native Checkout)**\n   - Retargeting-Kampagnen für User, die Produkte in den Social-Warenkorb gelegt haben.\n   - Exklusive Social-Only Bundles über Shopify-Integration.",
            "usage": {"prompt_tokens": 200, "completion_tokens": 150, "total_tokens": 350},
            "model": "mock-social-model",
        }

    if "revenue intelligence" in system_prompt_lower or "roi_calculation" in user_prompt_lower:
        print("[MOCK LLM] Returning Enhanced Social Commerce ROI Analysis")
        return {
            "content": json.dumps(
                {
                    "projected_mrr": 24500,
                    "roi_percentage": 680.5,
                    "roas": 5.8,
                    "cac_estimate": 8.40,
                    "ltv_impact": "Sehr hoch (durch Native Social Retention)",
                    "analysis": "Die Social Commerce Strategie zeigt eine signifikante Steigerung der Conversion-Rate im Vergleich zu klassischen Ads. Die Integration von Shoppable Tags reduziert die Reibung im Checkout-Prozess massiv.",
                }
            ),
            "usage": {"prompt_tokens": 180, "completion_tokens": 100, "total_tokens": 280},
            "model": "mock-social-model",
        }

    return {
        "content": "Standard Social Commerce Response.",
        "usage": {"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70},
        "model": "mock-social-model",
    }


async def run_social_commerce_simulation():
    print("\n" + "=" * 60)
    print("🛍️ PHASE 150: SOCIAL COMMERCE EXTENSION SIMULATION")
    print("=" * 60 + "\n")

    # Set environment
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    orchestrator = AgentOrchestrator()
    mock_context = {"memory": [], "knowledge_mesh": [], "registers": {}, "environment": {"current_repo": "local"}}

    agents_to_test = ["ContentProducerAgent", "FunnelBuilderAgent", "RevenueIntelligenceAgent"]

    with (
        patch.object(LLMClient, "generate_async", side_effect=mock_llm_generate_async),
        patch.object(LLMClient, "is_available", return_value=True),
        patch.object(GlobalContextProvider, "get_context", new_callable=AsyncMock, return_value=mock_context),
    ):
        # Register agents
        for agent_name in agents_to_test:
            print(f"📦 Registering agent: {agent_name}")
            agent_instance = orchestrator._synthesize_agent(agent_name, agent_name)
            orchestrator.register_agent(name=agent_name, agent=agent_instance)

        # 1. Test Content Generation for Instagram
        print("\n--- Phase 1: Shoppable Content Generation ---")
        content_state = {
            "request": "Erstelle shoppable content für Instagram für das Vo3lk3r Plugin.",
            "platform": "instagram",
            "objective": "engagement_and_sales",
        }
        result1 = await orchestrator.run_workflow(workflow=["ContentProducerAgent"], initial_state=content_state)
        print(f"Status: {'✅' if result1.success else '❌'}")
        if result1.success:
            out = result1.agent_results["ContentProducerAgent"].output
            print(f"Output: {str(out)[:200]}...")

        # 2. Test Funnel Strategy
        print("\n--- Phase 2: Social Funnel Strategy ---")
        funnel_state = {
            "request": "Entwickle eine social commerce funnel strategie für den Shopify Launch.",
            "platform": "pinterest",
            "goal": "maximize_conversions",
        }
        result2 = await orchestrator.run_workflow(workflow=["FunnelBuilderAgent"], initial_state=funnel_state)
        print(f"Status: {'✅' if result2.success else '❌'}")
        if result2.success:
            out = result2.agent_results["FunnelBuilderAgent"].output
            print(f"Output: {str(out)[:200]}...")

        # 3. Test Revenue Intelligence with Social Context
        print("\n--- Phase 3: Social ROI Analysis ---")
        revenue_state = {
            "request": "Berechne den ROI für die geplante Social Commerce Kampagne.",
            "shopify_context": {"current_mrr": 10000, "average_order_value": 45, "social_traffic_share": 0.35},
        }
        result3 = await orchestrator.run_workflow(workflow=["RevenueIntelligenceAgent"], initial_state=revenue_state)
        print(f"Status: {'✅' if result3.success else '❌'}")
        if result3.success:
            out = result3.agent_results["RevenueIntelligenceAgent"].output
            print(f"ROAS: {out.get('roas')}")
            print(f"CAC: {out.get('cac_estimate')}")
            print(f"Analysis: {out.get('analysis')}")

    print("\n" + "=" * 60)
    print("🏁 SOCIAL COMMERCE SIMULATION COMPLETE")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    os.makedirs("logs", exist_ok=True)
    try:
        asyncio.run(run_social_commerce_simulation())
    except Exception as e:
        print(f"Simulation failed: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
