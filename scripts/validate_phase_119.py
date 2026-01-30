import asyncio
import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

from src.memory.knowledge_graph import KnowledgeGraph


async def validate_kg_parsing():
    print("--- Phase 119: Knowledge Graph JSON Parsing Validation ---")

    # Mock content that looks like LLM output with comments and markdown
    mock_llm_output = """
```json
{
  "entities": [
    {
      "id": "agent_01",
      "label": "Agent",
      "name": "FinanceController",
      "properties": {
        "status": "active", // Current state
        "capability": "audit"
      }
    },
    {
      "id": "task_42",
      "label": "Task",
      "name": "Quarterly Audit",
      "properties": {
        "priority": "high"
      }
    }
  ],
  "relations": [
    {
      "source": "agent_01",
      "target": "task_42",
      "type": "EXECUTES",
      "properties": {
        "timestamp": "2026-01-28"
      }
    }
  ]
}
```
"""

    kg = KnowledgeGraph()

    # We'll use a small trick: since kg.extract_entities calls llm.generate_async,
    # and we want to test the parsing logic inside, we'll manually call the parsing logic
    # or mock the LLM response.

    # The actual fix was in src/memory/knowledge_graph.py using resonance_engine._parse_json_robustly
    from src.governance.emotional_resonance import ResonanceEngine

    resonance_engine = ResonanceEngine()

    print("Testing robust parsing with mock LLM output...")
    data = resonance_engine._parse_json_robustly(mock_llm_output)

    if data and "entities" in data and len(data["entities"]) == 2:
        print("✅ SUCCESS: Robust parsing handled markdown and comments correctly.")
        print(f"Entities found: {[e['name'] for e in data['entities']]}")
        print(f"Relations found: {len(data.get('relations', []))}")
    else:
        print("❌ FAILURE: Robust parsing failed to extract entities.")
        print(f"Parsed data: {data}")


if __name__ == "__main__":
    asyncio.run(validate_kg_parsing())
