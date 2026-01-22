"""
Profiling script for AgentOrchestrator and MetaGovernor logic.
Simulates high load with multiple agents and complex dependencies.
"""

import asyncio
import cProfile
import pstats
import random
import sys
import time
from pathlib import Path
from typing import Any

# Ensure src is in path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig


class MockAgent(Agent):
    """Simulates agent work with CPU load and I/O wait."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        # Simulate CPU work
        start = time.time()
        while time.time() - start < 0.001:
            _ = [x**2 for x in range(100)]

        # Simulate I/O wait
        await asyncio.sleep(0.01)

        return {"processed": True, "by": self.config.name}


async def run_benchmark(num_agents: int = 50, complex_graph: bool = True):
    print(f"Setting up benchmark with {num_agents} agents (complex_graph={complex_graph})...")
    orchestrator = AgentOrchestrator(max_workers=10)

    workflow = []

    # Create agents
    for i in range(num_agents):
        name = f"agent_{i}"
        config = AgentConfig(name=name, agent_type="mock")
        agent = MockAgent(config)

        deps = []
        if complex_graph and i > 0:
            # Create random dependencies to previous agents
            # ensuring no cycles (only depend on smaller indices)
            num_deps = random.randint(0, 3)
            if num_deps > 0:
                potential_deps = [f"agent_{j}" for j in range(i)]
                deps = random.sample(potential_deps, min(len(potential_deps), num_deps))

        orchestrator.register_agent(name, agent, depends_on=deps)
        workflow.append(name)

    print("Starting workflow execution...")
    start_time = time.time()

    # We pass the full list of agents as 'workflow', the orchestrator should
    # resolve dependencies and execute them in correct order.
    result = await orchestrator.run_workflow(initial_state={"benchmark": True}, workflow=workflow)

    duration = time.time() - start_time
    print(f"Workflow completed in {duration:.4f}s")
    print(f"Success: {result.success}")
    if not result.success:
        print(f"Error: {result.error}")

    return result


def main():
    profiler = cProfile.Profile()
    profiler.enable()

    try:
        asyncio.run(run_benchmark(num_agents=50, complex_graph=True))
    except Exception as e:
        print(f"Benchmark failed: {e}")
    finally:
        profiler.disable()

        # Save stats
        stats_path = Path("output/profile_stats.prof")
        stats_path.parent.mkdir(parents=True, exist_ok=True)
        profiler.dump_stats(stats_path)

        # Print report
        stats = pstats.Stats(profiler).sort_stats("cumtime")
        print("\nTop 20 functions by cumulative time:")
        stats.print_stats(20)

        print(f"\nProfile stats saved to {stats_path}")


if __name__ == "__main__":
    main()
