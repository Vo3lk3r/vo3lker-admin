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

from dotenv import load_dotenv

from src.errors import ConfigError, ErrorContext, RangeValidationError

# Load public defaults first, then local secret overrides.
load_dotenv(".env", override=False)
load_dotenv(".env.secrets.local", override=True)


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
    llm_requests_per_minute: int

    # Persistence
    state_file: Path
    state_backend: str
    redis_url: str
    cost_max_retries: int
    cost_retry_delay: float

    # Logging
    log_level: str
    log_format: str
    timezone: str
    app_env: str
    log_retention_days: int

    # MCP
    mcp_server_name: str
    mcp_server_version: str
    self_healing_enabled: bool

    # Optimization
    auto_optimize_prompts: bool

    # LLM Cache
    llm_cache_enabled: bool
    llm_cache_semantic_enabled: bool
    llm_cache_path: Path

    # Ollama
    ollama_model: str

    # Stress Test Automation
    stress_test_automation_enabled: bool
    stress_test_interval_minutes: int
    automation_max_files: int

    # Workflow limits
    workflow_max_steps: int

    # Memory
    memory_path: Path
    memory_collection_name: str
    federated_repos: list[Path]

    # Connectors
    data_inbox_dir: Path
    data_outbox_dir: Path
    connector_system_id: str
    enabled_connectors: list[str]
    connector_zip_default: bool
    connector_skip_processed: bool
    telegram_bot_token: str | None
    telegram_bot_name: str | None
    telegram_chat_id: str | None

    # Dashboard Auth
    dashboard_user: str
    dashboard_password: str
    dashboard_auth_enabled: bool

    # Denylist
    denylist: set[str]
    denylist_ext: set[str]

    # Knowledge Base
    kb_blocked_paths: list[str]
    kb_allowlist_agents: list[str]
    kb_redact_pii: bool
    kb_max_chars: int
    kb_index_enabled: bool
    kb_index_collection: str
    kb_index_dir: Path
    kb_index_chunk_size: int
    kb_index_chunk_overlap: int
    kb_index_max_files: int
    kb_index_rebuild: bool
    kb_store_redacted: bool
    kb_max_file_bytes: int
    kb_max_pdf_pages: int
    kb_max_docx_paragraphs: int
    kb_disabled_agents: list[str]
    kb_classification_map: dict[str, str]

    # Phase 99-100: Maintenance & Sovereignty
    mainnet_anchoring_enabled: bool
    maintenance_interval_hours: int
    sovereign_policy_file: Path

    # Monetization
    stripe_api_key: str | None

    # Security
    secret_backend: str
    admin_override_token: str
    state_encryption_enabled: bool

    # Connectors (Extended)
    youtube_api_key: str | None
    tiktok_access_token: str | None
    shopify_shop_url: str | None
    shopify_access_token: str | None
    digistore24_api_key: str | None

    # Quantum Resilience
    quantum_secret: str
    quantum_salt: str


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
    state_file = (repo_root / _env("VO3LK3R_STATE_FILE", "state.json")).resolve()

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
    self_healing_enabled = _env_bool("VO3LK3R_SELF_HEALING", True)

    # Optimization
    auto_optimize_prompts = _env_bool("VO3LK3R_AUTO_OPTIMIZE", True)

    # LLM Cache
    llm_cache_enabled = _env_bool("VO3LK3R_LLM_CACHE_ENABLED", True)
    llm_cache_semantic_enabled = _env_bool("VO3LK3R_LLM_CACHE_SEMANTIC", True)
    llm_cache_path = (repo_root / _env("VO3LK3R_LLM_CACHE_PATH", ".cache/llm_cache.json")).resolve()

    # Ollama
    ollama_model = _env("VO3LK3R_OLLAMA_MODEL", "llama3.1:8b")

    # Stress Test Automation
    stress_test_automation_enabled = _env_bool("VO3LK3R_STRESS_TEST_ENABLED", False)
    stress_test_interval_minutes = _env_int("VO3LK3R_STRESS_TEST_INTERVAL", 60)
    automation_max_files = _env_int("VO3LK3R_AUTOMATION_MAX_FILES", 1000)

    # Workflow limits
    workflow_max_steps = _env_int("VO3LK3R_WORKFLOW_MAX_STEPS", 50)

    # Memory
    memory_path = (repo_root / _env("VO3LK3R_MEMORY_PATH", ".chroma_db")).resolve()
    memory_collection_name = _env("VO3LK3R_MEMORY_COLLECTION", "vo3lkr_memory")
    federated_repos_raw = _env("VO3LK3R_FEDERATED_REPOS", "")
    federated_repos = []
    if federated_repos_raw:
        for path_str in federated_repos_raw.split(","):
            path_str = path_str.strip()
            if path_str:
                federated_repos.append(Path(path_str).resolve())

    # Connectors
    data_inbox_dir = (repo_root / _env("VO3LK3R_INBOX_DIR", "data/inbox")).resolve()
    data_outbox_dir = (repo_root / _env("VO3LK3R_OUTBOX_DIR", "data/outbox")).resolve()
    connector_system_id = _env("VO3LK3R_CONNECTOR_SYSTEM_ID", "vo3lkr-01")
    enabled_connectors = _env("VO3LK3R_ENABLED_CONNECTORS", "telegram,email").split(",")
    enabled_connectors = [c.strip() for c in enabled_connectors if c.strip()]
    connector_zip_default = _env_bool("VO3LK3R_CONNECTOR_ZIP_DEFAULT", True)
    connector_skip_processed = _env_bool("VO3LK3R_CONNECTOR_SKIP_PROCESSED", True)

    # Dashboard Auth
    dashboard_user = _env("VO3LK3R_DASHBOARD_USER", "admin")
    dashboard_password = _env("VO3LK3R_DASHBOARD_PASSWORD", "admin" if app_env != "prod" else "")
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
    cost_max_input_tokens = int(os.getenv("VO3LK3R_COST_MAX_INPUT_TOKENS", "3000"))
    cost_max_output_tokens = int(os.getenv("VO3LK3R_COST_MAX_OUTPUT_TOKENS", "1000"))
    cost_max_retries = int(os.getenv("VO3LK3R_COST_MAX_RETRIES", "3"))
    cost_retry_delay = float(os.getenv("VO3LK3R_COST_RETRY_DELAY", "1.0"))
    llm_requests_per_minute = _env_int("VO3LK3R_LLM_RPM", 60)

    # Denylist
    # Default denylist expanded to include common generated/output dirs
    denylist = set(_env("VO3LK3R_DENYLIST", ".git,node_modules,.venv,output,out,backup,__pycache__").split(","))
    denylist_ext = set(_env("VO3LK3R_DENYLIST_EXT", ".pyc,.exe,.dll").split(","))

    # Knowledge Base
    kb_blocked_paths = _env("VO3LK3R_KB_BLOCKED_PATHS", "jobcenter").split(",")
    kb_blocked_paths = [p.strip().lower() for p in kb_blocked_paths if p.strip()]
    kb_allowlist_agents = _env("VO3LK3R_KB_ALLOWLIST_AGENTS", "legal_navigator,LegalNavigatorAgent").split(",")
    kb_allowlist_agents = [a.strip().lower() for a in kb_allowlist_agents if a.strip()]
    kb_redact_pii = _env_bool("VO3LK3R_KB_REDACT_PII", True)
    kb_max_chars = _env_int("VO3LK3R_KB_MAX_CHARS", 2000)
    kb_index_enabled = _env_bool("VO3LK3R_KB_INDEX_ENABLED", True)
    kb_index_collection = _env("VO3LK3R_KB_INDEX_COLLECTION", "vo3lkr_kb")
    kb_index_dir = (repo_root / _env("VO3LK3R_KB_INDEX_DIR", "data/kb_index")).resolve()
    kb_index_chunk_size = _env_int("VO3LK3R_KB_INDEX_CHUNK_SIZE", 1200)
    kb_index_chunk_overlap = _env_int("VO3LK3R_KB_INDEX_CHUNK_OVERLAP", 200)
    kb_index_max_files = _env_int("VO3LK3R_KB_INDEX_MAX_FILES", 500)
    kb_index_rebuild = _env_bool("VO3LK3R_KB_INDEX_REBUILD", False)
    kb_store_redacted = _env_bool("VO3LK3R_KB_STORE_REDACTED", True)
    kb_max_file_bytes = _env_int("VO3LK3R_KB_MAX_FILE_BYTES", 5_000_000)
    kb_max_pdf_pages = _env_int("VO3LK3R_KB_MAX_PDF_PAGES", 50)
    kb_max_docx_paragraphs = _env_int("VO3LK3R_KB_MAX_DOCX_PARAGRAPHS", 1000)
    kb_disabled_agents = _env("VO3LK3R_KB_DISABLED_AGENTS", "").split(",")
    kb_disabled_agents = [a.strip().lower() for a in kb_disabled_agents if a.strip()]
    kb_classification_raw = _env(
        "VO3LK3R_KB_CLASSIFICATION",
        "jobcenter:restricted,book:internal,default:public",
    )
    kb_classification_map: dict[str, str] = {}
    for item in kb_classification_raw.split(","):
        if ":" not in item:
            continue
        key, value = item.split(":", 1)
        key = key.strip().lower()
        value = value.strip().lower()
        if key and value:
            kb_classification_map[key] = value
    if "default" not in kb_classification_map:
        kb_classification_map["default"] = "public"

    # Phase 99-100: Maintenance & Sovereignty
    mainnet_anchoring_enabled = _env_bool("VO3LK3R_MAINNET_ANCHORING", True)
    maintenance_interval_hours = _env_int("VO3LK3R_MAINTENANCE_INTERVAL", 24)
    sovereign_policy_file = (repo_root / _env("VO3LK3R_SOVEREIGN_POLICY", "governance/sovereign_policy.json")).resolve()

    # Monetization
    stripe_api_key = _env("STRIPE_API_KEY", "")

    # Security
    admin_override_token = _env("VO3LK3R_ADMIN_OVERRIDE_TOKEN", "")
    if not admin_override_token:
        admin_override_token = "VO3LK3R_ADMIN_OVERRIDE"

    if app_env == "prod" and admin_override_token == "VO3LK3R_ADMIN_OVERRIDE":
        raise ConfigError(
            "Default admin override token is not allowed in production. Set VO3LK3R_ADMIN_OVERRIDE_TOKEN.",
            context=ErrorContext(
                file_path="config.py",
                function_name="load_settings",
                affected_data={"env_var": "VO3LK3R_ADMIN_OVERRIDE_TOKEN"},
            ),
        )
    state_encryption_enabled = _env_bool("VO3LK3R_STATE_ENCRYPTION_ENABLED", True)

    default_quantum_secret = "default_quantum_resonance_seed_2026_lattice_v1"
    default_quantum_salt = "lattice_salt_phase_145_vo3lk3r_v1"
    quantum_secret = _env("VO3LK3R_QUANTUM_SECRET", default_quantum_secret)
    quantum_salt = _env("VO3LK3R_QUANTUM_SALT", default_quantum_salt)
    if app_env == "prod" and (quantum_secret == default_quantum_secret or quantum_salt == default_quantum_salt):
        raise ConfigError(
            "Default quantum secrets are not allowed in production. Set VO3LK3R_QUANTUM_SECRET and VO3LK3R_QUANTUM_SALT.",
            context=ErrorContext(
                file_path="config.py",
                function_name="load_settings",
                affected_data={
                    "env_vars": ["VO3LK3R_QUANTUM_SECRET", "VO3LK3R_QUANTUM_SALT"],
                },
            ),
        )

    log_retention_days = _env_int("VO3LK3R_LOG_RETENTION_DAYS", 90)
    if log_retention_days <= 0:
        raise RangeValidationError(
            "log_retention_days",
            min_val=1,
            actual=log_retention_days,
            context=ErrorContext(
                file_path="config.py",
                function_name="load_settings",
                affected_data={"env_var": "VO3LK3R_LOG_RETENTION_DAYS"},
            ),
        )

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
        llm_requests_per_minute=llm_requests_per_minute,
        cost_max_retries=cost_max_retries,
        cost_retry_delay=cost_retry_delay,
        state_file=state_file,
        state_backend=_env("VO3LK3R_STATE_BACKEND", "memory"),
        redis_url=_env("VO3LK3R_REDIS_URL", "redis://localhost:6379"),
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
        log_retention_days=log_retention_days,
        # MCP
        mcp_server_name=mcp_server_name,
        mcp_server_version=mcp_server_version,
        self_healing_enabled=self_healing_enabled,
        # Optimization
        auto_optimize_prompts=auto_optimize_prompts,
        # LLM Cache
        llm_cache_enabled=llm_cache_enabled,
        llm_cache_semantic_enabled=llm_cache_semantic_enabled,
        llm_cache_path=llm_cache_path,
        # Ollama
        ollama_model=ollama_model,
        # Stress Test Automation
        stress_test_automation_enabled=stress_test_automation_enabled,
        stress_test_interval_minutes=stress_test_interval_minutes,
        automation_max_files=automation_max_files,
        # Memory
        memory_path=memory_path,
        memory_collection_name=memory_collection_name,
        federated_repos=federated_repos,
        # Connectors
        data_inbox_dir=data_inbox_dir,
        data_outbox_dir=data_outbox_dir,
        connector_system_id=connector_system_id,
        enabled_connectors=enabled_connectors,
        connector_zip_default=connector_zip_default,
        connector_skip_processed=connector_skip_processed,
        telegram_bot_token=_env("TELEGRAM_BOT_TOKEN", ""),
        telegram_bot_name=_env("TELEGRAM_BOT_NAME", ""),
        telegram_chat_id=_env("TELEGRAM_CHAT_ID", ""),
        # Dashboard Auth
        dashboard_user=dashboard_user,
        dashboard_password=dashboard_password,
        dashboard_auth_enabled=dashboard_auth_enabled,
        # Denylist
        denylist=denylist,
        denylist_ext=denylist_ext,
        # Knowledge Base
        kb_blocked_paths=kb_blocked_paths,
        kb_allowlist_agents=kb_allowlist_agents,
        kb_redact_pii=kb_redact_pii,
        kb_max_chars=kb_max_chars,
        kb_index_enabled=kb_index_enabled,
        kb_index_collection=kb_index_collection,
        kb_index_dir=kb_index_dir,
        kb_index_chunk_size=kb_index_chunk_size,
        kb_index_chunk_overlap=kb_index_chunk_overlap,
        kb_index_max_files=kb_index_max_files,
        kb_index_rebuild=kb_index_rebuild,
        kb_store_redacted=kb_store_redacted,
        kb_max_file_bytes=kb_max_file_bytes,
        kb_max_pdf_pages=kb_max_pdf_pages,
        kb_max_docx_paragraphs=kb_max_docx_paragraphs,
        kb_disabled_agents=kb_disabled_agents,
        kb_classification_map=kb_classification_map,
        # Phase 99-100: Maintenance & Sovereignty
        mainnet_anchoring_enabled=mainnet_anchoring_enabled,
        maintenance_interval_hours=maintenance_interval_hours,
        sovereign_policy_file=sovereign_policy_file,
        # Monetization
        stripe_api_key=stripe_api_key,
        # Security
        secret_backend=_env("VO3LK3R_SECRET_BACKEND", "vault"),
        admin_override_token=admin_override_token,
        state_encryption_enabled=state_encryption_enabled,
        # Connectors (Extended)
        youtube_api_key=_env("YOUTUBE_API_KEY", _env("YT_API_KEY", "")),
        tiktok_access_token=_env("TIKTOK_ACCESS_TOKEN", ""),
        shopify_shop_url=_env("SHOPIFY_STORE_DOMAIN", ""),
        shopify_access_token=_env("SHOPIFY_ADMIN_ACCESS_TOKEN", ""),
        digistore24_api_key=_env("DIGISTORE24_API_KEY", ""),
        # Quantum Resilience
        quantum_secret=quantum_secret,
        quantum_salt=quantum_salt,
        # Workflow limits
        workflow_max_steps=workflow_max_steps,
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


def project_root() -> Path:
    """Returns the repository root path."""
    return settings.repo_root


def resolve_ssot_root(repo_root: Path, ssot_root_arg: str | Path | None) -> Path:
    """Resolves the SSOT root path."""
    if ssot_root_arg:
        return Path(ssot_root_arg).resolve()
    # Default to 01_SYSTEM under repo_root if not provided
    # However, settings.ssot_root is already resolved in load_settings
    # But this helper allows overriding via arg (e.g. from CLI)
    return (repo_root / "01_SYSTEM").resolve()


__all__ = [
    "Settings",
    "load_settings",
    "get_settings",
    "settings",
    "project_root",
    "resolve_ssot_root",
]
