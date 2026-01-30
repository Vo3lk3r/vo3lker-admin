import os
import sys
from datetime import datetime

# Set PYTHONPATH to root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.memory.manager import get_memory_manager


def test_memory():
    print("Testing memory add...")
    memory = get_memory_manager()
    memory.add(content=f"TEST MEMORY {datetime.now().isoformat()}", metadata={"type": "test"})
    print("Memory add successful.")


if __name__ == "__main__":
    test_memory()
