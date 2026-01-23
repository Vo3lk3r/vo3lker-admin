from src.agents.base import Agent, AgentConfig
from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager


class ResearchAgent(Agent):
    """
    Agent that uses RAG to answer questions based on stored memory.
    """

    def __init__(self, name: str = "researcher"):
        super().__init__(AgentConfig(name=name, agent_type="rag"))
        self.memory = get_memory_manager()
        self.llm = LLMClient()

    async def _execute(self, input_data: dict) -> dict:
        query = input_data.get("query")
        if not query:
            raise ValueError("ResearchAgent requires 'query' in input_data")

        # 1. Retrieve Context
        context = self.memory.retrieve_context(query)

        # 2. Generate Answer
        prompt = f"""
        Answer the user query based ONLY on the provided context.
        If the answer is not in the context, say "I don't know based on my memory."

        Context:
        {context}

        User Query:
        {query}
        """

        response = self.llm.generate(system_prompt="You are a helpful research assistant.", user_prompt=prompt)

        return {"answer": response["content"], "context_used": context, "tokens": response["usage"]}
