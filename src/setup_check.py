#!/usr/bin/env python3
"""
Vo3lk3r Setup Check Implementation.
Validates environment, configuration, dependencies, and directory structure.
"""

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

import structlog
import yaml

from src.logging_config import configure_logging

# Configure logging
configure_logging()
logger = structlog.get_logger("setup_check")


def check_python_version() -> bool:
    """Check if Python version is compatible."""
    required = (3, 8)
    current = sys.version_info[:2]
    if current < required:
        logger.error(
            "Python version mismatch",
            current=sys.version.split()[0],
            required=f"{required[0]}.{required[1]}",
        )
        return False
    logger.info("Python version OK", version=sys.version.split()[0])
    return True


def check_dependencies() -> bool:
    """Check if critical dependencies are installed."""
    required_modules = [
        "yaml",  # PyYAML
        "pydantic",
        "filelock",
        "pytest",
        "dotenv",  # python-dotenv
    ]
    missing = []
    for mod in required_modules:
        if importlib.util.find_spec(mod) is None:
            missing.append(mod)

    if missing:
        logger.error("Missing dependencies", missing=missing)
        return False
    logger.info("Dependencies OK")
    return True


def check_config_files(project_root: Path) -> bool:
    """Check if critical configuration files exist and are valid."""
    config_path = project_root / "meta_governor_config.yaml"
    if not config_path.exists():
        logger.error("Missing configuration", path=str(config_path))
        return False

    try:
        with open(config_path, encoding="utf-8") as f:
            yaml.safe_load(f)
        logger.info("Configuration valid", config=config_path.name)
    except yaml.YAMLError as e:
        logger.error("Invalid YAML", config=config_path.name, error=str(e))
        return False

    return True


def check_directories(project_root: Path) -> bool:
    """Check if critical directories exist or can be created."""
    required_dirs = ["src", "eval", "output", "output/audit"]

    ok = True
    for d in required_dirs:
        path = project_root / d
        if not path.exists():
            try:
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Created directory", directory=d)
            except OSError as e:
                logger.error("Failed to create directory", directory=d, error=str(e))
                ok = False
        elif not path.is_dir():
            logger.error("Path exists but is not a directory", path=d)
            ok = False

    # Check write permission for output
    output_dir = project_root / "output"
    if output_dir.exists():
        test_file = output_dir / ".write_test"
        try:
            test_file.touch()
            test_file.unlink()
            logger.info("Output directory writable")
        except OSError:
            logger.error("Output directory NOT writable")
            ok = False

    return ok


def write_audit_shim(project_root: Path) -> None:
    """Write the audit shim file as expected by the legacy check."""

    audit_dir = project_root / "output" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    report_path = audit_dir / "AUDIT_SHIM.txt"
    timestamp = datetime.now(UTC).isoformat()

    content = f"AUDIT_SHIM=1\nNOTE=Verified by src/setup_check.py\nROOT={project_root}\nUTC={timestamp}\nSTATUS=OK\n"

    try:
        report_path.write_text(content, encoding="utf-8")
        logger.info(f"Written audit shim: {report_path}")
        print(f"AUDIT_REPORT_PATH={report_path}")  # Required output format
    except Exception as e:
        logger.error(f"Failed to write audit shim: {e}")


def main():
    project_root = Path(__file__).parent.parent.resolve()
    logger.info(f"Project root: {project_root}")

    checks = [
        check_python_version,
        check_dependencies,
        lambda: check_config_files(project_root),
        lambda: check_directories(project_root),
    ]

    all_passed = True
    for check in checks:
        if not check():
            all_passed = False

    if all_passed:
        logger.info("Setup check PASSED")
        write_audit_shim(project_root)
        sys.exit(0)
    else:
        logger.error("Setup check FAILED")
        sys.exit(1)


if __name__ == "__main__":
    main()
