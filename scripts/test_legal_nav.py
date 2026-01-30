import asyncio
import json
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from src.mcp_server import consult_legal_navigator


async def test_legal_navigator():
    print("Testing LegalNavigatorAgent via MCP Tool...")

    # Test 1: Social Law inquiry
    request = "Ich habe eine Frage zum Bürgergeld und Fristen beim Jobcenter."
    print(f"\nRequest: {request}")
    response = await consult_legal_navigator(request)
    data = json.loads(response)
    print(f"Status: {data.get('status')}")
    print(f"Case Type: {data.get('case_type')}")
    print(f"Urgency: {data.get('urgency')}")
    print(f"Action Plan Steps: {len(data.get('action_plan', []))}")

    # Test 2: Existing Case (Mocked in SSOT or just via ID pattern)
    request2 = "Update zu Fall ABC-123. Was sind die nächsten Schritte?"
    print(f"\nRequest: {request2}")
    response2 = await consult_legal_navigator(request2)
    data2 = json.loads(response2)
    print(f"Status: {data2.get('status')}")
    # Note: ABC-123 might not exist in mock SSOT, but it should be detected as a case ID
    print(f"Original Request: {data2.get('original_request')}")


if __name__ == "__main__":
    asyncio.run(test_legal_navigator())
