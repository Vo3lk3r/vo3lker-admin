import ast
import os
import re
from typing import Any

import structlog

from src.llm_client import LLMClient
from src.prompts import render

logger = structlog.get_logger(__name__)


class ToolSynthesizer:
    """
    PHASE 111: Self-Synthesizing MCP Tools.
    Allows agents to generate their own Python-based tools dynamically.
    """

    def __init__(self):
        from src.agents.hot_swap_engine import get_hot_swap_engine

        self.llm = LLMClient(tuning_mode="precise")
        self.hot_swap = get_hot_swap_engine()
        self.tools_dir = str(self.hot_swap.tools_dir)

    async def synthesize_tool(self, tool_name: str, requirement: str) -> dict[str, Any]:
        """Generates Python code for a tool based on requirements."""

        system_prompt = render("tool_synthesizer_system")
        user_prompt = render("tool_synthesizer_user", tool_name=tool_name, requirement=requirement)

        logger.info(f"PHASE 111: Synthesizing tool '{tool_name}'...")

        response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=1500)

        code = response["content"]

        # Clean code (remove markdown backticks if LLM ignored instructions)
        if "```" in code:
            code_match = re.search(r"```(?:python)?\n(.*?)\n```", code, re.DOTALL)
            if code_match:
                code = code_match.group(1).strip()
            else:
                code = re.sub(r"```python\n|```", "", code).strip()
        else:
            # If no backticks, it might still have some conversational text before/after
            # Try to find the class definition as a starting point
            class_match = re.search(r"(class\s+" + re.escape(tool_name) + r".*)", code, re.DOTALL)
            if class_match:
                code = class_match.group(1).strip()

        # Enforce class name match (PHASE 114)
        try:
            tree = ast.parse(code)
            found_class = None
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    found_class = node.name
                    break

            if found_class and found_class != tool_name:
                logger.warning(f"PHASE 114: Renaming synthesized class '{found_class}' to '{tool_name}'")
                # Use regex with word boundaries to replace all occurrences safely
                code = re.sub(r"\b" + re.escape(found_class) + r"\b", tool_name, code)
        except Exception as e:
            logger.warning(f"PHASE 114: Failed to enforce class name: {e}")

        # Validate syntax
        try:
            compile(code, f"{tool_name}.py", "exec")
        except SyntaxError as e:
            logger.error(f"PHASE 111: Syntax error in synthesized tool '{tool_name}': {e}")
            logger.debug(f"PHASE 111: Failed code:\n{code}")
            return {"success": False, "error": f"SyntaxError: {e}"}

        # Save tool
        file_path = os.path.join(self.tools_dir, f"{tool_name.lower()}.py")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)

        logger.info(f"PHASE 111: Tool '{tool_name}' saved to {file_path}")

        return {
            "success": True,
            "tool_name": tool_name,
            "file_path": file_path,
            "code": code,
            "code_preview": code[:200] + "...",
        }

    async def diagnose_failure(self, error_trace: str, tool_code: str) -> dict[str, Any]:
        """Analyzes a tool failure and suggests a fix."""
        system_prompt = render("tool_diagnostician_system")
        user_prompt = render("tool_diagnostician_user", error_trace=error_trace, tool_code=tool_code)

        logger.info("PHASE 111: Diagnosing failure in tool code...")
        response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=1000)
        return response

    def load_tool(self, tool_name: str):
        """PHASE 114: Dynamically loads a synthesized tool via HotSwapEngine."""
        return self.hot_swap.get_tool_instance(tool_name, tool_name)

    async def close(self) -> None:
        """Closes the tool synthesizer."""
        if hasattr(self, "llm"):
            await self.llm.close()
        logger.info("PHASE 111: ToolSynthesizer closed.")


_synthesizer = None


def get_tool_synthesizer():
    global _synthesizer
    if _synthesizer is None:
        _synthesizer = ToolSynthesizer()
    return _synthesizer
