"""
Dependency Management Layer - Phase 55 Extension.
Ensures that all required modules and functions are available before execution.
"""

import importlib
import logging

logger = logging.getLogger("DependencyManager")


class DependencyError(Exception):
    """Raised when a required dependency is missing."""

    pass


def check_dependencies(modules: list[str], symbols: list[str] | None = None) -> bool:
    """
    Checks if the specified modules and symbols are available.

    Args:
        modules: List of module names (e.g., ['os', 'src.llm_cache'])
        symbols: List of symbol names in format 'module:symbol' (e.g., ['src.llm_cache:get_llm_cache'])

    Returns:
        True if all dependencies are met, False otherwise.

    Raises:
        DependencyError: If a dependency is missing.
    """
    missing = []
    module_entries = modules if isinstance(modules, list) else []
    symbol_entries = symbols if isinstance(symbols, list) else []

    # Check modules
    for mod_name in module_entries:
        mod_name = str(mod_name).strip()
        if not mod_name:
            missing.append("Invalid module name ''")
            continue
        try:
            importlib.import_module(mod_name)
        except ImportError:
            missing.append(f"Module '{mod_name}' not found")

    # Check symbols
    if symbol_entries:
        for sym_entry in symbol_entries:
            sym_entry = str(sym_entry).strip()
            if ":" not in sym_entry:
                missing.append(f"Invalid symbol format '{sym_entry}' (expected 'module:symbol')")
                continue

            mod_name, sym_name = sym_entry.split(":", 1)
            mod_name = mod_name.strip()
            sym_name = sym_name.strip()
            if not mod_name or not sym_name:
                missing.append(f"Invalid symbol format '{sym_entry}' (expected 'module:symbol')")
                continue
            try:
                mod = importlib.import_module(mod_name)
                if not hasattr(mod, sym_name):
                    missing.append(f"Symbol '{sym_name}' not found in module '{mod_name}'")
            except ImportError:
                missing.append(f"Module '{mod_name}' (for symbol '{sym_name}') not found")

    if missing:
        error_msg = "Missing dependencies:\n- " + "\n- ".join(missing)
        logger.error(error_msg)
        raise DependencyError(error_msg)

    return True


def validate_agent_dependencies(agent_class_name: str, requirements: dict) -> bool:
    """
    Validates dependencies for a specific agent class.
    """
    logger.info(f"Validating dependencies for {agent_class_name}...")
    if not isinstance(requirements, dict):
        logger.warning(f"Dependency validation failed for {agent_class_name}: invalid requirements payload")
        return False
    try:
        return check_dependencies(modules=requirements.get("modules", []), symbols=requirements.get("symbols", []))
    except DependencyError as e:
        logger.warning(f"Dependency validation failed for {agent_class_name}: {e}")
        return False
