import contextlib
import os
import sys
from pathlib import Path


def check_ollama():
    """Verify Ollama availability and model status."""
    try:
        import httpx

        base_url = "http://localhost:11434"

        # 1. Ping Ollama
        try:
            response = httpx.get(f"{base_url}/api/tags", timeout=2.0)
            if response.status_code != 200:
                print(f"Ollama Ping: Failed (Status {response.status_code})")
                return False

            # 2. Check for models
            data = response.json()
            models = [m["name"] for m in data.get("models", [])]
            required = ["llama3:latest", "mistral:latest"]  # Examples
            available_required = [
                m for m in required if m in models or m.split(":")[0] in [sm.split(":")[0] for sm in models]
            ]

            if available_required:
                print(f"Ollama Check: OK (Models: {', '.join(available_required)})")
                return True
            else:
                print(f"Ollama Check: Warning (No recommended models found. Available: {', '.join(models[:3])}...)")
                return True  # Still reachable
        except Exception as e:
            print(f"Ollama Check: Error (Not reachable at {base_url}): {e}")
            return False

    except ImportError:
        print("Ollama Check: Warning (httpx not installed, skipping)")
        return False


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

        # 3. Check Ollama Resilience (for background training)
        ollama_ok = check_ollama()
        if not ollama_ok:
            print("Health check warning: Ollama is not available. Background training might fail.")
            # We don't return False here as it's a warning for local dev, but for training it's critical

        # 4. Check OTLP endpoint (optional but good to know)
        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
        if "localhost" not in otlp_endpoint and "127.0.0.1" not in otlp_endpoint:
            with contextlib.suppress(Exception):
                # Just a simple socket check or HEAD request if it's HTTP
                # For now, we'll just log it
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
