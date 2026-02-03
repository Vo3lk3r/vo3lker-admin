import os
import subprocess
from pathlib import Path

import pytest


def find_digistore24_api_key() -> str | None:
    """
    Search for Digistore24 API key in common locations.
    """
    api_key = os.environ.get("DIGISTORE24_API_KEY")
    if api_key:
        return api_key

    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                if "DIGISTORE24_API_KEY" in line:
                    parts = line.strip().split("=", 1)
                    if len(parts) == 2:
                        api_key = parts[1].strip().strip('"').strip("'")
                        if api_key:
                            return api_key

    # Try .env.digistore24
    env_digi = Path(".env.digistore24")
    if env_digi.exists():
        return env_digi.read_text(encoding="utf-8").strip()

    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                '$cred = Get-StoredCredential -Target "Digistore24" -AsPlainText -ErrorAction SilentlyContinue; if ($cred) { $cred.Password }',
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.stdout.strip():
            return result.stdout.strip()
    except Exception:
        pass

    return "MOCK_API_KEY_FOR_TESTING"  # Fallback for tests if no real key found


@pytest.fixture
def api_key():
    return find_digistore24_api_key()
