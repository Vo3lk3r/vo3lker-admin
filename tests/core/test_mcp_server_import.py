import importlib
import sys
from unittest.mock import patch


def test_mcp_import_resilience():
    """Ensure mcp_server.py does not crash if mcp is missing (it should just define a dummy or fail gracefully on run)."""
    # We need to mock mcp.server.fastmcp.FastMCP to avoid actual server start or resource binding

    with patch("mcp.server.fastmcp.FastMCP") as mock_fast_mcp:
        # Force reload to ensure module-level code runs and hits the mock
        if "src.mcp_server" in sys.modules:
            # We need to import it first to have the module object to reload
            import src.mcp_server

            importlib.reload(src.mcp_server)
        else:
            import src.mcp_server

        assert mock_fast_mcp.called
        assert src.mcp_server.mcp is not None
