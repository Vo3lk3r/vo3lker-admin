#!/usr/bin/env python3
"""
Vo3lk3r Setup Check Implementation.
Validates environment, configuration, dependencies, and directory structure.
"""

import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add project root to sys.path to allow 'from src...' imports
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import structlog
import yaml

from src.logging_config import configure_logging
from src.version import __version__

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


def check_run_id_propagation() -> bool:
    """Check if VO3LK3R_RUN_ID is propagated or can be set."""
    # This script might be run without the wrapper, so we just check if we can read/write env
    # In a real scenario, the wrapper sets it.
    # We'll check if we can access os.environ.
    try:
        import os

        _ = os.environ
        # If running via vo3lkr.ps1, it should be set.
        # But this script is also the 'doctor'.
        # We warn if not set, but don't fail as it might be a direct run.
        val = os.environ.get("VO3LKR_RUN_ID") or os.environ.get("VO3LK3R_RUN_ID")
        if val:
            logger.info("Run ID context active", run_id=val)
        else:
            logger.warning("No VO3LKR_RUN_ID in environment (OK if running standalone)")
        return True
    except Exception as e:
        logger.error("Environment access failed", error=str(e))
        return False


def check_denylist_load(project_root: Path) -> bool:
    """Check if denylist can be loaded from settings."""
    try:
        # We need to add src to path if not already
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        from src.config import settings

        if not isinstance(settings.denylist, list | tuple | set):
            logger.error("Denylist is not a list/tuple/set", type=type(settings.denylist))
            return False
        logger.info("Denylist loaded", count=len(settings.denylist))
        return True
    except Exception as e:
        logger.error("Failed to load denylist from settings", error=str(e))
        return False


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


def check_cache_access(project_root: Path) -> bool:
    """Check if cache directory is accessible and writable."""
    cache_dir = project_root / ".cache"
    if not cache_dir.exists():
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Created cache directory", path=str(cache_dir))
        except OSError as e:
            logger.error("Failed to create cache directory", error=str(e))
            return False

    # Try writing a test file
    test_file = cache_dir / ".write_test"
    try:
        test_file.write_text("test")
        test_file.unlink()
        logger.info("Cache directory writable", path=str(cache_dir))
        return True
    except OSError as e:
        logger.error("Cache directory NOT writable", error=str(e))
        return False


def check_logging_handlers() -> bool:
    """Check if logging handlers are configured correctly."""
    # This is a bit meta since we are already logging, but we can check the root logger
    import logging

    root = logging.getLogger()
    if not root.handlers:
        logger.warning("No handlers on root logger (structlog might be handling it separately)")
        # In our setup, structlog configures stdlib logging, so root should have handlers or at least be propagated
        return True  # Not a hard fail

    logger.info("Logging handlers active", count=len(root.handlers), handlers=[str(h) for h in root.handlers])
    return True


def check_node_environment() -> bool:
    """Check if Node.js and npm are installed (required for dashboard)."""
    try:
        # Check Node.js
        node_res = subprocess.run(["node", "--version"], capture_output=True, text=True, check=False, shell=True)
        if node_res.returncode != 0:
            logger.warning("Node.js not found (required for dashboard)", error=node_res.stderr.strip())
            return False

        node_version = node_res.stdout.strip()
        logger.info("Node.js found", version=node_version)

        # Check npm
        npm_res = subprocess.run(["npm", "--version"], capture_output=True, text=True, check=False, shell=True)
        if npm_res.returncode != 0:
            logger.warning("npm not found (required for dashboard)", error=npm_res.stderr.strip())
            return False

        npm_version = npm_res.stdout.strip()
        logger.info("npm found", version=npm_version)

        return True
    except Exception as e:
        logger.error("Failed to check Node.js environment", error=str(e))
        return False


