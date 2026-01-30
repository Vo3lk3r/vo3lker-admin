import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path.cwd()))

from src.prompts import _PROMPTS_CACHE, _load_cache, get_template


def debug_prompts():
    print("Checking prompt registry...")
    try:
        _load_cache(force=True)
        print(f"Cache size: {len(_PROMPTS_CACHE)}")

        target_id = "neural_dna_optimization"
        if target_id in _PROMPTS_CACHE:
            print(f"SUCCESS: Found '{target_id}'")
            # print(f"Content: {_PROMPTS_CACHE[target_id]['text'][:100]}...")
        else:
            print(f"FAILURE: '{target_id}' NOT FOUND in cache.")
            print(f"First 10 IDs: {list(_PROMPTS_CACHE.keys())[:10]}")

        # Try get_template
        template = get_template(target_id)
        print(f"get_template('{target_id}') returned {len(template)} characters.")

    except Exception as e:
        print(f"ERROR: {e}")


if __name__ == "__main__":
    debug_prompts()
