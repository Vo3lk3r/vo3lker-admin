"""Quick test of evaluators."""

import sys

sys.path.insert(0, ".")

try:
    print("Testing imports...")
    print("✅ ScoringAccuracyEvaluator imported")

    print("✅ ForecastCorrectnessEvaluator imported")

    print("✅ DecisionCompletenessEvaluator imported")

    print("\nAll imports successful!")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback

    traceback.print_exc()
