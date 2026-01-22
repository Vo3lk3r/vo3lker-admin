from pathlib import Path


def get_version() -> str:
    """
    Get the project version from pyproject.toml.
    Acts as the Single Source of Truth accessor.
    """
    try:
        # If installed as package
        from importlib.metadata import PackageNotFoundError, version

        try:
            return version("vo3lkr-automation")
        except PackageNotFoundError:
            pass

        # Fallback: Read pyproject.toml directly (dev mode / script mode)
        root = Path(__file__).resolve().parent.parent
        pyproject = root / "pyproject.toml"
        if pyproject.exists():
            content = pyproject.read_text(encoding="utf-8")
            for line in content.splitlines():
                if line.strip().startswith("version ="):
                    # Extract "1.1.0" from version = "1.1.0"
                    return line.split("=")[1].strip().strip('"').strip("'")

        return "unknown"
    except Exception:
        return "unknown"


__version__ = get_version()
