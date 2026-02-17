import importlib
import sys
import types
from unittest.mock import MagicMock


def test_mcp_import_resilience():
    """Ensure mcp_server.py does not crash if mcp is missing (it should just define a dummy or fail gracefully on run)."""
    # Inject a fake `mcp.server.fastmcp` module so import path is stable
    # even when the real package is unavailable.
    fake_mcp = types.ModuleType("mcp")
    fake_server = types.ModuleType("mcp.server")
    fake_fastmcp = types.ModuleType("mcp.server.fastmcp")
    fake_fastmcp.FastMCP = MagicMock()
    fake_mcp.server = fake_server
    fake_server.fastmcp = fake_fastmcp

    old_modules = {}
    for name, module in {
        "mcp": fake_mcp,
        "mcp.server": fake_server,
        "mcp.server.fastmcp": fake_fastmcp,
    }.items():
        old_modules[name] = sys.modules.get(name)
        sys.modules[name] = module

    try:
        if "src.mcp_server" in sys.modules:
            import src.mcp_server

            importlib.reload(src.mcp_server)
        else:
            import src.mcp_server

        assert fake_fastmcp.FastMCP.called
        assert src.mcp_server.mcp is not None
    finally:
        for name, old in old_modules.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old
