"""Central configuration entry point (template).

Goal:
- single place to read environment variables
- validated defaults
- easy import in all modules
"""

from __future__ import annotations

from dataclasses import dataclass
import os


def _env(name: str, default: str = "") -> str:
    v = os.getenv(name)
    return default if v is None else v


@dataclass(frozen=True)
class Settings:
    timezone: str = "Europe/Berlin"
    log_level: str = "INFO"


def load_settings() -> Settings:
    return Settings(
        timezone=_env("VO3LKR_TZ", "Europe/Berlin"),
        log_level=_env("VO3LKR_LOG_LEVEL", "INFO"),
    )
