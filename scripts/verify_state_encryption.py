import asyncio
import json
import os
from pathlib import Path

from src.config import get_settings
from src.shared_state import SharedStateManager


async def verify_encryption():
    print("--- PHASE 145: State Encryption Verification ---")

    settings = get_settings()
    test_state_file = Path("output/test_encrypted_state.json")
    if test_state_file.exists():
        test_state_file.unlink()

    # Force encryption enabled for this test
    os.environ["VO3LK3R_STATE_ENCRYPTION_ENABLED"] = "true"
    # Ensure we use InMemoryBackend for local file test
    os.environ["USE_REDIS"] = "false"

    print(f"Testing with file: {test_state_file}")

    from src.shared_state import InMemoryBackend

    backend = InMemoryBackend(state_file=test_state_file)
    state_manager = SharedStateManager(backend=backend)

    # 1. Set some sensitive data
    print("Setting sensitive state...")
    await state_manager.set("agent_secrets.api_key", "sk-vo3lk3r-secret-12345", agent_name="SecurityTester")
    await state_manager.set("mission.status", "classified", agent_name="SecurityTester")

    # 2. Trigger save
    print("Triggering save...")
    await state_manager.backend.save()

    # 3. Inspect the file content
    if test_state_file.exists():
        content = test_state_file.read_text(encoding="utf-8")
        print("\nRaw file content (should be encrypted base64, not JSON):")
        print(f"Content snippet: {content[:100]}...")

        try:
            json.loads(content)
            print("❌ ERROR: File content is plain JSON! Encryption failed.")
            return False
        except json.JSONDecodeError:
            print("✅ SUCCESS: File content is not JSON (likely encrypted).")
    else:
        print("❌ ERROR: State file was not created.")
        return False

    # 4. Try loading it back
    print("\nLoading state back...")
    new_backend = InMemoryBackend(state_file=test_state_file)
    new_state_manager = SharedStateManager(backend=new_backend)
    await new_state_manager.backend.load()

    val = new_state_manager.get("agent_secrets.api_key")
    if val == "sk-vo3lk3r-secret-12345":
        print(f"✅ SUCCESS: Decrypted value matches: {val}")
    else:
        print(f"❌ ERROR: Decryption failed or value mismatch: {val}")
        return False

    print("\n--- Verification Complete ---")
    return True


if __name__ == "__main__":
    # Ensure output dir exists
    Path("output").mkdir(exist_ok=True)
    asyncio.run(verify_encryption())
