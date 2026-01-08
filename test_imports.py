#!/usr/bin/env python3
"""Test script to verify all critical module imports."""

import sys

print("Testing critical module imports...")
print()

try:
    from src.errors import Vo3lk3rError, ComplianceError, ConfigError, FileAccessError, IOError_
    print("✓ src.errors - All error classes imported successfully")
except Exception as e:
    print(f"✗ src.errors - Import failed: {e}")
    sys.exit(1)

try:
    from src.config import get_settings, load_settings
    print("✓ src.config - Settings loader imported successfully")
except Exception as e:
    print(f"✗ src.config - Import failed: {e}")
    sys.exit(1)

try:
    from src.automation import run_automation
    print("✓ src.automation - Automation module imported successfully")
except Exception as e:
    print(f"✗ src.automation - Import failed: {e}")
    sys.exit(1)

try:
    from src.compliance_snapshot import main as compliance_main
    print("✓ src.compliance_snapshot - Compliance module imported successfully")
except Exception as e:
    print(f"✗ src.compliance_snapshot - Import failed: {e}")
    sys.exit(1)

try:
    from src.case_pack import build_case_pack
    print("✓ src.case_pack - Case pack module imported successfully")
except Exception as e:
    print(f"✗ src.case_pack - Import failed: {e}")
    sys.exit(1)

try:
    from eval.evaluators.semantic_quality import SemanticQualityEvaluator
    print("✓ eval.evaluators.semantic_quality - Semantic evaluator imported successfully")
except Exception as e:
    print(f"✗ eval.evaluators.semantic_quality - Import failed: {e}")
    sys.exit(1)

try:
    from eval.evaluators.data_integrity import DataIntegrityEvaluator
    print("✓ eval.evaluators.data_integrity - Data integrity evaluator imported successfully")
except Exception as e:
    print(f"✗ eval.evaluators.data_integrity - Import failed: {e}")
    sys.exit(1)

print()
print("✅ All critical module imports successful!")
