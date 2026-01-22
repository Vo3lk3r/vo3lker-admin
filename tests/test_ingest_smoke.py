import sys
from pathlib import Path

# Add project root to sys.path
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from src.ingest import _resolve_ssot_root  # noqa: E402


def test_imports():
    print("Imports OK")


def test_resolve_ssot():
    root = _resolve_ssot_root(project_root, None)
    print(f"SSOT Root: {root}")
    expected = (project_root / "01_SYSTEM").resolve()
    assert root == expected, f"Expected {expected}, got {root}"


if __name__ == "__main__":
    test_imports()
    test_resolve_ssot()
