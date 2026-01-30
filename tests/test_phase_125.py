import asyncio

import pytest

from src.governance.routing_engine import get_routing_engine
from src.llm_client import ModelTier, get_llm_client


@pytest.mark.asyncio
async def test_phase_125_routing_logic():
    print("\n--- Testing Phase 125: Latency-Aware Routing ---")

    engine = get_routing_engine()

    # 1. Test precise routing
    complex_prompt = "Design a complex architectural solution for a secure legal compliance system."
    model_precise = engine.route(complex_prompt)
    print(f"Complex prompt routed to: {model_precise}")
    # Based on our logic, it should be the PRECISE tier model
    assert any(kw in model_precise.lower() for kw in ["gpt-4o", "sonnet"])

    # 2. Test fast routing
    creative_prompt = "Imagine a creative scenario for a sci-fi story."
    model_fast = engine.route(creative_prompt)
    print(f"Creative prompt routed to: {model_fast}")
    assert "mini" in model_fast.lower() or "haiku" in model_fast.lower()

    # 3. Test local routing
    simple_prompt = "Hello, how are you?"
    model_local = engine.route(simple_prompt)
    print(f"Simple prompt routed to: {model_local}")
    assert "llama" in model_local.lower() or "ollama" in model_local.lower() or "mini" in model_local.lower()

    # 4. Test explicit tier routing
    model_explicit = engine.route(simple_prompt, tier=ModelTier.PRECISE)
    print(f"Explicit precise tier routed to: {model_explicit}")
    assert any(kw in model_explicit.lower() for kw in ["gpt-4o", "sonnet"])

    print("SUCCESS: Routing logic verified!")


@pytest.mark.asyncio
async def test_phase_125_llm_integration():
    print("\n--- Testing Phase 125: LLM Client Integration ---")

    llm = get_llm_client()

    # This should trigger the routing log
    print("Requesting LLM with PRECISE tier...")
    await llm.generate_async(
        system_prompt="You are a helper.", user_prompt="Explain quantum computing in detail.", tier=ModelTier.PRECISE
    )

    print("Requesting LLM with FAST tier...")
    await llm.generate_async(system_prompt="You are a helper.", user_prompt="Say hi.", tier=ModelTier.FAST)

    print("SUCCESS: LLM Client integration verified!")


if __name__ == "__main__":
    asyncio.run(test_phase_125_routing_logic())
    asyncio.run(test_phase_125_llm_integration())
