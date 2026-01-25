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

    # Standard OpenAI (optional)
    openai_api_key: str | None

    # Evaluation constraints
    eval_max_duration_seconds: int

    # Cost Governance
    cost_max_input_tokens: int
    cost_max_output_tokens: int
    cost_max_retries: int
    cost_retry_delay: float

    # Logging
    log_level: str
    log_format: str
    timezone: str
    app_env: str

    # MCP
    mcp_server_name: str
    mcp_server_version: str

    # Optimization
    auto_optimize_prompts: bool

    # Stress Test Automation
    stress_test_automation_enabled: bool
    stress_test_interval_minutes: int

    # Memory
    memory_path: Path
    memory_collection_name: str
    federated_repos: list[Path]

    # Connectors
    data_inbox_dir: Path
    data_outbox_dir: Path

    # Dashboard Auth
    dashboard_user: str
    dashboard_password: str
    dashboard_auth_enabled: bool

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

    # Evaluation constraints
    eval_max_duration_seconds = _env_int("VO3LK3R_EVAL_MAX_DURATION_SECONDS", 60)

    # Logging
    log_level = _env("VO3LK3R_LOG_LEVEL", "INFO")
    app_env = _env("VO3LK3R_ENV", "dev")
    log_format = _env("VO3LK3R_LOG_FORMAT", "json" if app_env == "prod" else "text")

    # MCP
    mcp_server_name = _env("MCP_SERVER_NAME", "Vo3lk3r Automation")
    mcp_server_version = _env("MCP_SERVER_VERSION", "1.0.0")

    # Optimization
    auto_optimize_prompts = _env_bool("VO3LKR_AUTO_OPTIMIZE_PROMPTS", False)

    # Stress Test Automation
    stress_test_automation_enabled = _env_bool("VO3LKR_STRESS_TEST_AUTO", True)
    stress_test_interval_minutes = _env_int("VO3LKR_STRESS_TEST_INTERVAL", 60)

    # Memory
    memory_path = (repo_root / _env("VO3LKR_MEMORY_PATH", ".chroma_db")).resolve()
    memory_collection_name = _env("VO3LKR_MEMORY_COLLECTION", "vo3lkr_memory")
    federated_repos_raw = _env("VO3LKR_FEDERATED_REPOS", "")
    federated_repos = []
    if federated_repos_raw:
        for path_str in federated_repos_raw.split(","):
            path_str = path_str.strip()
            if path_str:
                federated_repos.append(Path(path_str).resolve())

    # Connectors
    data_inbox_dir = (repo_root / _env("VO3LKR_INBOX_DIR", "data/inbox")).resolve()
    data_outbox_dir = (repo_root / _env("VO3LKR_OUTBOX_DIR", "data/outbox")).resolve()

    # Dashboard Auth
    dashboard_user = _env("VO3LK3R_DASHBOARD_USER", "admin")
    dashboard_password = _env("VO3LK3R_DASHBOARD_PASSWORD", "")  # Default empty for safety
    dashboard_auth_enabled = _env_bool("VO3LK3R_AUTH_ENABLED", True)

    if dashboard_auth_enabled:
        if app_env == "prod":
            if not dashboard_password:
                raise ConfigError(
                    "Dashboard password must be set via VO3LK3R_DASHBOARD_PASSWORD in production.",
                    context=ErrorContext(
                        file_path="config.py",
                        function_name="load_settings",
                        affected_data={"dashboard_user": dashboard_user},
                    ),
                )
            if dashboard_password == "admin":
                raise ConfigError(
                    "Default password 'admin' is not allowed in production. Please set a secure password via VO3LK3R_DASHBOARD_PASSWORD.",
                    context=ErrorContext(
                        file_path="config.py",
                        function_name="load_settings",
                        affected_data={"dashboard_user": dashboard_user},
                    ),
                )
        elif not dashboard_password:
            # In dev, we can allow a default but warn strongly
            import sys

            print(
                "WARNING: VO3LK3R_DASHBOARD_PASSWORD is not set. Dashboard access might be restricted.", file=sys.stderr
            )

    # Cost Governance
    cost_max_input_tokens = int(os.getenv("VO3LKR_COST_MAX_INPUT_TOKENS", "3000"))
    cost_max_output_tokens = int(os.getenv("VO3LKR_COST_MAX_OUTPUT_TOKENS", "1000"))
    cost_max_retries = int(os.getenv("VO3LKR_COST_MAX_RETRIES", "3"))
    cost_retry_delay = float(os.getenv("VO3LKR_COST_RETRY_DELAY", "1.0"))

    return Settings(
        # Project Paths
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
        eval_max_duration_seconds=eval_max_duration_seconds,
        # Cost Governance
        cost_max_input_tokens=cost_max_input_tokens,
        cost_max_output_tokens=cost_max_output_tokens,
        cost_max_retries=cost_max_retries,
        cost_retry_delay=cost_retry_delay,
        # Azure OpenAI (optional)
        azure_openai_endpoint=_env("AZURE_OPENAI_ENDPOINT", ""),
        azure_openai_api_key=_env("AZURE_OPENAI_API_KEY", ""),
        azure_openai_deployment=_env("AZURE_OPENAI_DEPLOYMENT", ""),
        azure_openai_api_version=_env("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
        # Standard OpenAI
        openai_api_key=_env("OPENAI_API_KEY", ""),
        # Logging
        log_level=log_level,
        log_format=log_format,
        timezone=_env("VO3LK3R_TZ", "Europe/Berlin"),
        app_env=app_env,
        # MCP
        mcp_server_name=mcp_server_name,
        mcp_server_version=mcp_server_version,
        # Optimization
        auto_optimize_prompts=auto_optimize_prompts,
        # Stress Test Automation
        stress_test_automation_enabled=stress_test_automation_enabled,
        stress_test_interval_minutes=stress_test_interval_minutes,
        # Memory
        memory_path=memory_path,
        memory_collection_name=memory_collection_name,
        federated_repos=federated_repos,
        # Connectors
        data_inbox_dir=data_inbox_dir,
        data_outbox_dir=data_outbox_dir,
        # Dashboard Auth
        dashboard_user=dashboard_user,
        dashboard_password=dashboard_password,
        dashboard_auth_enabled=dashboard_auth_enabled,
        # Denylist
        denylist={".DS_Store", "Thumbs.db", "__pycache__", "output", "out", "backup", ".venv", ".git"},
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
