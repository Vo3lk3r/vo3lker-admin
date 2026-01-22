# Configuration Map & Single Source of Truth (SSOT)

## 1. Precedence Model (Highest to Lowest)

1.  **CLI Arguments** (Runtime flags passed to `vo3lkr.ps1`)
2.  **Environment Variables** (Set in shell or `.env` file)
3.  **Configuration Files** (`meta_governor_config.yaml`, `CONNECTOR_CONFIG.json`)
4.  **Application Defaults** (Hardcoded in `src/config.py` and `src/meta_governor_runner.py`)

## 2. Configuration Sources

### A. Environment Variables (`src/config.py`)

| Key | Source | Default | Required | Secret? | Description |
|-----|--------|---------|----------|---------|-------------|
| `VO3LK3R_REPO_ROOT` | Env | `os.getcwd()` | No | No | Root directory of the repository |
| `VO3LK3R_SSOT_ROOT` | Env | `$REPO_ROOT/01_SYSTEM` | No | No | Path to Single Source of Truth data |
| `VO3LK3R_HOME` | Env | None | No | No | Optional parent directory |
| `VO3LK3R_OUTPUT_DIR` | Env | `output` | No | No | Directory for run artifacts |
| `VO3LK3R_EXPORTS_DIR` | Env | `exports` | No | No | Directory for statepack exports |
| `VO3LK3R_EVAL_OUTPUT` | Env | None | No | No | Directory for evaluation results |
| `VO3LK3R_PATCH_MAX_MB` | Env | `25` | No | No | Max allowed patch size in MB |
| `VO3LK3R_NO_CACHE` | Env | `False` | No | No | Disable caching if "true"/"1" |
| `VO3LK3R_DISABLE_OTLP` | Env | `False` | No | No | Disable OpenTelemetry tracing |
| `VO3LK3R_EVAL_DEBUG` | Env | `False` | No | No | Enable verbose evaluation logging |
| `VO3LK3R_LOG_LEVEL` | Env | `INFO` | No | No | Logging verbosity |
| `VO3LK3R_TZ` | Env | `Europe/Berlin` | No | No | Timezone for timestamps |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Env | `http://localhost:4318` | No | No | OpenTelemetry Collector URL |
| `OTEL_SERVICE_NAME` | Env | `vo3lkr-automation` | No | No | Service name for traces |
| `AZURE_OPENAI_ENDPOINT` | Env | None | No | No | Azure OpenAI Endpoint URL |
| `AZURE_OPENAI_API_KEY` | Env | None | No | **YES** | Azure OpenAI API Key |
| `AZURE_OPENAI_DEPLOYMENT` | Env | None | No | No | Model deployment name |
| `AZURE_OPENAI_API_VERSION` | Env | `2024-08-01-preview` | No | No | API Version |

### B. Meta-Governor Config (`meta_governor_config.yaml`)

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `version` | String | Required | Config schema version |
| `defaults.language` | String | `de` | Default language |
| `defaults.timezone` | String | `Europe/Berlin` | Default timezone |
| `gates.hard_categories` | List | `[]` | Categories that always require manual review |
| `gates.hard_flags` | List | `[]` | Flags that trigger gates |
| `gates.thresholds` | Map | `{}` | Risk score thresholds per dimension |
| `routing.map` | Map | `{}` | Category to Agent mapping |
| `audit.jsonl_filename` | String | `audit.jsonl` | Audit log filename |

## 3. Inconsistencies & Drift

| Issue | Location | Severity | Description |
|-------|----------|----------|-------------|
| Naming Mismatch | `vo3lkr_mcp_meta_governor_server_v1/src/vo3lkr_governor.py` | **ERROR** | Uses `VO3LKR_ROOT` instead of `VO3LK3R_REPO_ROOT` or `VO3LK3R_HOME` |
| Missing Env Vars | `.env.example` | **WARNING** | Missing `VO3LK3R_REPO_ROOT`, `VO3LK3R_SSOT_ROOT`, `VO3LK3R_TZ` |
| Hardcoded Defaults | `src/config.py` | **OK** | Defaults are sane, but should match `.env.example` comments |

## 4. Secrets Management

- **Policy**: No secrets in `git`. All secrets must be injected via Environment Variables.
- **Verification**: `AZURE_OPENAI_API_KEY` is correctly handled as an env var.
- **Allowed Secrets**: Only `AZURE_OPENAI_API_KEY` is currently recognized.
