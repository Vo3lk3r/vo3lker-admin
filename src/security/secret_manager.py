import os
from typing import Any

import hvac
import structlog

logger = structlog.get_logger(__name__)


class SecretManager:
    """
    Central Manager for Secrets using HashiCorp Vault.
    Provides a fallback to environment variables if Vault is unreachable.
    """

    def __init__(self):
        backend_raw = os.getenv("VO3LK3R_SECRET_BACKEND", "vault")
        self.backend = str(backend_raw or "vault").strip().lower() or "vault"
        self.vault_url = os.getenv("VAULT_ADDR", "http://localhost:8200")
        self.token = os.getenv("VAULT_TOKEN", "vo3lkr-root-token")
        self.client: hvac.Client | None = None
        if self.backend == "vault":
            self._initialize_client()
        else:
            logger.info("secret_backend_selected", backend=self.backend)

    def _initialize_client(self):
        try:
            self.client = hvac.Client(url=self.vault_url, token=self.token)
            if self.client.is_authenticated():
                logger.info("vault_connection_successful", url=self.vault_url)
            else:
                logger.warning("vault_authentication_failed", url=self.vault_url)
                self.client = None
        except Exception as e:
            logger.error("vault_initialization_error", error=str(e))
            self.client = None

    def get_secret(self, path: str, key: str, mount_point: str = "secret") -> str | None:
        """
        Retrieves a secret from Vault or falls back to ENV.
        """
        path_norm = self._normalize_token(path)
        key_norm = self._normalize_token(key)
        mount_norm = self._normalize_token(mount_point) or "secret"
        if not path_norm or not key_norm:
            logger.warning("invalid_secret_lookup", path=path, key=key)
            return None

        # 1. Optional Vault
        if self.backend == "vault" and self.client:
            try:
                read_response = self.client.secrets.kv.v2.read_secret_version(path=path_norm, mount_point=mount_norm)
                data = read_response.get("data", {}) if isinstance(read_response, dict) else {}
                payload = data.get("data", {}) if isinstance(data, dict) else {}
                secret_value = payload.get(key_norm) if isinstance(payload, dict) else None
                if secret_value:
                    return str(secret_value)
            except Exception as e:
                logger.debug("vault_read_error", path=path_norm, error=str(e))

        if self.backend == "stub":
            return None

        # 2. Fallback to Environment Variables
        env_key = f"{path_norm.upper()}_{key_norm.upper()}".replace("/", "_")
        env_value = os.getenv(env_key)
        if env_value:
            logger.info("secret_loaded_from_env", key=env_key)
            return env_value

        if self.backend == "env":
            logger.warning("secret_not_found", path=path_norm, key=key_norm)
        else:
            logger.error("secret_not_found", path=path_norm, key=key_norm)
        return None

    def set_secret(self, path: str, secrets: dict[str, Any], mount_point: str = "secret"):
        """
        Stores a secret in Vault.
        """
        path_norm = self._normalize_token(path)
        mount_norm = self._normalize_token(mount_point) or "secret"
        if not path_norm:
            logger.warning("invalid_secret_write_path", path=path)
            return
        if not isinstance(secrets, dict):
            logger.warning("invalid_secret_write_payload", path=path_norm)
            return
        if not self.client:
            logger.error("vault_client_unavailable_for_write")
            return

        try:
            self.client.secrets.kv.v2.create_or_update_secret(path=path_norm, secret=secrets, mount_point=mount_norm)
            logger.info("vault_secret_updated", path=path_norm)
        except Exception as e:
            logger.error("vault_write_error", path=path_norm, error=str(e))

    @staticmethod
    def _normalize_token(value: Any) -> str:
        return str(value).strip() if value is not None else ""


# Global instance
secrets = SecretManager()
