import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path.cwd()))

from src.prompts import _PROMPTS_CACHE, _load_cache, get_template


def test_prompt_loading():
    print("Testing prompt loading...")
    try:
        _load_cache()
        print(f"Cache size: {len(_PROMPTS_CACHE)}")

        target = "neural_dna_optimization"
        if target in _PROMPTS_CACHE:
            print(f"SUCCESS: Found '{target}' in cache.")
            template = get_template(target)
            print(f"Template starts with: {template[:50]}...")
        else:
            print(f"FAILURE: '{target}' NOT found in cache.")
            # Let's see some keys
            keys = list(_PROMPTS_CACHE.keys())
            print(f"First 5 keys: {keys[:5]}")
            print(f"Last 5 keys: {keys[-5:]}")

    except Exception as e:
        print(f"ERROR during loading: {e}")


if __name__ == "__main__":
    test_prompt_loading()
