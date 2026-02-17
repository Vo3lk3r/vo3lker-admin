from typing import Any

import structlog

from src.agents.hot_swap_engine import get_hot_swap_engine
from src.agents.tool_diagnosis import get_tool_diagnosis_agent
from src.agents.tool_synthesizer import get_tool_synthesizer
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


class AutonomousToolManager:
    """
    PHASE 111/114: Autonomous Tool Manager.
    Handles the registry, execution, and hot-swapping of self-synthesized tools.
    """

    def __init__(self):
        self.synthesizer = get_tool_synthesizer()
        self.hot_swap = get_hot_swap_engine()
        self.state = get_shared_state_manager()
        self.active_tools = {}

    async def request_capability(self, agent_name: str, requirement: str) -> dict[str, Any]:
        """
        Agents can call this to request a tool they don't have.
        """
        # 1. Generate a unique name for the tool
        import hashlib

        h = hashlib.sha256(requirement.encode()).hexdigest()[:8]
        tool_name = f"AutoTool_{h}"

        logger.info(f"PHASE 111: Agent '{agent_name}' requests capability: {requirement}")

        # 2. Synthesize
        result = await self.synthesizer.synthesize_tool(tool_name, requirement)

        if result["success"]:
            # 3. Register in State
            await self.state.set(
                f"tool:autonomous:{tool_name}",
                {"created_by": agent_name, "requirement": requirement, "file_path": result["file_path"]},
                agent_name="tool_manager",
            )

            # PHASE 114: Hot-Swap activation (ensure module is loaded)
            self.hot_swap.hot_swap_tool(tool_name, result["code"])

            # Track locally
            self.active_tools[tool_name] = result["file_path"]

            return {"success": True, "tool_name": tool_name}
        else:
            return {"success": False, "error": result.get("error")}

    async def validate_tool_speculatively(self, tool_name: str, **kwargs) -> dict[str, Any]:
        """
        PHASE 131: Speculative tool validation.
        Runs the tool in a forked state environment to check for errors or side-effects.
        """
        from src.testing.simulation_runner import SimulationRunner

        tool_instance = self.synthesizer.load_tool(tool_name)
        if not tool_instance:
            return {"success": False, "error": "Tool not found"}

        runner = SimulationRunner()

        async def _tool_action(state_manager: Any, **tool_kwargs):
            # In Phase 131, we assume the tool can take an optional state_manager
            # or we could temporarily replace the global one if needed.
            # For now, we just call the execute method.
            try:
                # Some tools might need the state manager to be injected
                if hasattr(tool_instance, "state"):
                    old_state = tool_instance.state
                    tool_instance.state = state_manager
                    try:
                        res = await tool_instance.execute(**tool_kwargs)
                    finally:
                        tool_instance.state = old_state
                else:
                    res = await tool_instance.execute(**tool_kwargs)
                return {"success": True, "output": res}
            except Exception as e:
                return {"success": False, "error": str(e)}

        self.logger.info(f"PHASE 131: Speculatively validating tool '{tool_name}'...")
        result = await runner.run_speculative_action(_tool_action, source_state_manager=self.state, **kwargs)
        return result

    async def run_tool(self, tool_name: str, **kwargs) -> Any:
        """Executes a synthesized tool with automatic self-healing (Phase 114)."""
        tool_instance = self.synthesizer.load_tool(tool_name)
        if not tool_instance:
            logger.error(f"PHASE 111: Tool '{tool_name}' not found or could not be loaded.")
            return None

        try:
            logger.info(f"PHASE 111: Running autonomous tool '{tool_name}'...")
            result = await tool_instance.execute(**kwargs)
            return result
        except Exception as e:
            logger.error(f"PHASE 111: Error executing tool '{tool_name}': {e}")

            # PHASE 114: Autonomous Diagnosis and Healing
            diagnosis_agent = get_tool_diagnosis_agent()
            diagnosis = await diagnosis_agent.run(
                {"tool_name": tool_name, "last_error": str(e), "error_context": kwargs}
            )

            if diagnosis.status == "success":
                findings = diagnosis.output.get("llm_analysis", "No detailed analysis available.")
                remediation = diagnosis.output.get("remediation")

                logger.info(f"PHASE 114: Diagnosis findings for '{tool_name}': {findings}")

                if remediation:
                    logger.info(f"PHASE 114: Attempting self-healing for '{tool_name}' using: {remediation}")
                    # Re-synthesize with remediation hints
                    new_requirement = (
                        f"Fix the following tool: {tool_name}. "
                        f"Original requirement: {self.active_tools.get(tool_name, 'Unknown')}. "
                        f"Error was: {e}. "
                        f"Diagnosis remediation: {remediation}"
                    )
                    heal_result = await self.synthesizer.synthesize_tool(tool_name, new_requirement)

                    if heal_result["success"]:
                        logger.info(f"PHASE 114: Tool '{tool_name}' healed and hot-swapped. Retrying...")
                        self.hot_swap.hot_swap_tool(tool_name, heal_result["code"])

                        # Retry the execution
                        try:
                            # Re-load the healed instance
                            healed_instance = self.synthesizer.load_tool(tool_name)
                            if healed_instance:
                                return await healed_instance.execute(**kwargs)
                        except Exception as retry_err:
                            logger.error(f"PHASE 114: Retry failed after healing '{tool_name}': {retry_err}")

            return None

    async def close(self) -> None:
        """Closes the tool manager and its engines."""
        if hasattr(self, "synthesizer") and hasattr(self.synthesizer, "close"):
            await self.synthesizer.close()
        logger.info("PHASE 111: AutonomousToolManager closed.")


_manager = None


def get_autonomous_tool_manager():
    global _manager
    if _manager is None:
        _manager = AutonomousToolManager()
    return _manager


async def reset_autonomous_tool_manager_singleton_async():
    """Resets the AutonomousToolManager singleton instance asynchronously."""
    global _manager
    if _manager is not None:
        await _manager.close()
        _manager = None


def reset_autonomous_tool_manager_singleton():
    """Resets the AutonomousToolManager singleton instance."""
    global _manager
    _manager = None