def check_requirements_consistency(project_root: Path) -> bool:
    """Check if packages in requirements.txt are installed."""
    req_path = project_root / "requirements.txt"
    if not req_path.exists():
        logger.error("requirements.txt not found", path=str(req_path))
        return False

    try:
        from importlib.metadata import PackageNotFoundError, version
    except ImportError:
        # Fallback for older python versions if necessary, but 3.8+ is required
        logger.warning("importlib.metadata not available")
        return True

    missing = []
    try:
        with open(req_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Skip editable installs or urls for now
                if line.startswith("-e") or "://" in line:
                    continue

                # Parse package name (simple split on common operators)
                # e.g. "pydantic>=2.0.0" -> "pydantic"
                pkg_name = line.split(">")[0].split("<")[0].split("=")[0].strip()

                # Handle brackets e.g. "fastapi[standard]"
                pkg_name = pkg_name.split("[")[0].strip()

                try:
                    version(pkg_name)
                except PackageNotFoundError:
                    missing.append(pkg_name)

    except Exception as e:
        logger.error("Failed to parse requirements.txt", error=str(e))
        return False

    if missing:
        logger.error("Missing requirements from requirements.txt", missing=missing)
        return False

    logger.info("requirements.txt consistency OK")
    return True


def check_production_security() -> bool:
    """Check if production security settings are valid."""
    import os

    env = os.environ.get("VO3LK3R_ENV", "dev")
    if env != "prod":
        logger.info(f"Skipping production security check (env={env})")
        return True

    # Check Dashboard Password
    pw = os.environ.get("VO3LK3R_DASHBOARD_PASSWORD", "admin")
    auth_val = os.environ.get("VO3LK3R_AUTH_ENABLED", "true").lower()
    auth = auth_val not in ("false", "0", "no", "off")

    if auth and pw == "admin":
        logger.error("Production Security Violation: Default password 'admin' is not allowed in production.")
        return False

    logger.info("Production security checks passed")
    return True


def check_evaluator_config(project_root: Path) -> bool:
    """Check if evaluator configurations are valid."""
    gates_path = project_root / "eval" / "configs" / "gates.yaml"
    metrics_path = project_root / "eval" / "configs" / "metrics.yaml"

    if not gates_path.exists():
        logger.error("Missing gates configuration", path=str(gates_path))
        return False

    if not metrics_path.exists():
        logger.error("Missing metrics configuration", path=str(metrics_path))
        return False

    try:
        with open(gates_path, encoding="utf-8") as f:
            gates = yaml.safe_load(f)

        # Check for latency_p95
        latency = gates.get("gates", {}).get("latency_p95", {})
        if not latency:
            logger.warning("No latency_p95 gate defined")
        elif "max" in latency:
            logger.info(f"Latency P95 threshold: {latency['max']}ms")

        return True
    except Exception as e:
        logger.error("Failed to parse evaluator config", error=str(e))
        return False


def write_audit_shim(project_root: Path) -> None:
    """Write the audit shim file as expected by the legacy check."""

    audit_dir = project_root / "output" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    report_path = audit_dir / "AUDIT_SHIM.txt"
    timestamp = datetime.now(timezone.utc).isoformat()

    content = f"AUDIT_SHIM=1\nNOTE=Verified by src/setup_check.py\nROOT={project_root}\nUTC={timestamp}\nSTATUS=OK\n"

    try:
        report_path.write_text(content, encoding="utf-8")
        logger.info(f"Written audit shim: {report_path}")
        print(f"AUDIT_REPORT_PATH={report_path}")  # Required output format
    except Exception as e:
        logger.error(f"Failed to write audit shim: {e}")


def main():
    parser = argparse.ArgumentParser(description="Vo3lk3r Setup Doctor")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    args = parser.parse_args()

    configure_logging()

    project_root = Path(__file__).parent.parent.resolve()

    captured_logs = []
    if not args.json:
        logger.info(f"Project root: {project_root}")
        logger.info(f"Vo3lk3r Version: {__version__}")
    else:
        # Capture logs instead of printing to stdout to preserve JSON integrity
        import logging

        root_logger = logging.getLogger()
        # Remove existing StreamHandlers
        for h in root_logger.handlers[:]:
            if isinstance(h, logging.StreamHandler):
                root_logger.removeHandler(h)

        # Add capturing handler
        class ListHandler(logging.Handler):
            def emit(self, record):
                captured_logs.append({"level": record.levelname, "message": record.getMessage(), "logger": record.name})

        root_logger.addHandler(ListHandler())
        root_logger.setLevel(logging.INFO)

    checks = {
        "python_version": check_python_version,
        "dependencies": check_dependencies,
        "run_id": check_run_id_propagation,
        "config_files": lambda: check_config_files(project_root),
        "directories": lambda: check_directories(project_root),
        "denylist": lambda: check_denylist_load(project_root),
        "cache": lambda: check_cache_access(project_root),
        "logging": check_logging_handlers,
        "node": check_node_environment,
        "security": check_production_security,
        "requirements": lambda: check_requirements_consistency(project_root),
        "eval_config": lambda: check_evaluator_config(project_root),
    }

    results = {}
    all_passed = True

    for name, check in checks.items():
        try:
            passed = check()
            results[name] = "OK" if passed else "FAIL"
            if not passed:
                all_passed = False
        except Exception as e:
            results[name] = f"ERROR: {e}"
            all_passed = False
            logger.error(f"Check {name} crashed", error=str(e))

    if args.json:
        output = {
            "status": "OK" if all_passed else "FAIL",
            "version": __version__,
            "checks": results,
            "project_root": str(project_root),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "logs": captured_logs,
        }
        print(json.dumps(output, indent=2))
        sys.exit(0 if all_passed else 1)
    else:
        if all_passed:
            logger.info("Setup check PASSED")
            write_audit_shim(project_root)
            sys.exit(0)
        else:
            logger.error("Setup check FAILED")
            sys.exit(1)


if __name__ == "__main__":
    main()
