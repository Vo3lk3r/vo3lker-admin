"""Central configuration entry point for vo3lkr.

Sprint 0 Goal:
- Single source of truth for all environment variables
- Validated defaults with type safety
- Easy import: `from src.config import load_settings`

Usage:
    from src.config import load_settings, Settings

    settings = load_settings()
    print(settings.repo_root)
    print(settings.otlp_endpoint)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from src.errors import ConfigError, ErrorContext, RangeValidationError


def _env(name: str, default: str = "") -> str:
    """Read environment variable with default fallback."""
    value = os.getenv(name)
    return default if value is None else value


def _env_int(name: str, default: int) -> int:
    """Read integer environment variable with default fallback."""
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    """Read boolean environment variable (1/true/yes = True)."""
    value = os.getenv(name, "").lower()
    if not value:
        return default
    return value in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    """Centralized configuration for vo3lkr automation framework.

    All environment variables are documented here.
    Immutable (frozen=True) to prevent accidental mutation.
    """

    # Core paths
    repo_root: Path
    ssot_root: Path
    vo3lkr_home: Path | None

    # Output directories
    output_dir: Path
    exports_dir: Path

    # Tracing
    otlp_endpoint: str
    tracing_enabled: bool
    tracing_service_name: str

    # Compliance
    patch_max_mb: int
    debug_paths: bool
    no_cache: bool

    # Evaluation
    evaluation_output: Path | None
    evaluation_debug: bool

    # Azure OpenAI (optional)
    azure_openai_endpoint: str | None
    azure_openai_api_key: str | None
    azure_openai_deployment: str | None
    azure_openai_api_version: str

    # Logging
    log_level: str
    log_format: str
    timezone: str
    app_env: str

    # MCP
    mcp_server_name: str

    # Denylist
    denylist: set[str]
    denylist_ext: set[str]


def load_settings() -> Settings:
    """Load and validate configuration from environment variables.

    Returns:
        Settings: Validated configuration object

    Raises:
        ValueError: If required paths don't exist or are invalid

    Example:
        >>> settings = load_settings()
        >>> print(settings.repo_root)
        WindowsPath('C:/Users/volke/Vo3lk3r/02_PROJECTS/vo3lkr-setup-check')
    """
    # Detect repo root (current working directory or explicit override)
    repo_root_str = _env("VO3LK3R_REPO_ROOT", os.getcwd())
    try:
        repo_root = Path(repo_root_str).resolve()
    except Exception as e:
        raise ConfigError(
            f"Invalid repo root path: {repo_root_str}",
            context=ErrorContext(
                file_path="config.py", function_name="load_settings", affected_data={"repo_root_str": repo_root_str}
            ),
        ) from e

    # SSOT root (default: 01_SYSTEM under repo root)
    ssot_root_str = _env("VO3LK3R_SSOT_ROOT", "")
    if ssot_root_str:
        ssot_root = Path(ssot_root_str).resolve()
    else:
        ssot_root = (repo_root / "01_SYSTEM").resolve()

    # Vo3lk3r home (optional parent directory)
    vo3lkr_home_str = _env("VO3LK3R_HOME", "")
    vo3lkr_home = Path(vo3lkr_home_str).resolve() if vo3lkr_home_str else None

    # Output paths
    output_dir = (repo_root / _env("VO3LK3R_OUTPUT_DIR", "output")).resolve()
    exports_dir = (repo_root / _env("VO3LK3R_EXPORTS_DIR", "exports")).resolve()

    # Evaluation paths (optional)
    eval_output_str = _env("VO3LK3R_EVAL_OUTPUT", "")
    evaluation_output = Path(eval_output_str).resolve() if eval_output_str else None

    # Validate patch_max_mb
    patch_max_mb_value = _env_int("VO3LK3R_PATCH_MAX_MB", 25)
    if patch_max_mb_value <= 0:
        raise RangeValidationError(
            "patch_max_mb",
            min_val=1,
            actual=patch_max_mb_value,
            context=ErrorContext(
                file_path="config.py", function_name="load_settings", affected_data={"env_var": "VO3LK3R_PATCH_MAX_MB"}
            ),
        )

    # Logging
    log_level = _env("VO3LK3R_LOG_LEVEL", "INFO")
    app_env = _env("VO3LK3R_ENV", "dev")
    log_format = _env("VO3LK3R_LOG_FORMAT", "json" if app_env == "prod" else "text")

    return Settings(
        # Paths
        repo_root=repo_root,
        ssot_root=ssot_root,
        vo3lkr_home=vo3lkr_home,
        output_dir=output_dir,
        exports_dir=exports_dir,
        # Tracing
        otlp_endpoint=_env("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318"),
        tracing_enabled=not _env_bool("VO3LK3R_DISABLE_OTLP", False),
        tracing_service_name=_env("OTEL_SERVICE_NAME", "vo3lkr-automation"),
        # Compliance
        patch_max_mb=patch_max_mb_value,
        debug_paths=_env_bool("VO3LK3R_DEBUG_PATHS", False),
        no_cache=_env_bool("VO3LK3R_NO_CACHE", False),
        # Evaluation
        evaluation_output=evaluation_output,
        evaluation_debug=_env_bool("VO3LK3R_EVAL_DEBUG", False),
        # Azure OpenAI (optional)
        azure_openai_endpoint=_env("AZURE_OPENAI_ENDPOINT", ""),
        azure_openai_api_key=_env("AZURE_OPENAI_API_KEY", ""),
        azure_openai_deployment=_env("AZURE_OPENAI_DEPLOYMENT", ""),
        azure_openai_api_version=_env("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
        # Logging
        log_level=log_level,
        log_format=log_format,
        timezone=_env("VO3LK3R_TZ", "Europe/Berlin"),
        app_env=app_env,
        # MCP
        mcp_server_name=_env("MCP_SERVER_NAME", "Vo3lk3r Automation"),
        # Denylist — consolidated from all safety rules (see SAFETY.md §1)
        denylist={
            ".DS_Store",
            "Thumbs.db",
            "__pycache__",
            "output",
            "out",
            "backup",
            ".venv",
            "venv",
            ".git",
            "reports",
            "node_modules",
            "dist",
            "build",
            ".pytest_cache",
            ".mypy_cache",
        },
        denylist_ext={".pyc"},
    )


# Singleton instance (lazy-loaded on first import)
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get cached settings instance (singleton pattern).

    Returns:
        Settings: Cached configuration (loads on first call)
    """
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings


# Alias for easier import
settings = get_settings()


__all__ = [
    "Settings",
    "load_settings",
    "get_settings",
    "settings",
]
