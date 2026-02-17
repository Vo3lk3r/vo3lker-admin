from typing import Any

from src.agents.base import Agent, AgentConfig
from src.llm_client import LLMClient
from src.logging_config import get_logger
from src.prompts import render

logger = get_logger("DynamicAgentLoader")


class DynamicAgentLoader:
    """
    Phase 22: Dynamic Agent Loader.
    Allows for just-in-time creation of specialized agent classes and instances.
    """

    @staticmethod
    def create_agent_class(agent_type: str, base_class: type[Agent] = Agent) -> type[Agent]:
        """
        Dynamically creates a new Agent subclass for a specific type.
        """
        normalized_type = str(agent_type or "").strip()
        if not normalized_type:
            normalized_type = "generalist"
        class_name = "".join(word.capitalize() for word in normalized_type.split("_")) + "Agent"

        def dynamic_init(self, config: AgentConfig):
            base_class.__init__(self, config)
            self.llm = LLMClient()
            self.logger.info(f"Dynamic agent {config.name} (type={config.agent_type}) initialized.")

        async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
            payload = input_data if isinstance(input_data, dict) else {}
            task = payload.get("task") or payload.get("goal") or "Execute specialized task."
            self.logger.info(f"Executing dynamic agent {self.config.name} for task: {task[:50]}...")

            system_prompt = render(
                "dynamic_agent_loader_system", AGENT_TYPE=self.config.agent_type, AGENT_NAME=self.config.name
            )
            user_prompt = render("dynamic_agent_loader_user", TASK=task, CONTEXT=str(payload.get("context", "None")))

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)
            content = ""
            if isinstance(response, dict):
                content = str(response.get("content", ""))
            elif response is not None:
                content = str(response)

            return {
                "status": "success",
                "output": content,
                "agent_type": self.config.agent_type,
                "agent_name": self.config.name,
            }

        new_class = type(class_name, (base_class,), {"__init__": dynamic_init, "_execute": _execute})

        logger.info(f"Dynamically created agent class: {class_name}")
        return new_class

    @staticmethod
    def instantiate_dynamic_agent(name: str, agent_type: str, **kwargs) -> Agent:
        """
        Creates a class and instantiates it in one go.
        """
        normalized_type = str(agent_type or "").strip() or "generalist"
        agent_class = DynamicAgentLoader.create_agent_class(normalized_type)
        config = AgentConfig(name=name, agent_type=normalized_type, **kwargs)
        return agent_class(config)
