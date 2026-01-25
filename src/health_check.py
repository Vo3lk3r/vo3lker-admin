import os
import sys
from pathlib import Path


def check_health():
    """
    Perform a comprehensive health check of the vo3lkr system.
    """
    try:
        # 1. Check if crucial directories are writable
        repo_root = Path(os.getenv("VO3LK3R_REPO_ROOT", "."))
        data_dir = repo_root / "data"
        logs_dir = repo_root / "logs"

        for d in [data_dir, logs_dir]:
            if d.exists() and not os.access(d, os.W_OK):
                print(f"Health check failed: Directory {d} is not writable.")
                return False

        # 2. Check if ChromaDB is accessible (if not ephemeral)
        try:
            from src.memory.manager import get_memory_manager

            memory = get_memory_manager()
            count = memory.vector_store.count()
            print(f"Memory Check: OK ({count} items)")
        except Exception as e:
            print(f"Health check failed (Memory): {e}")
            return False

        # 3. Check OTLP endpoint (optional but good to know)
        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
        if "localhost" not in otlp_endpoint and "127.0.0.1" not in otlp_endpoint:
            try:
                # Just a simple socket check or HEAD request if it's HTTP
                # For now, we'll just log it
                pass
            except Exception:
                pass

        print("Overall Health: OK")
        return True
    except Exception as e:
        print(f"Health check failed with exception: {e}")
        return False


if __name__ == "__main__":
    if check_health():
        sys.exit(0)
    else:
        sys.exit(1)
