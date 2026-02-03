"""
Phase 114: Autonomous Tool Hot-Swapping.
Enables live-reloading of Python-based tool logic without system restarts.
"""

import logging
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger("HotSwapEngine")


class HotSwapEngine:
    """
    Manages dynamic loading and reloading of tool modules.
    """

    def __init__(self, tools_dir: Path | None = None):
        from src.config import get_settings

        settings = get_settings()
        self.tools_dir = tools_dir or Path(settings.repo_root) / "src" / "tools" / "autonomous"
        self.tools_dir.mkdir(parents=True, exist_ok=True)

        # Ensure the tools dir is in sys.path
        if str(self.tools_dir) not in sys.path:
            sys.path.append(str(self.tools_dir))

        # Cache for file-based modules (to avoid shadowing system packages)
        self._file_modules = {}

    def hot_swap_tool(self, tool_name: str, code: str) -> bool:
        """
        Writes code to a file and reloads the module.
        """
        import importlib.util
        import os

        # PHASE 114: Use lowercase for consistency
        module_name = tool_name.lower()
        file_path = self.tools_dir / f"{module_name}.py"

        from src.tracing import get_tracer

        tracer = get_tracer("hot_swap_engine")

        with tracer.start_as_current_span(f"hot_swap.{module_name}") as span:
            span.set_attribute("tool.name", tool_name)
            try:
                # 1. Write the new code with flush/sync to ensure disk persistence
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(code)
                    f.flush()
                    os.fsync(f.fileno())

                # 2. Invalidate caches to ensure the new file content is picked up
                importlib.invalidate_caches()

                # 3. Dynamic Import/Reload
                spec = importlib.util.spec_from_file_location(module_name, str(file_path))
                if spec is None or spec.loader is None:
                    raise ImportError(f"Could not load spec for {module_name} at {file_path}")

                # Create a fresh module object
                module = importlib.util.module_from_spec(spec)

                # Explicitly set the module in sys.modules BEFORE executing
                sys.modules[module_name] = module

                # Execute the module code in the new module's namespace
                spec.loader.exec_module(module)

                logger.info(f"PHASE 114: Tool '{module_name}' hot-swapped successfully. id: {id(module)}")
                return True
            except Exception as e:
                logger.error(f"HotSwapEngine: Failed to swap tool '{tool_name}': {e}")
                # If it failed, don't leave a broken module in sys.modules
                if tool_name.lower() in sys.modules:
                    del sys.modules[tool_name.lower()]
                span.record_exception(e)
                return False

    def cleanup_tool(self, tool_name: str) -> bool:
        """
        Removes a tool file and its module from memory.
        """
        module_name = tool_name.lower()
        file_path = self.tools_dir / f"{module_name}.py"
        ns_module_name = f"_vo3lkr_tool_{module_name}"

        try:
            # 1. Remove from sys.modules
            for name in [module_name, ns_module_name]:
                if name in sys.modules:
                    del sys.modules[name]

            # 2. Delete the file if it exists
            if file_path.exists():
                file_path.unlink()
                logger.info(f"PHASE 114: Tool '{module_name}' cleaned up from disk and memory.")

            return True
        except Exception as e:
            logger.error(f"HotSwapEngine: Failed to cleanup tool '{tool_name}': {e}")
            return False

    def get_tool_instance(self, tool_name: str, class_name: str) -> Any | None:
        """
        Retrieves an instance of a class from a hot-swapped module.
        Prioritizes synthesized tools over real libraries to avoid conflicts.
        """
        from src.tracing import get_tracer

        tracer = get_tracer("hot_swap_engine")

        with tracer.start_as_current_span(f"get_tool_instance.{tool_name}") as span:
            span.set_attribute("tool.name", tool_name)
            span.set_attribute("class.name", class_name)
            try:
                module_name = tool_name.lower()

                # PHASE 114: Check for collision between synthesized and real libraries
                has_synthesized = (self.tools_dir / f"{module_name}.py").exists()
                try:
                    import importlib.util

                    has_real = importlib.util.find_spec(module_name) is not None
                except (ImportError, ValueError):
                    has_real = False

                if has_synthesized and has_real:
                    logger.warning(
                        f"PHASE 114: Collision detected for tool '{module_name}'. Prioritizing synthesized file."
                    )

                # PHASE 114: Try to load synthesized tool from file first
                file_path = self.tools_dir / f"{module_name}.py"
                if file_path.exists():
                    import importlib.util

                    # Use a namespace-qualified name to avoid shadowing real packages
                    ns_module_name = f"_vo3lkr_tool_{module_name}"

                    spec = importlib.util.spec_from_file_location(ns_module_name, str(file_path))
                    if spec and spec.loader:
                        try:
                            module = importlib.util.module_from_spec(spec)
                            sys.modules[ns_module_name] = module
                            spec.loader.exec_module(module)
                            logger.error(f"PHASE 114: Loaded synthesized tool {module_name} successfully")

                            # Now try to get the class from this module
                            if hasattr(module, class_name):
                                tool_class = getattr(module, class_name)
                                return tool_class()

                            # Case-insensitive search
                            for attr in dir(module):
                                if attr.lower() == class_name.lower():
                                    tool_class = getattr(module, attr)
                                    return tool_class()

                            logger.error(f"PHASE 114: Class {class_name} not found in synthesized {module_name}")
                            return None
                        except Exception as e:
                            logger.error(f"PHASE 114: Failed to load synthesized tool {module_name}: {e}")
                            span.record_exception(e)

                # PHASE 114: Check sys.modules for hot-swapped custom modules
                module = sys.modules.get(module_name)
                if module:
                    if hasattr(module, class_name):
                        tool_class = getattr(module, class_name)
                        return tool_class()

                    for attr in dir(module):
                        if attr.lower() == class_name.lower():
                            tool_class = getattr(module, attr)
                            return tool_class()

                # PHASE 114: Fall back to real libraries via importlib
                import importlib

                try:
                    module = importlib.import_module(module_name)
                    if hasattr(module, class_name):
                        tool_class = getattr(module, class_name)
                        return tool_class()

                    for attr in dir(module):
                        if attr.lower() == class_name.lower():
                            tool_class = getattr(module, attr)
                            return tool_class()

                    logger.error(f"PHASE 114: Class {class_name} not found in {module_name}")
                    return None
                except ImportError:
                    logger.error(f"PHASE 114: Module {module_name} not found")
                    return None

            except Exception as e:
                logger.error(f"HotSwapEngine: Failed to get instance for '{tool_name}.{class_name}': {e}")
                span.record_exception(e)
                return None


# Singleton
_hot_swap_engine = None


def get_hot_swap_engine():
    global _hot_swap_engine
    if _hot_swap_engine is None:
        _hot_swap_engine = HotSwapEngine()
    return _hot_swap_engine


# PHASE 114: Resource Cleanup (Fix #7)


# Registering atexit for cleanup is no longer needed with TaskGroups
# and structured concurrency in Python 3.11+.
