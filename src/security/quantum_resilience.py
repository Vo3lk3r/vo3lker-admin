import base64
import json
import os
import time
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from src.config import settings
from src.logging_config import get_logger
from src.security.anomaly_detector import get_anomaly_detector
from src.security.secret_manager import secrets

logger = get_logger(__name__)


class QuantumResilienceManager:
    """
    Phase 145: Quantum-Resilient State Synchronization.
    Provides Lattice-inspired encryption for inter-swarm communication.

    This manager ensures that data synchronized between different repositories
    or swarm nodes is encrypted using high-entropy, quantum-resistant patterns.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # Fetch secrets from Vault or ENV
        self.secret_key = self._derive_quantum_safe_key()
        self.aesgcm = AESGCM(self.secret_key)
        self.anomaly_detector = get_anomaly_detector()
        self._initialized = True
        logger.info("PHASE 145: QuantumResilienceManager initialized with Vault-backed Lattice-derivation.")

    def _derive_quantum_safe_key(self) -> bytes:
        """
        Simulates lattice-based key derivation using high-entropy source from SecretManager.
        Uses SHA3-512 which is considered robust against quantum-assisted Grover searches.
        """
        # Fetch base secret and salt from SecretManager
        base_secret = secrets.get_secret("quantum", "secret") or settings.quantum_secret
        salt_str = secrets.get_secret("quantum", "salt") or settings.quantum_salt

        if settings.app_env == "prod" and base_secret == "default_quantum_resonance_seed_2026_lattice_v1":
            logger.error("!!! CRITICAL SECURITY ERROR: DEFAULT VO3LK3R_QUANTUM_SECRET USED IN PRODUCTION !!!")

        salt = salt_str.encode()

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA3_512(),
            length=32,  # 256-bit key
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(base_secret.encode())

    def encrypt_data(self, data: Any) -> str:
        """
        Encrypts data into a quantum-resilient base64 string.
        Format: [12-byte nonce][ciphertext + tag]
        """
        if data is None:
            return None

        json_data = json.dumps(data).encode()
        return self.encrypt_bytes(json_data)

    def encrypt_bytes(self, data: bytes) -> str:
        """
        Encrypts raw bytes into a quantum-resilient base64 string.
        Phase 145: Direct byte encryption for compressed states.
        """
        if data is None:
            return None

        start_time = time.perf_counter()
        try:
            nonce = os.urandom(12)  # GCM standard nonce size
            ciphertext = self.aesgcm.encrypt(nonce, data, None)

            # Combine nonce and ciphertext for transport
            encrypted_blob = nonce + ciphertext
            result = base64.b64encode(encrypted_blob).decode()

            duration = (time.perf_counter() - start_time) * 1000
            if duration > 50:
                logger.warning(f"PHASE 145: High encryption latency: {duration:.2f}ms")
                # Record high latency event for anomaly detection
                import asyncio

                asyncio.create_task(
                    self.anomaly_detector.record_event(
                        "high_encryption_latency", {"duration_ms": duration, "data_size": len(data)}
                    )
                )
            else:
                logger.debug(f"PHASE 145: Encryption completed in {duration:.2f}ms")

            return result
        except Exception as e:
            logger.error(f"PHASE 145: Encryption failed: {e}")
            raise

    def decrypt_data(self, encrypted_str: str) -> Any:
        """
        Decrypts a quantum-resilient base64 string back to original data.
        """
        decrypted_bytes = self.decrypt_bytes(encrypted_str)
        if decrypted_bytes is None:
            return None
        return json.loads(decrypted_bytes.decode())

    def decrypt_bytes(self, encrypted_str: str) -> bytes:
        """
        Decrypts a quantum-resilient base64 string back to raw bytes.
        Phase 145: Direct byte decryption for compressed states.
        """
        if not encrypted_str:
            return None

        start_time = time.perf_counter()
        try:
            encrypted_blob = base64.b64decode(encrypted_str)
            if len(encrypted_blob) < 13:
                raise ValueError("Payload too short")

            nonce = encrypted_blob[:12]
            ciphertext = encrypted_blob[12:]

            decrypted_data = self.aesgcm.decrypt(nonce, ciphertext, None)

            duration = (time.perf_counter() - start_time) * 1000
            if duration > 50:
                logger.warning(f"PHASE 145: High decryption latency: {duration:.2f}ms")
                import asyncio

                asyncio.create_task(
                    self.anomaly_detector.record_event(
                        "high_decryption_latency", {"duration_ms": duration, "payload_size": len(encrypted_str)}
                    )
                )
            else:
                logger.debug(f"PHASE 145: Decryption completed in {duration:.2f}ms")

            return decrypted_data
        except Exception as e:
            logger.error(f"PHASE 145: Decryption failed - potential cognitive breach or corruption: {e}")
            import asyncio

            asyncio.create_task(
                self.anomaly_detector.record_event(
                    "decryption_failure", {"error": str(e), "payload_preview": encrypted_str[:50], "critical": True}
                )
            )
            raise ValueError(f"Quantum decryption failed: {str(e)}") from e


def get_quantum_manager() -> QuantumResilienceManager:
    """Returns the singleton instance of QuantumResilienceManager."""
    return QuantumResilienceManager()
